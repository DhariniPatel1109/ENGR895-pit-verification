//
// pit_scoreboard
// Steps one model per counter and compares OUT at each CLK falling edge and read data at
// each read. Runs on the clock falling edge, after both monitors have finished the sample
// taken on the rising edge. CLK events go first: if a write and a CLK edge fall in the same
// sample, the DUT has handled them on the same edge and the write only affects later edges.
//
// A test that reproduces a known defect sets expect_tag (e.g. "D-001"); every mismatch line
// then carries that tag so the log shows which defect it is.
//
class pit_scoreboard;
    virtual pit_if          vif;
    mailbox #(cnt_evt_t)    cnt_mbx;
    mailbox #(bus_txn)      bus_mbx;
    pit_counter_model       model [3];
    pit_cov                 cov;

    bit                     enabled = 1'b1;
    bit                     check_after_wrap;   // D-001 test only
    string                  expect_tag;
    int unsigned            checks;
    int unsigned            mismatches;
    bit             [2:0]   clk_level;
    event                   drained;            // fires after each pass over the mailboxes

    function new(virtual pit_if vif, mailbox #(cnt_evt_t) cnt_mbx, mailbox #(bus_txn) bus_mbx,
                 pit_cov cov);
        this.vif     = vif;
        this.cnt_mbx = cnt_mbx;
        this.bus_mbx = bus_mbx;
        this.cov     = cov;
        foreach (model[i]) begin
            model[i] = new();
            if ($test$plusargs("BREAK_MODEL"))
                model[i].break_offset = 1;
        end
    endfunction

    function void reset();
        foreach (model[i])
            model[i].reset();
        cov.reset();
    endfunction

    task run();
        cnt_evt_t   e;
        bus_txn     t;

        forever begin
            @(negedge vif.clock);
            while (cnt_mbx.try_get(e))
                if (enabled)
                    apply_clk(e);
            while (bus_mbx.try_get(t))
                if (enabled)
                    apply_bus(t);
            -> drained;
        end
    endtask

    function void mismatch(string what);
        mismatches++;
        $display("[SB] %0t MISMATCH %s%s", $time, what,
                 (expect_tag != "") ? {" (expected: ", expect_tag, ")"} : "");
    endfunction

    function void apply_clk(cnt_evt_t e);
        pit_counter_model m = model[e.counter];

        if (e.is_pulse) begin
            cov.sample_pulse(e);
            return;
        end

        clk_level[e.counter] = e.rising;
        if (e.rising) begin
            cov.sample_rise(e.counter, m, e);
            m.clk_rise(e.gate);
            return;
        end

        m.clk_fall();
        cov.sample_fall(model, e.counter);
        if (m.supported()) begin
            checks++;
            if (e.out !== m.out)
                mismatch($sformatf("cnt=%0d mode=%0d count=%0d OUT dut=%b model=%b",
                                   e.counter, m.mode, m.count, e.out, m.out));
        end
    endfunction

    function void apply_bus(bus_txn t);
        pit_counter_model   m;
        bit         [7:0]   predicted;
        bit                 check;
        bit                 was_running;
        bit                 was_tc;
        int                 was_count;

        cov.sample_bus(t, model);
        if (t.sel == 2'b11)
            return;
        m = model[t.sel];

        case (t.kind)
            CTRL_WORD: m.control_word(t.rl, t.mode, t.bcd);
            LATCH:     m.latch();
            READ: begin
                if (m.configured) begin
                    check     = m.read_reliable() || (check_after_wrap && m.loaded && m.read_after_wrap());
                    predicted = m.read();
                    if (check) begin
                        checks++;
                        if (t.data !== predicted)
                            mismatch($sformatf("cnt=%0d read dut=%02h model=%02h",
                                               t.sel, t.data, predicted));
                    end
                end
            end
            default: begin
                was_running = m.running;
                was_tc      = m.tc_reached;
                was_count   = m.count;
                if (m.write_count(t.data))
                    cov.sample_load(t.sel, m, was_running, was_tc, was_count,
                                    clk_level[t.sel]);
            end
        endcase
    endfunction

    function void report();
        $display("[SB] checks=%0d mismatches=%0d", checks, mismatches);
    endfunction
endclass
