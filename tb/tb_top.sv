`timescale 1ns/1ps

`include "pit_if.sv"
`include "pit_pkg.sv"

//
// tb_top
// Plusargs: +TEST=<name> (default t_bus_decode), +SEED=<n> (default 1).
//
module tb_top;
    import pit_pkg::*;

    logic clock = 1'b0;
    always #5 clock = ~clock;

    pit_if pif (clock);

    KF8253 dut (
        .clock              (clock),
        .reset              (pif.reset),
        .chip_select_n      (pif.cs_n),
        .read_enable_n      (pif.rd_n),
        .write_enable_n     (pif.wr_n),
        .address            (pif.addr),
        .data_bus_in        (pif.data_in),
        .data_bus_out       (pif.data_out),
        .counter_0_clock    (pif.cnt_clk[0]),
        .counter_0_gate     (pif.cnt_gate[0]),
        .counter_0_out      (pif.cnt_out[0]),
        .counter_1_clock    (pif.cnt_clk[1]),
        .counter_1_gate     (pif.cnt_gate[1]),
        .counter_1_out      (pif.cnt_out[1]),
        .counter_2_clock    (pif.cnt_clk[2]),
        .counter_2_gate     (pif.cnt_gate[2]),
        .counter_2_out      (pif.cnt_out[2])
    );

    // Free-running counter clocks and gates held high, until cnt_driver replaces these.
    // Dividers of 4, 6 and 8 meet plan constraint C1; rising-edge updates meet C6.
    int div [3] = '{0, 0, 0};

    initial begin
        pif.cnt_clk  = 3'b000;
        pif.cnt_gate = 3'b111;
    end

    always @(posedge clock)
        for (int i = 0; i < 3; i++)
            if (div[i] == i + 1) begin
                div[i]         <= 0;
                pif.cnt_clk[i] <= ~pif.cnt_clk[i];
            end
            else
                div[i] <= div[i] + 1;

    initial begin
        string          test_name;
        int             seed;
        pit_test        test;
        t_bus_decode    bus_decode;

        if (!$value$plusargs("TEST=%s", test_name))
            test_name = "t_bus_decode";
        if (!$value$plusargs("SEED=%d", seed))
            seed = 1;
        process::self().srandom(seed);
        $display("[TEST] %s seed=%0d", test_name, seed);

        case (test_name)
            "t_bus_decode": begin
                bus_decode = new(pif);
                test = bus_decode;
            end
            default: $fatal(1, "[TEST] unknown test %s", test_name);
        endcase

        test.run();
        $finish;
    end

    initial begin
        #100us;
        $fatal(1, "[TEST] FAIL timeout");
    end
endmodule
