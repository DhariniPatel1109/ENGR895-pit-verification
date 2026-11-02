//
// out_monitor
// Reports every counter CLK edge with the OUT value the DUT produced for it. Sampling on the
// clock rising edge means the DUT's falling-edge update is already visible.
//
class out_monitor;
    virtual pit_if          vif;
    mailbox #(cnt_evt_t)    out_mbx;

    function new(virtual pit_if vif, mailbox #(cnt_evt_t) out_mbx);
        this.vif     = vif;
        this.out_mbx = out_mbx;
    endfunction

    task run();
        bit [2:0]   clk_prev = 3'b000;
        bit [2:0]   out_prev = 3'b000;
        bit [2:0]   clk_now;
        bit [2:0]   out_now;
        cnt_evt_t   e;

        forever begin
            @(vif.mon_cb);
            clk_now = vif.mon_cb.cnt_clk;
            out_now = vif.mon_cb.cnt_out;

            if (vif.mon_cb.reset !== 1'b1) begin
                for (int i = 0; i < 3; i++) begin
                    if (out_now[i] != out_prev[i])
                        $display("[MON] %0t cnt=%0d OUT=%b", $time, i, out_now[i]);
                    if (clk_now[i] != clk_prev[i]) begin
                        e.counter = i;
                        e.rising  = clk_now[i];
                        e.out     = out_now[i];
                        void'(out_mbx.try_put(e));
                    end
                end
            end

            clk_prev = clk_now;
            out_prev = out_now;
        end
    endtask
endclass
