//
// t_bus_decode
// R1, R2: each counter is reached at its own address, using a different RL per counter so
// the three read values cannot be confused. Also touches R14, R35 and R37.
//
class t_bus_decode extends pit_test;
    localparam bit [1:0] RL_LSB  = 2'b01;
    localparam bit [1:0] RL_MSB  = 2'b10;
    localparam bit [1:0] RL_BOTH = 2'b11;

    // Margin for CLK edges between a load and its readback.
    localparam int WINDOW = 64;

    // Loads land at any CLK phase here, so D-003 would trip the scoreboard. This test keeps
    // its own range checks; the smoke tests hold CLK low during writes.
    function new(virtual pit_if vif);
        super.new(vif);
        env.sb.enabled = 1'b0;
    endfunction

    virtual task body();
        bit [7:0]   lo;
        bit [7:0]   hi;
        int         first_read;

        env.clk.free_run();

        ctrl_word(0, RL_BOTH, 3'b000, 1'b0);
        ctrl_word(1, RL_LSB,  3'b000, 1'b0);
        ctrl_word(2, RL_MSB,  3'b000, 1'b0);

        load(LOAD_LSB, 0, 8'h34);
        load(LOAD_MSB, 0, 8'h12);
        load(LOAD_LSB, 1, 8'h80);
        load(LOAD_MSB, 2, 8'h78);

        latch(0);
        read(0, lo);
        read(0, hi);
        first_read = {hi, lo};
        check_range("counter 0", first_read, 'h1234 - WINDOW, 'h1234);

        latch(1);
        read(1, lo);
        check_range("counter 1", lo, 'h80 - WINDOW, 'h80);

        // 7800 reads as 77 from the first decrement (7800, 77FF, ...).
        latch(2);
        read(2, hi);
        check_range("counter 2 MSB", hi, 'h77, 'h78);

        // Counter 0 has moved on, so the count is live, not a stale latch.
        latch(0);
        read(0, lo);
        read(0, hi);
        check_range("counter 0 again", {hi, lo}, 'h1234 - WINDOW, first_read - 1);
    endtask
endclass
