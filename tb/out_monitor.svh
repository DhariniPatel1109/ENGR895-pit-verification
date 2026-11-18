//
// out_monitor
// Reports every counter CLK edge with the OUT value the DUT produced for it, the gate level,
// and whether the gate rose since the previous CLK rise. Sampling on the clock rising edge
// means the DUT's falling-edge update is already visible.
//
// It also reports each gate high pulse when it ends, with the CLK edges it spanned, for the
// gate pulse-width coverage (R34).
//
class out_monitor;
    virtual pit_if          vif;
    mailbox #(cnt_evt_t)    out_mbx;

    function new(virtual pit_if vif, mailbox #(cnt_evt_t) out_mbx);
        this.vif     = vif;
        this.out_mbx = out_mbx;
    endfunction

    task run();
        bit [2:0]   clk_prev  = 3'b000;
        bit [2:0]   out_prev  = 3'b000;
        bit [2:0]   gate_prev = 3'b111;
        bit [2:0]   rose      = 3'b000;     // gate rose since the last CLK rise
        bit [2:0]   saw_rise  = 3'b000;     // CLK edges inside the current gate pulse
        bit [2:0]   saw_fall  = 3'b000;
        bit [2:0]   in_pulse  = 3'b000;
        bit [2:0]   clk_now;
        bit [2:0]   out_now;
        bit [2:0]   gate_now;
        cnt_evt_t   e;

        forever begin
            @(vif.mon_cb);
            clk_now  = vif.mon_cb.cnt_clk;
            out_now  = vif.mon_cb.cnt_out;
            gate_now = vif.mon_cb.cnt_gate;

            if (vif.mon_cb.reset === 1'b1) begin
                rose     = 3'b000;
                in_pulse = 3'b000;
            end
            else begin
                for (int i = 0; i < 3; i++) begin
                    if (out_now[i] != out_prev[i])
                        $display("[MON] %0t cnt=%0d OUT=%b", $time, i, out_now[i]);

                    if (gate_now[i] && !gate_prev[i]) begin
                        rose[i]     = 1'b1;
                        in_pulse[i] = 1'b1;
                        saw_rise[i] = 1'b0;
                        saw_fall[i] = 1'b0;
                    end

                    if (clk_now[i] != clk_prev[i]) begin
                        if (in_pulse[i] && gate_now[i]) begin
                            if (clk_now[i])
                                saw_rise[i] = 1'b1;
                            else
                                saw_fall[i] = 1'b1;
                        end
                        e           = '0;
                        e.counter   = i;
                        e.rising    = clk_now[i];
                        e.out       = out_now[i];
                        e.gate      = gate_now[i];
                        e.gate_rose = clk_now[i] && rose[i];
                        if (clk_now[i])
                            rose[i] = 1'b0;
                        void'(out_mbx.try_put(e));
                    end

                    if (!gate_now[i] && gate_prev[i] && in_pulse[i]) begin
                        in_pulse[i]      = 1'b0;
                        e                = '0;
                        e.counter        = i;
                        e.is_pulse       = 1'b1;
                        e.pulse_saw_rise = saw_rise[i];
                        e.pulse_saw_fall = saw_fall[i];
                        void'(out_mbx.try_put(e));
                    end
                end
            end

            clk_prev  = clk_now;
            out_prev  = out_now;
            gate_prev = gate_now;
        end
    endtask
endclass
