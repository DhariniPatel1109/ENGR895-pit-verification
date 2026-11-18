`ifndef PIT_IF_SV
`define PIT_IF_SV

`timescale 1ns/1ps

//
// pit_if
// CPU bus and the three counter clock/gate/out groups of the KF8253.
//
// The DUT samples on the falling edge of clock, so the bus is driven and sampled on the
// rising edge: drives get half a cycle of setup, and outputs have settled when sampled.
//
interface pit_if (input logic clock);

    // Bus
    logic           reset = 1'b1;
    logic           cs_n  = 1'b1;
    logic           rd_n  = 1'b1;
    logic           wr_n  = 1'b1;
    logic   [1:0]   addr  = 2'b00;
    logic   [7:0]   data_in = 8'h00;
    logic   [7:0]   data_out;

    // Counter I/O, indexed by counter number
    logic   [2:0]   cnt_clk  = 3'b000;
    logic   [2:0]   cnt_gate = 3'b111;
    logic   [2:0]   cnt_out;

    clocking drv_cb @(posedge clock);
        default input #1step output #1;
        output reset, cs_n, rd_n, wr_n, addr, data_in, cnt_clk, cnt_gate;
    endclocking

    clocking mon_cb @(posedge clock);
        default input #1step;
        input reset, cs_n, rd_n, wr_n, addr, data_in, data_out, cnt_clk, cnt_gate, cnt_out;
    endclocking

endinterface

`endif
