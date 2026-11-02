//
// pit_scoreboard
// Steps one model per counter and compares OUT at each CLK falling edge and read data at
// each read. Runs on the clock falling edge, after both monitors have finished the sample
// taken on the rising edge. CLK events go first: if a write and a CLK edge fall in the same
// sample, the DUT has handled them on the same edge and the write only affects later edges.
//
class pit_scoreboard;
    virtual pit_if          vif;
    mailbox #(cnt_evt_t)    cnt_mbx;
    mailbox #(bus_txn)      bus_mbx;
    pit_counter_model       model [3];

    bit                     enabled = 1'b1;
    int unsigned            checks;
    int unsigned            mismatches;

    function new(virtual pit_if vif, mailbox #(cnt_evt_t) cnt_mbx, mailbox #(bus_txn) bus_mbx);
        this.vif     = vif;
        this.cnt_mbx = cnt_mbx;
        this.bus_mbx = bus_mbx;
        foreach (model[i]) begin
            model[i] = new();
            if ($test$plusargs("BREAK_MODEL"))
                model[i].break_offset = 1;
        end
    endfunction

    function void reset();
        foreach (model[i])
            model[i].reset();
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
        end
    endtask

    function void apply_clk(cnt_evt_t e);
        pit_counter_model m = model[e.counter];

        if (e.rising) begin
            m.clk_rise();
            return;
        end

        m.clk_fall();
        if (m.supported()) begin
            checks++;
            if (e.out !== m.out) begin
                mismatches++;
                $display("[SB] %0t MISMATCH cnt=%0d mode=%0d count=%0d OUT dut=%b model=%b",
                         $time, e.counter, m.mode, m.count, e.out, m.out);
            end
        end
    endfunction

    function void apply_bus(bus_txn t);
        bit [7:0]   predicted;

        if (t.sel == 2'b11)
            return;

        case (t.kind)
            CTRL_WORD: model[t.sel].control_word(t.rl, t.mode, t.bcd);
            LATCH:     model[t.sel].latch();
            READ: begin
                if (model[t.sel].supported() && model[t.sel].loaded) begin
                    predicted = model[t.sel].read();
                    checks++;
                    if (t.data !== predicted) begin
                        mismatches++;
                        $display("[SB] %0t MISMATCH cnt=%0d read dut=%02h model=%02h",
                                 $time, t.sel, t.data, predicted);
                    end
                end
            end
            default:   model[t.sel].write_count(t.data);
        endcase
    endfunction

    function void report();
        $display("[SB] checks=%0d mismatches=%0d", checks, mismatches);
    endfunction
endclass
