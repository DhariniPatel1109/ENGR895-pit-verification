//
// pit_env
// Owns the bus agent, the counter clock driver, OUT monitor and scoreboard.
//
class pit_env;
    virtual pit_if          vif;
    mailbox #(bus_txn)      drv_mbx;
    mailbox #(bus_txn)      mon_mbx;
    mailbox #(bus_txn)      sb_bus_mbx;
    mailbox #(cnt_evt_t)    sb_cnt_mbx;
    bus_driver              drv;
    bus_monitor             mon;
    cnt_driver              clk;
    out_monitor             omon;
    pit_cov                 cov;
    pit_scoreboard          sb;
    bit                     prime_clocks = 1'b1;

    function new(virtual pit_if vif);
        this.vif   = vif;
        drv_mbx    = new();
        mon_mbx    = new();
        sb_bus_mbx = new();
        sb_cnt_mbx = new();
        drv        = new(vif, drv_mbx);
        mon        = new(vif, mon_mbx, sb_bus_mbx);
        clk        = new(vif);
        omon       = new(vif, sb_cnt_mbx);
        cov        = new();
        sb         = new(vif, sb_cnt_mbx, sb_bus_mbx, cov);
    endfunction

    task start();
        fork
            mon.run();
            omon.run();
            sb.run();
            clk.run();
        join_none
        drv.reset();
        fork
            drv.run();
        join_none
        prime();
    endtask

    // Resets the DUT and the models between scenarios. Counter clocks must be stopped and
    // gates high.
    task restart();
        drv.reset();
        sb.reset();
        prime();
    endtask

    // Two CLK periods before any programming, so the RTL's gate edge detector has seen the
    // gate level. Without them a gate held high from reset looks like a rising edge (D-005).
    task prime();
        if (prime_clocks)
            clk.tick(3'b111, 2);
    endtask

    // Lets the last monitor samples reach the scoreboard.
    task settle();
        repeat (4) @(vif.drv_cb);
    endtask
endclass

//
// pit_test
// Base for all tests. Each access waits for the monitor, so sent and observed traffic are
// compared one for one; this is what ties driver and monitor together until the scoreboard.
//
virtual class pit_test;
    pit_env         env;
    int unsigned    errors;
    string          expect_defect;  // set by a test that reproduces a known RTL defect
    bit     [1:0]   rl_of [3] = '{2'b10, 2'b10, 2'b10};    // RL each counter was given

    function new(virtual pit_if vif);
        env = new(vif);
    endfunction

    pure virtual task body();

    // A known-defect test passes its purpose when the defect shows up as scoreboard
    // mismatches; the result line says so, so a regression can list it apart from failures.
    task run();
        env.start();
        body();
        env.settle();
        env.sb.report();
        env.cov.report();
        if (env.sb.enabled && env.sb.checks == 0)
            fail("scoreboard made no checks");

        if (expect_defect != "") begin
            if (errors == 0 && env.sb.mismatches > 0)
                $display("[TEST] KNOWN-FAIL %s reproduced, mismatches=%0d", expect_defect,
                         env.sb.mismatches);
            else if (errors == 0)
                $display("[TEST] NOT-REPRODUCED %s, the DUT matched the datasheet", expect_defect);
            else
                $display("[TEST] FAIL errors=%0d", errors);
            return;
        end

        errors += env.sb.mismatches;
        if (errors == 0)
            $display("[TEST] PASS");
        else
            $display("[TEST] FAIL errors=%0d", errors);
    endtask

    function void expect_known(string tag);
        expect_defect     = tag;
        env.sb.expect_tag = tag;
    endfunction

    // Returns once the scoreboard has applied the access, so the models are up to date.
    task transfer(bus_txn t, output bus_txn seen);
        env.drv_mbx.put(t);
        env.mon_mbx.get(seen);
        @(env.sb.drained);
        if (!t.matches_op(seen))
            fail($sformatf("sent [%s] but monitor saw [%s]", t.convert2string(), seen.convert2string()));
    endtask

    task ctrl_word(bit [1:0] c, bit [1:0] r, bit [2:0] m, bit b);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == CTRL_WORD; sel == c; rl == r; mode == m; bcd == b; })
            $fatal(1, "[TEST] ctrl_word randomize failed");
        transfer(t, seen);
        rl_of[c] = r;
    endtask

    task load(bus_kind_e k, bit [1:0] c, bit [7:0] value);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == k; sel == c; data == value; })
            $fatal(1, "[TEST] load randomize failed");
        transfer(t, seen);
    endtask

    task latch(bit [1:0] c);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == LATCH; sel == c; })
            $fatal(1, "[TEST] latch randomize failed");
        transfer(t, seen);
    endtask

    task read(bit [1:0] c, output bit [7:0] value);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == READ; sel == c; })
            $fatal(1, "[TEST] read randomize failed");
        transfer(t, seen);
        value = seen.data;
    endtask

    // R3: reaches the control address on purpose, so the legal-select constraint comes off.
    task read_control(output bit [7:0] value);
        bus_txn t = new();
        bus_txn seen;
        t.c_sel_legal.constraint_mode(0);
        if (!t.randomize() with { kind == READ; sel == 2'b11; })
            $fatal(1, "[TEST] read_control randomize failed");
        transfer(t, seen);
        value = seen.data;
    endtask

    // Writes a 16-bit count the way RL programs it (p. 1-313).
    task load16(bit [1:0] c, bit [15:0] value);
        case (rl_of[c])
            2'b01:   load(LOAD_LSB, c, value[7:0]);
            2'b10:   load(LOAD_MSB, c, value[15:8]);
            default: begin
                load(LOAD_LSB, c, value[7:0]);
                load(LOAD_MSB, c, value[15:8]);
            end
        endcase
    endtask

    // Reads the count the way RL programs it and returns it as 16 bits (p. 1-314).
    task read16(bit [1:0] c, output bit [15:0] value);
        bit [7:0]   lo;
        bit [7:0]   hi;
        value = 16'h0000;
        case (rl_of[c])
            2'b01:   begin read(c, lo); value = {8'h00, lo}; end
            2'b10:   begin read(c, hi); value = {hi, 8'h00}; end
            default: begin read(c, lo); read(c, hi); value = {hi, lo}; end
        endcase
        $display("[TEST] cnt=%0d read %04h", c, value);
    endtask

    // R8: control word with SC=11, on purpose.
    task ctrl_word_illegal(bit [1:0] r, bit [2:0] m, bit b);
        bus_txn t = new();
        bus_txn seen;
        t.c_sel_legal.constraint_mode(0);
        if (!t.randomize() with { kind == CTRL_WORD; sel == 2'b11; rl == r; mode == m; bcd == b; })
            $fatal(1, "[TEST] ctrl_word_illegal randomize failed");
        transfer(t, seen);
    endtask

    // R4: a WR or RD strobe with CS held high, while the bus driver is idle. The access
    // must be ignored, so the monitor reports nothing and the models do not change.
    task strobe_cs_high(bit is_read, bit [1:0] a, bit [7:0] d);
        env.vif.drv_cb.addr    <= a;
        env.vif.drv_cb.data_in <= d;
        @(env.vif.drv_cb);
        if (is_read)
            env.vif.drv_cb.rd_n <= 1'b0;
        else
            env.vif.drv_cb.wr_n <= 1'b0;
        repeat (3) @(env.vif.drv_cb);
        env.vif.drv_cb.rd_n <= 1'b1;
        env.vif.drv_cb.wr_n <= 1'b1;
        repeat (3) @(env.vif.drv_cb);
    endtask

    // R5: toggles CS with RD and WR held high, while the bus driver is idle.
    task cs_wiggle(int n);
        repeat (n) begin
            env.vif.drv_cb.cs_n <= 1'b0;
            repeat (2) @(env.vif.drv_cb);
            env.vif.drv_cb.cs_n <= 1'b1;
            repeat (2) @(env.vif.drv_cb);
        end
    endtask

    function void check_range(string what, int value, int low, int high);
        if (value < low || value > high)
            fail($sformatf("%s = %0h, expected %0h to %0h", what, value, low, high));
        else
            $display("[TEST] ok %s = %0h", what, value);
    endfunction

    function void fail(string msg);
        errors++;
        $display("[TEST] ERROR %s", msg);
    endfunction
endclass
