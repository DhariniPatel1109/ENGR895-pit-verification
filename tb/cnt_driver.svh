//
// cnt_driver
// Generates the three counter clocks. Each runs free or for a set number of periods, and a
// stopped clock always rests low. Changing on the clock rising edge meets plan constraint
// C6; the half periods below meet C1.
//
class cnt_driver;
    virtual pit_if  vif;
    int             half_cycles [3] = '{2, 3, 4};
    int             ticks_left  [3] = '{0, 0, 0};   // -1 runs free, 0 is stopped
    int             phase       [3] = '{0, 0, 0};
    bit     [2:0]   clk_q;

    function new(virtual pit_if vif);
        this.vif = vif;
    endfunction

    function void free_run();
        foreach (ticks_left[i])
            ticks_left[i] = -1;
    endfunction

    // Runs n full CLK periods, rise then fall, on the counters in mask.
    task tick(bit [2:0] mask, int n);
        foreach (ticks_left[i])
            if (mask[i])
                ticks_left[i] = n;

        while (ticks_left[0] > 0 || ticks_left[1] > 0 || ticks_left[2] > 0)
            @(vif.drv_cb);

        // Let the last edge pass through the DUT and the monitors.
        repeat (3) @(vif.drv_cb);
    endtask

    task run();
        forever begin
            @(vif.drv_cb);
            foreach (ticks_left[i]) begin
                if (ticks_left[i] == 0)
                    continue;
                phase[i]++;
                if (phase[i] >= half_cycles[i]) begin
                    phase[i] = 0;
                    clk_q[i] = ~clk_q[i];
                    if (!clk_q[i] && ticks_left[i] > 0)
                        ticks_left[i]--;
                end
            end
            vif.drv_cb.cnt_clk <= clk_q;
        end
    endtask
endclass
