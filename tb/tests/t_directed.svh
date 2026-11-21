//
// t_directed
// One directed scenario per plan requirement that random stimulus cannot reach on its own,
// plus one scenario per known RTL defect. The scoreboard does the checking.
//
// +TEST=t_directed runs every scenario that should pass, with a reset between them.
// +TEST=<scenario> runs one. The five defect scenarios (D-001 to D-005) run only alone;
// each ends with "[TEST] KNOWN-FAIL D-00x reproduced" when the DUT still has the defect.
//
// Unless a scenario says otherwise, writes happen with every counter CLK stopped low, so
// each load sees a rising then a falling edge (R15).
//
class t_directed extends pit_test;
    localparam bit [1:0] RL_LSB  = 2'b01;
    localparam bit [1:0] RL_MSB  = 2'b10;
    localparam bit [1:0] RL_BOTH = 2'b11;

    string which;

    static function bit knows(string name);
        case (name)
            "t_directed", "t_cs_toggle_counting", "t_ctrl_illegal", "t_ctrl_independent",
            "t_prog_order", "t_three_counters", "t_count_max", "t_load_delay",
            "t_mode0_rewrite", "t_mode1", "t_mode1_retrigger", "t_mode2_reload",
            "t_mode2_gate", "t_mode4", "t_mode4_reload", "t_mode5", "t_read_order",
            "t_read_inhibited", "t_latch_hold", "t_bcd_borrow", "t_cs_blocks",
            "t_count_extremes", "t_load_at_tc", "t_latch_before_load", "t_cfg_sweep",
            "t_mode0_after_tc", "t_load_clk_phase", "t_mode3_gate", "t_gate_min_pulse",
            "t_gate_high_at_start":
                return 1'b1;
            default:
                return 1'b0;
        endcase
    endfunction

    function new(virtual pit_if vif, string which);
        super.new(vif);
        this.which = which;
        case (which)
            "t_mode0_after_tc":     expect_known("D-001");
            "t_mode3_gate":         expect_known("D-002");
            "t_load_clk_phase":     expect_known("D-003");
            "t_gate_min_pulse":     expect_known("D-004");
            "t_gate_high_at_start": begin
                expect_known("D-005");
                env.prime_clocks = 1'b0;
            end
            default: ;
        endcase
    endfunction

    virtual task body();
        case (which)
            "t_directed": begin
                t_cs_toggle_counting();  env.restart();
                t_ctrl_illegal();        env.restart();
                t_ctrl_independent();    env.restart();
                t_prog_order();          env.restart();
                t_three_counters();      env.restart();
                t_load_delay();          env.restart();
                t_mode0_rewrite();       env.restart();
                t_mode1();               env.restart();
                t_mode1_retrigger();     env.restart();
                t_mode2_reload();        env.restart();
                t_mode2_gate();          env.restart();
                t_mode4();               env.restart();
                t_mode4_reload();        env.restart();
                t_mode5();               env.restart();
                t_read_order();          env.restart();
                t_read_inhibited();      env.restart();
                t_latch_hold();          env.restart();
                t_bcd_borrow();          env.restart();
                t_cs_blocks();           env.restart();
                t_count_extremes();      env.restart();
                t_load_at_tc();          env.restart();
                t_latch_before_load();   env.restart();
                t_cfg_sweep();           env.restart();
                t_count_max();
            end
            "t_cs_toggle_counting": t_cs_toggle_counting();
            "t_ctrl_illegal":       t_ctrl_illegal();
            "t_ctrl_independent":   t_ctrl_independent();
            "t_prog_order":         t_prog_order();
            "t_three_counters":     t_three_counters();
            "t_count_max":          t_count_max();
            "t_load_delay":         t_load_delay();
            "t_mode0_rewrite":      t_mode0_rewrite();
            "t_mode1":              t_mode1();
            "t_mode1_retrigger":    t_mode1_retrigger();
            "t_mode2_reload":       t_mode2_reload();
            "t_mode2_gate":         t_mode2_gate();
            "t_mode4":              t_mode4();
            "t_mode4_reload":       t_mode4_reload();
            "t_mode5":              t_mode5();
            "t_read_order":         t_read_order();
            "t_read_inhibited":     t_read_inhibited();
            "t_latch_hold":         t_latch_hold();
            "t_bcd_borrow":         t_bcd_borrow();
            "t_cs_blocks":          t_cs_blocks();
            "t_count_extremes":     t_count_extremes();
            "t_load_at_tc":         t_load_at_tc();
            "t_latch_before_load":  t_latch_before_load();
            "t_cfg_sweep":          t_cfg_sweep();
            "t_mode0_after_tc":     t_mode0_after_tc();
            "t_load_clk_phase":     t_load_clk_phase();
            "t_mode3_gate":         t_mode3_gate();
            "t_gate_min_pulse":     t_gate_min_pulse();
            "t_gate_high_at_start": t_gate_high_at_start();
            default:                $fatal(1, "[TEST] unknown scenario %s", which);
        endcase
    endtask

    // Gate low then high on a stopped CLK: a rising edge for the next CLK rise.
    task trigger(int c);
        env.clk.set_gate(c, 1'b0);
        env.clk.set_gate(c, 1'b1);
    endtask

    // ---------------------------------------------------------------- should pass

    // R5: CS toggling without RD or WR does not disturb counting.
    task t_cs_toggle_counting();
        $display("[TEST] --- t_cs_toggle_counting");
        ctrl_word(0, RL_LSB, 3'b010, 1'b0);
        load(LOAD_LSB, 0, 8'd5);
        env.clk.tick(3'b001, 3);
        env.clk.free_run(3'b001);
        cs_wiggle(12);
        env.clk.stop(3'b001);
        env.clk.tick(3'b001, 8);
    endtask

    // R8: SC=11 changes nothing on any counter.
    task t_ctrl_illegal();
        $display("[TEST] --- t_ctrl_illegal");
        ctrl_word(0, RL_LSB, 3'b010, 1'b0);
        ctrl_word(1, RL_LSB, 3'b011, 1'b0);
        load(LOAD_LSB, 0, 8'd4);
        load(LOAD_LSB, 1, 8'd6);
        env.clk.tick(3'b011, 5);
        ctrl_word_illegal(RL_BOTH, 3'b000, 1'b0);
        ctrl_word_illegal(RL_LSB,  3'b001, 1'b1);
        env.clk.tick(3'b011, 12);
    endtask

    // R7: reprogramming counter 1 mid-count leaves counters 0 and 2 alone.
    task t_ctrl_independent();
        $display("[TEST] --- t_ctrl_independent");
        ctrl_word(0, RL_LSB, 3'b010, 1'b0);
        ctrl_word(1, RL_LSB, 3'b011, 1'b0);
        ctrl_word(2, RL_LSB, 3'b000, 1'b0);
        load(LOAD_LSB, 0, 8'd3);
        load(LOAD_LSB, 1, 8'd6);
        load(LOAD_LSB, 2, 8'd20);
        env.clk.tick(3'b111, 5);
        ctrl_word(1, RL_LSB, 3'b000, 1'b0);
        load(LOAD_LSB, 1, 8'd4);
        env.clk.tick(3'b111, 10);
    endtask

    // R12: every order of programming the three counters.
    task t_prog_order();
        int orders [6][3] = '{'{0, 1, 2}, '{0, 2, 1}, '{1, 0, 2}, '{1, 2, 0}, '{2, 0, 1}, '{2, 1, 0}};

        $display("[TEST] --- t_prog_order");
        foreach (orders[p]) begin
            if (p > 0)
                env.restart();
            foreach (orders[p][k])
                ctrl_word(orders[p][k], RL_LSB, 3'b010, 1'b0);
            foreach (orders[p][k])
                load(LOAD_LSB, orders[p][k], 8'(3 + k));
            env.clk.tick(3'b111, 8);
        end
    endtask

    // R13: three counters in three modes at once.
    task t_three_counters();
        $display("[TEST] --- t_three_counters");
        ctrl_word(0, RL_LSB, 3'b010, 1'b0);
        ctrl_word(1, RL_LSB, 3'b011, 1'b0);
        ctrl_word(2, RL_LSB, 3'b100, 1'b0);
        load(LOAD_LSB, 0, 8'd3);
        load(LOAD_LSB, 1, 8'd5);
        load(LOAD_LSB, 2, 8'd4);
        env.clk.tick(3'b111, 30);
    endtask

    // R16: count 0 is 65536 in binary and 10000 in BCD. Runs one full period of each.
    task t_count_max();
        bit [15:0]  v;

        $display("[TEST] --- t_count_max");
        ctrl_word(0, RL_BOTH, 3'b010, 1'b0);
        load16(0, 16'h0000);
        env.clk.tick(3'b001, 4);
        read16(0, v);
        env.clk.tick(3'b001, 65536);

        ctrl_word(0, RL_BOTH, 3'b010, 1'b1);
        load16(0, 16'h0000);
        env.clk.tick(3'b001, 4);
        read16(0, v);
        env.clk.tick(3'b001, 10000);
    endtask

    // R17: the count may come long after the control word.
    task t_load_delay();
        $display("[TEST] --- t_load_delay");
        ctrl_word(0, RL_LSB, 3'b000, 1'b0);
        ctrl_word(1, RL_LSB, 3'b100, 1'b0);
        env.clk.tick(3'b011, 20);
        load(LOAD_LSB, 0, 8'd5);
        load(LOAD_LSB, 1, 8'd3);
        env.clk.tick(3'b011, 10);
    endtask

    // R20: mode 0 rewrite before terminal count; the new count starts on the second byte.
    task t_mode0_rewrite();
        $display("[TEST] --- t_mode0_rewrite");
        ctrl_word(0, RL_BOTH, 3'b000, 1'b0);
        ctrl_word(1, RL_LSB,  3'b000, 1'b0);
        load16(0, 16'h0010);
        load(LOAD_LSB, 1, 8'd9);
        env.clk.tick(3'b011, 4);
        load16(0, 16'h0006);
        load(LOAD_LSB, 1, 8'd4);
        env.clk.tick(3'b011, 12);
    endtask

    // R21, R33: no trigger, no pulse; a rising edge gives OUT low for N CLKs.
    task t_mode1();
        $display("[TEST] --- t_mode1");
        ctrl_word(0, RL_LSB, 3'b001, 1'b0);
        load(LOAD_LSB, 0, 8'd5);
        env.clk.tick(3'b001, 6);        // gate held high: nothing happens
        trigger(0);
        env.clk.tick(3'b001, 9);
    endtask

    // R22: a retrigger restarts the full count; a new count waits for the next trigger.
    task t_mode1_retrigger();
        $display("[TEST] --- t_mode1_retrigger");
        ctrl_word(0, RL_LSB, 3'b001, 1'b0);
        load(LOAD_LSB, 0, 8'd6);
        trigger(0);
        env.clk.tick(3'b001, 3);
        trigger(0);
        env.clk.tick(3'b001, 3);
        load(LOAD_LSB, 0, 8'd3);        // OUT is low: this pulse keeps its length
        env.clk.tick(3'b001, 6);
        trigger(0);
        env.clk.tick(3'b001, 6);
    endtask

    // R24: a two-byte reload takes effect at the next period.
    task t_mode2_reload();
        $display("[TEST] --- t_mode2_reload");
        ctrl_word(0, RL_BOTH, 3'b010, 1'b0);
        load16(0, 16'h0005);
        env.clk.tick(3'b001, 3);
        load16(0, 16'h0003);
        env.clk.tick(3'b001, 12);
    endtask

    // R25: gate low forces OUT high and holds; gate high restarts from N.
    task t_mode2_gate();
        $display("[TEST] --- t_mode2_gate");
        ctrl_word(0, RL_LSB, 3'b010, 1'b0);
        load(LOAD_LSB, 0, 8'd5);
        env.clk.tick(3'b001, 3);
        env.clk.set_gate(0, 1'b0);
        env.clk.tick(3'b001, 4);
        env.clk.set_gate(0, 1'b1);
        env.clk.tick(3'b001, 12);
        // a second gate pulse at a different point in the period
        env.clk.tick(3'b001, 3);
        env.clk.set_gate(0, 1'b0);
        env.clk.tick(3'b001, 2);
        env.clk.set_gate(0, 1'b1);
        env.clk.tick(3'b001, 8);
    endtask

    // R29: OUT high, one CLK low at terminal count, then high again.
    task t_mode4();
        $display("[TEST] --- t_mode4");
        ctrl_word(0, RL_LSB, 3'b100, 1'b0);
        ctrl_word(1, RL_BOTH, 3'b100, 1'b0);
        load(LOAD_LSB, 0, 8'd4);
        load16(1, 16'h0007);
        env.clk.tick(3'b011, 14);
    endtask

    // R30: a reload restarts with the new number; gate low inhibits counting.
    task t_mode4_reload();
        $display("[TEST] --- t_mode4_reload");
        ctrl_word(0, RL_LSB, 3'b100, 1'b0);
        load(LOAD_LSB, 0, 8'd8);
        env.clk.tick(3'b001, 3);
        load(LOAD_LSB, 0, 8'd3);
        env.clk.tick(3'b001, 6);
        load(LOAD_LSB, 0, 8'd5);
        env.clk.tick(3'b001, 2);
        env.clk.set_gate(0, 1'b0);
        env.clk.tick(3'b001, 4);
        env.clk.set_gate(0, 1'b1);
        env.clk.tick(3'b001, 8);
    endtask

    // R31: counting starts on the gate edge; one CLK low at terminal count; retriggerable.
    task t_mode5();
        $display("[TEST] --- t_mode5");
        ctrl_word(0, RL_LSB, 3'b101, 1'b0);
        load(LOAD_LSB, 0, 8'd4);
        env.clk.tick(3'b001, 4);        // no trigger yet
        trigger(0);
        env.clk.tick(3'b001, 8);
        trigger(0);
        env.clk.tick(3'b001, 2);
        trigger(0);                     // retrigger before terminal count
        env.clk.tick(3'b001, 8);
    endtask

    // R35: LSB first, then MSB, on every two-byte read.
    task t_read_order();
        bit [15:0]  v;

        $display("[TEST] --- t_read_order");
        ctrl_word(0, RL_BOTH, 3'b010, 1'b0);
        load16(0, 16'h1234);
        env.clk.tick(3'b001, 2);
        read16(0, v);
        read16(0, v);
        env.clk.tick(3'b001, 3);
        read16(0, v);
    endtask

    // R36: a simple read while the gate inhibits counting, with CLK running.
    task t_read_inhibited();
        bit [15:0]  v;

        $display("[TEST] --- t_read_inhibited");
        ctrl_word(0, RL_BOTH, 3'b000, 1'b0);
        load16(0, 16'h0100);
        env.clk.tick(3'b001, 3);
        env.clk.set_gate(0, 1'b0);
        env.clk.free_run(3'b001);
        repeat (8) @(env.vif.drv_cb);
        read16(0, v);
        read16(0, v);
        env.clk.stop(3'b001);
        env.clk.set_gate(0, 1'b1);
        env.clk.tick(3'b001, 3);
        read16(0, v);
    endtask

    // R39: the latch holds across CLKs until both bytes are read.
    task t_latch_hold();
        bit [7:0]   lo;
        bit [7:0]   hi;
        bit [15:0]  v;

        $display("[TEST] --- t_latch_hold");
        ctrl_word(0, RL_BOTH, 3'b010, 1'b0);
        load16(0, 16'h0150);
        env.clk.tick(3'b001, 3);
        latch(0);
        env.clk.tick(3'b001, 5);
        read(0, lo);
        env.clk.tick(3'b001, 5);
        read(0, hi);
        $display("[TEST] cnt=0 latched read %02h%02h", hi, lo);
        env.clk.tick(3'b001, 2);
        read16(0, v);                   // live again
    endtask

    // R40, R41: BCD borrows across each decade; mode 3 even and odd in BCD.
    task t_bcd_borrow();
        bit [15:0]  v;

        $display("[TEST] --- t_bcd_borrow");
        ctrl_word(0, RL_BOTH, 3'b000, 1'b1);
        ctrl_word(1, RL_BOTH, 3'b000, 1'b1);
        ctrl_word(2, RL_LSB,  3'b000, 1'b1);
        load16(0, 16'h1001);
        load16(1, 16'h0101);
        load(LOAD_LSB, 2, 8'h11);
        env.clk.tick(3'b111, 3);
        read16(0, v);
        read16(1, v);
        read16(2, v);

        env.restart();
        ctrl_word(0, RL_BOTH, 3'b010, 1'b1);
        ctrl_word(1, RL_LSB,  3'b011, 1'b1);
        ctrl_word(2, RL_LSB,  3'b011, 1'b1);
        load16(0, 16'h0000);            // 10000 in BCD
        load(LOAD_LSB, 1, 8'h15);
        load(LOAD_LSB, 2, 8'h12);
        env.clk.tick(3'b111, 3);
        read16(0, v);
        env.clk.tick(3'b110, 40);
    endtask

    // R4: WR or RD with CS high is ignored. A write that got through would reload counter 0
    // or reprogram it to mode 0, and the scoreboard would see OUT change.
    task t_cs_blocks();
        $display("[TEST] --- t_cs_blocks");
        ctrl_word(0, RL_LSB, 3'b010, 1'b0);
        load(LOAD_LSB, 0, 8'd4);
        env.clk.tick(3'b001, 3);
        strobe_cs_high(1'b0, 2'b00, 8'd2);         // count write
        strobe_cs_high(1'b0, 2'b11, 8'h10);        // control word: counter 0, LSB, mode 0
        strobe_cs_high(1'b1, 2'b00, 8'h00);        // read
        env.clk.tick(3'b001, 12);
    endtask

    // R16, R14: the largest counts (FFFF binary, 9999 BCD) load and count on every counter,
    // then a small count replaces them, so every count bit rises and falls.
    task t_count_extremes();
        bit [15:0]  v;

        $display("[TEST] --- t_count_extremes");
        for (int c = 0; c < 3; c++)
            ctrl_word(c, RL_BOTH, 3'b000, 1'b0);
        for (int c = 0; c < 3; c++)
            load16(c, 16'hFFFF);
        env.clk.tick(3'b111, 3);
        for (int c = 0; c < 3; c++)
            read16(c, v);
        for (int c = 0; c < 3; c++)
            load16(c, 16'h0001);
        env.clk.tick(3'b111, 3);

        for (int c = 0; c < 3; c++)
            ctrl_word(c, RL_BOTH, 3'b000, 1'b1);
        for (int c = 0; c < 3; c++)
            load16(c, 16'h9999);
        env.clk.tick(3'b111, 3);
        for (int c = 0; c < 3; c++)
            read16(c, v);
    endtask

    // R17: a count written exactly at terminal count (mode 0); and in mode 4 a gate that
    // goes low and high again after terminal count (R30).
    task t_load_at_tc();
        $display("[TEST] --- t_load_at_tc");
        ctrl_word(0, RL_LSB, 3'b000, 1'b0);
        load(LOAD_LSB, 0, 8'd3);
        env.clk.tick(3'b001, 4);        // loads 3, then 2, 1, 0: OUT high, count at 0
        load(LOAD_LSB, 0, 8'd5);
        env.clk.tick(3'b001, 8);

        ctrl_word(1, RL_LSB, 3'b100, 1'b0);
        load(LOAD_LSB, 1, 8'd3);
        env.clk.tick(3'b010, 6);        // past the strobe
        env.clk.set_gate(1, 1'b0);
        env.clk.set_gate(1, 1'b1);
        env.clk.tick(3'b010, 4);
    endtask

    // R37: a latch command before any count is loaded. The datasheet leaves that value
    // undefined, so the read is not compared; counting afterwards must be normal.
    task t_latch_before_load();
        bit [15:0]  v;

        $display("[TEST] --- t_latch_before_load");
        ctrl_word(0, RL_BOTH, 3'b010, 1'b0);
        latch(0);
        env.clk.tick(3'b001, 2);
        read16(0, v);
        load16(0, 16'h0006);
        env.clk.tick(3'b001, 14);
        latch(0);
        read16(0, v);
    endtask

    // R9, R10, R11, R14: every counter x mode x BCD x RL combination is programmed, loaded and
    // clocked, so cx_mode_bcd_rl closes without depending on which random seeds ran.
    task t_cfg_sweep();
        $display("[TEST] --- t_cfg_sweep");
        for (int c = 0; c < 3; c++)
            for (int m = 0; m < 6; m++)
                for (int b = 0; b < 2; b++)
                    for (int r = 1; r < 4; r++) begin
                        ctrl_word(c, 2'(r), 3'(m), 1'(b));
                        load16(c, (r == 2) ? 16'h0100 : 16'h0003);
                        env.clk.tick(3'b001 << c, 2);
                    end
    endtask

    // ---------------------------------------------------------------- known defects

    // D-001, R19: the count keeps decrementing after terminal count.
    task t_mode0_after_tc();
        bit [15:0]  v;

        $display("[TEST] --- t_mode0_after_tc (D-001)");
        ctrl_word(0, RL_BOTH, 3'b000, 1'b0);
        load16(0, 16'h0003);
        env.clk.tick(3'b001, 12);
        env.sb.check_after_wrap = 1'b1;
        read16(0, v);                   // datasheet: FFF8
    endtask

    // D-003, R15: a write that ends with CLK high must not load on the next fall alone.
    // Counter 1 is the control case, written with CLK low.
    task t_load_clk_phase();
        $display("[TEST] --- t_load_clk_phase (D-003)");
        ctrl_word(0, RL_LSB, 3'b000, 1'b0);
        ctrl_word(1, RL_LSB, 3'b000, 1'b0);
        env.clk.set_clk(0, 1'b1);
        repeat (3) @(env.vif.drv_cb);
        load(LOAD_LSB, 0, 8'd4);
        load(LOAD_LSB, 1, 8'd4);
        env.clk.set_clk(0, 1'b0);
        repeat (3) @(env.vif.drv_cb);
        env.clk.tick(3'b011, 8);
    endtask

    // D-002, R28: gate low in mode 3, then high, must start a full count with OUT high.
    // Counter 1 is the control case (gate low at count 4), counter 0 the defect (count 2).
    task t_mode3_gate();
        $display("[TEST] --- t_mode3_gate (D-002)");
        ctrl_word(0, RL_LSB, 3'b011, 1'b0);
        ctrl_word(1, RL_LSB, 3'b011, 1'b0);
        load(LOAD_LSB, 0, 8'd4);
        load(LOAD_LSB, 1, 8'd4);
        env.clk.tick(3'b001, 2);        // counter 0 loads 4, then counts to 2
        env.clk.tick(3'b010, 1);        // counter 1 loads 4
        env.clk.set_gate(0, 1'b0);
        env.clk.set_gate(1, 1'b0);
        env.clk.tick(3'b011, 2);
        env.clk.set_gate(0, 1'b1);
        env.clk.set_gate(1, 1'b1);
        env.clk.tick(3'b011, 8);
    endtask

    // D-004, R34: a gate pulse that meets tGW, tGS and tGH but ends before the CLK fall
    // must still trigger mode 1. Counter 1 is the control case, a pulse spanning the fall.
    task t_gate_min_pulse();
        $display("[TEST] --- t_gate_min_pulse (D-004)");
        ctrl_word(0, RL_LSB, 3'b001, 1'b0);
        ctrl_word(1, RL_LSB, 3'b001, 1'b0);
        load(LOAD_LSB, 0, 8'd3);
        load(LOAD_LSB, 1, 8'd3);
        env.clk.tick(3'b011, 2);
        env.clk.set_gate(0, 1'b0);
        env.clk.set_gate(1, 1'b0);
        env.clk.tick(3'b011, 1);        // both counters sample the low gate

        // 160 ns pulse: 100 ns before the CLK rise, 60 ns after it, gone before the fall
        env.clk.set_gate_raw(0, 1'b1);
        repeat (9) @(env.vif.drv_cb);
        env.clk.set_clk(0, 1'b1);
        repeat (5) @(env.vif.drv_cb);
        env.clk.set_gate_raw(0, 1'b0);
        repeat (3) @(env.vif.drv_cb);
        env.clk.set_clk(0, 1'b0);
        repeat (3) @(env.vif.drv_cb);
        env.clk.tick(3'b001, 6);

        // control: the same pulse held past the CLK fall
        env.clk.set_gate_raw(1, 1'b1);
        repeat (9) @(env.vif.drv_cb);
        env.clk.set_clk(1, 1'b1);
        repeat (9) @(env.vif.drv_cb);
        env.clk.set_clk(1, 1'b0);
        repeat (3) @(env.vif.drv_cb);
        env.clk.set_gate(1, 1'b0);
        env.clk.tick(3'b010, 6);
        env.clk.set_gate(0, 1'b1);
        env.clk.set_gate(1, 1'b1);
    endtask

    // D-005, R33: gate high since reset is a level, not an edge, so mode 1 must not fire.
    // The environment skips its usual CLK priming for this scenario.
    task t_gate_high_at_start();
        $display("[TEST] --- t_gate_high_at_start (D-005)");
        ctrl_word(0, RL_LSB, 3'b001, 1'b0);
        load(LOAD_LSB, 0, 8'd3);
        env.clk.tick(3'b001, 6);
    endtask
endclass
