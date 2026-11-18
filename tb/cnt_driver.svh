//
// cnt_driver
// Generates the three counter clocks and gates. Each clock runs free or for a set number
// of periods, and a stopped clock always rests low. Changing on the clock rising edge meets
// plan constraint C6; the half periods below meet C1.
//
// set_gate() changes a gate only while that counter's CLK is low and not on the cycle CLK
// just fell, and holds every gate level across at least one CLK rise (plan constraint C7).
// So the gate level is the same at the CLK rise, where the datasheet samples it (tGS, tGH),
// and at the CLK fall, where the RTL acts on it, and no gate level goes unsampled.
// set_clk() and set_gate_raw() bypass that rule for the directed defect tests.
//
class cnt_driver;
    virtual pit_if  vif;
    int             half_cycles [3] = '{2, 3, 4};
    int             ticks_left  [3] = '{0, 0, 0};   // -1 runs free, 0 is stopped
    int             phase       [3] = '{0, 0, 0};
    bit     [2:0]   stop_req;
    bit     [2:0]   clk_q;
    bit     [2:0]   gate_q   = 3'b111;
    bit     [2:0]   gate_req = 3'b111;
    bit     [2:0]   gate_unseen;        // gate changed and no CLK rise has sampled it yet

    function new(virtual pit_if vif);
        this.vif = vif;
    endfunction

    function void free_run(bit [2:0] mask = 3'b111);
        foreach (ticks_left[i])
            if (mask[i]) begin
                ticks_left[i] = -1;
                stop_req[i]   = 1'b0;
            end
    endfunction

    // Stops free-running clocks at their next low phase and waits for that.
    task stop(bit [2:0] mask = 3'b111);
        stop_req |= mask;
        while ((stop_req & mask) != 0)
            @(vif.drv_cb);
        repeat (3) @(vif.drv_cb);
    endtask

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

    task set_gate(int i, bit value);
        if (gate_q[i] == value)
            return;
        // C7: the previous level must be sampled by a CLK rise before it changes again.
        if (gate_unseen[i]) begin
            if (ticks_left[i] == 0)
                tick(3'b001 << i, 1);
            else
                while (gate_unseen[i])
                    @(vif.drv_cb);
        end
        gate_req[i] = value;
        while (gate_q[i] != value)
            @(vif.drv_cb);
        repeat (2) @(vif.drv_cb);
    endtask

    // Directed tests only: change a gate on the next cycle, whatever CLK is doing.
    task set_gate_raw(int i, bit value);
        gate_req[i]    = value;
        gate_q[i]      = value;
        gate_unseen[i] = 1'b0;
        @(vif.drv_cb);
    endtask

    // Directed tests only: set a stopped CLK by hand.
    task set_clk(int i, bit value);
        clk_q[i] = value;
        @(vif.drv_cb);
    endtask

    task run();
        bit     [2:0]   toggled;

        forever begin
            @(vif.drv_cb);
            toggled = 3'b000;
            foreach (ticks_left[i]) begin
                if (stop_req[i] && !clk_q[i] && ticks_left[i] < 0) begin
                    ticks_left[i] = 0;
                    phase[i]      = 0;
                end
                stop_req[i] = stop_req[i] && ticks_left[i] != 0;

                if (ticks_left[i] == 0)
                    continue;
                phase[i]++;
                if (phase[i] >= half_cycles[i]) begin
                    phase[i]   = 0;
                    clk_q[i]   = ~clk_q[i];
                    toggled[i] = 1'b1;
                    if (!clk_q[i] && ticks_left[i] > 0)
                        ticks_left[i]--;
                end
            end

            // C7: a gate moves only while its CLK is low and steady.
            foreach (gate_q[i]) begin
                if (clk_q[i] && toggled[i])
                    gate_unseen[i] = 1'b0;
                if (gate_req[i] != gate_q[i] && !clk_q[i] && !toggled[i]) begin
                    gate_q[i]      = gate_req[i];
                    gate_unseen[i] = 1'b1;
                end
            end

            vif.drv_cb.cnt_clk  <= clk_q;
            vif.drv_cb.cnt_gate <= gate_q;
        end
    endtask
endclass
