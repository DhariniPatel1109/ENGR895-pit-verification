//
// bus_driver
// Turns bus_txn objects into pin activity. Address and CS settle one cycle before the
// strobe and hold one cycle after it (tAW/tWA, p. 1-316; tAR/tRA, p. 1-315).
//
class bus_driver;
    virtual pit_if      vif;
    mailbox #(bus_txn)  in_mbx;

    function new(virtual pit_if vif, mailbox #(bus_txn) in_mbx);
        this.vif    = vif;
        this.in_mbx = in_mbx;
    endfunction

    task reset();
        vif.drv_cb.reset <= 1'b1;
        vif.drv_cb.cs_n  <= 1'b1;
        vif.drv_cb.rd_n  <= 1'b1;
        vif.drv_cb.wr_n  <= 1'b1;
        repeat (3) @(vif.drv_cb);
        vif.drv_cb.reset <= 1'b0;
        repeat (3) @(vif.drv_cb);
        $display("[DRV] %0t reset done", $time);
    endtask

    task run();
        bus_txn t;
        forever begin
            in_mbx.get(t);
            drive(t);
        end
    endtask

    task drive(bus_txn t);
        @(vif.drv_cb);
        $display("[DRV] %0t %s", $time, t.convert2string());
        vif.drv_cb.addr <= t.addr;
        vif.drv_cb.cs_n <= 1'b0;
        if (!t.is_read())
            vif.drv_cb.data_in <= t.data;

        @(vif.drv_cb);
        if (t.is_read())
            vif.drv_cb.rd_n <= 1'b0;
        else
            vif.drv_cb.wr_n <= 1'b0;

        repeat (t.pulse_cycles) @(vif.drv_cb);
        vif.drv_cb.rd_n <= 1'b1;
        vif.drv_cb.wr_n <= 1'b1;

        @(vif.drv_cb);
        vif.drv_cb.cs_n <= 1'b1;

        repeat (t.idle_cycles) @(vif.drv_cb);
    endtask
endclass
