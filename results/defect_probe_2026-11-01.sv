`timescale 1ns/1ps
// Throwaway probe for candidate defects. Not part of the deliverable testbench.
module probe_tb;
  logic clock = 0, reset = 1, cs_n = 1, rd_n = 1, wr_n = 1;
  logic [1:0] a = 0;
  logic [7:0] din = 0;
  wire  [7:0] dout;
  logic cclk = 0, gate = 1;
  wire  out;
  wire  o1, o2;

  KF8253 dut (
    .clock(clock), .reset(reset), .chip_select_n(cs_n), .read_enable_n(rd_n),
    .write_enable_n(wr_n), .address(a), .data_bus_in(din), .data_bus_out(dout),
    .counter_0_clock(cclk), .counter_0_gate(gate), .counter_0_out(out),
    .counter_1_clock(1'b0), .counter_1_gate(1'b0), .counter_1_out(o1),
    .counter_2_clock(1'b0), .counter_2_gate(1'b0), .counter_2_out(o2));

  always #5 clock = ~clock;

  task automatic wr(input logic [1:0] ad, input logic [7:0] d);
    @(posedge clock); a = ad; din = d; cs_n = 0; wr_n = 0;
    repeat (2) @(posedge clock); wr_n = 1;
    repeat (2) @(posedge clock); cs_n = 1;
    repeat (2) @(posedge clock);
  endtask

  task automatic rd(input logic [1:0] ad, output logic [7:0] d);
    @(posedge clock); a = ad; cs_n = 0; rd_n = 0;
    repeat (2) @(posedge clock); d = dout; rd_n = 1;
    repeat (2) @(posedge clock); cs_n = 1;
    repeat (2) @(posedge clock);
  endtask

  task automatic tick();           // one full CLK period, rise then fall
    cclk = 1; #100; cclk = 0; #100;
  endtask

  task automatic do_reset(input logic g);
    cclk = 0; gate = g; reset = 1; repeat (3) @(posedge clock); reset = 0; repeat (3) @(posedge clock);
  endtask

  function automatic logic [16:0] cnt(); return dut.u_KF8253_Counter_0.count; endfunction

  initial begin
    logic [7:0] lo, hi;

    // ---- D1: does the count keep decrementing after terminal count in mode 0?
    do_reset(1);
    wr(2'b11, 8'h30); wr(2'b00, 8'h03); wr(2'b00, 8'h00);
    repeat (12) tick();
    wr(2'b11, 8'h00); rd(2'b00, lo); rd(2'b00, hi);
    $display("[D1] mode0 N=3, 12 CLKs: readback=%02h%02h out=%b (datasheet: keeps decrementing, nonzero FFF8)", hi, lo, out);

    // ---- D2 control: free-running mode 3 N=4, gate never touched
    do_reset(1);
    wr(2'b11, 8'h36); wr(2'b00, 8'h04); wr(2'b00, 8'h00);
    $write("[D2-ctl] mode3 N=4 free run out:");
    repeat (10) begin tick(); $write(" %b(%0d)", out, cnt()); end
    $write("\n");

    // ---- D2: gate low while count==2, then gate high
    do_reset(1);
    wr(2'b11, 8'h36); wr(2'b00, 8'h04); wr(2'b00, 8'h00);
    tick(); tick();                 // loaded, then 4->2
    gate = 0; #50;
    $display("[D2] gate low at count=%0d out=%b", cnt(), out);
    tick(); tick();
    gate = 1; #50;
    $write("[D2] after gate rise, out(count) per CLK:");
    repeat (6) begin tick(); $write(" %b(%0d)", out, cnt()); end
    $display("  (datasheet: reload, OUT stays high for N/2=2 CLKs)");

    // ---- D2 control: gate low while count==4 (not at the reload boundary)
    do_reset(1);
    wr(2'b11, 8'h36); wr(2'b00, 8'h04); wr(2'b00, 8'h00);
    tick();
    gate = 0; #50;
    tick(); tick();
    gate = 1; #50;
    $write("[D2-ctl2] gate low at count=4, after rise out(count):");
    repeat (6) begin tick(); $write(" %b(%0d)", out, cnt()); end
    $write("\n");

    // ---- D3 control: write with CLK low, so rise+fall follow the write
    do_reset(1);
    wr(2'b11, 8'h10);
    cclk = 0; wr(2'b00, 8'h03);
    $write("[D3-ctl] write with CLK low: count before=%0d", cnt());
    cclk = 1; #100; cclk = 0; #100;
    $display(" after rise+fall=%0d", cnt());

    // ---- D3: write with CLK already high, only a falling edge follows
    do_reset(1);
    wr(2'b11, 8'h10);
    cclk = 1; #100; wr(2'b00, 8'h03);
    $write("[D3] write with CLK high: count before=%0d", cnt());
    #100; cclk = 0; #100;
    $display(" after fall only=%0d (datasheet needs rise then fall, so expect not loaded)", cnt());

    // ---- D4 control: mode 1, gate pulse held through CLK fall
    do_reset(0);
    wr(2'b11, 8'h12); wr(2'b00, 8'h03);
    repeat (3) tick();
    gate = 1; #100; cclk = 1; #120; cclk = 0; #100; gate = 0; #50;
    tick();
    $display("[D4-ctl] pulse spanning CLK fall: out=%b count=%0d (triggered if out=0)", out, cnt());

    // ---- D4: pulse meets tGS/tGH around CLK rise, gone before CLK fall
    do_reset(0);
    wr(2'b11, 8'h12); wr(2'b00, 8'h03);
    repeat (3) tick();
    gate = 1; #100; cclk = 1; #60; gate = 0; #180; cclk = 0; #100;
    tick();
    $display("[D4] 160ns pulse around CLK rise (tGW=150,tGS=100,tGH=50 met): out=%b count=%0d (datasheet: triggered, out=0)", out, cnt());

    // ---- D5 control: gate held high, CLK ran before programming
    do_reset(1);
    repeat (2) tick();
    wr(2'b11, 8'h12); wr(2'b00, 8'h03);
    repeat (3) tick();
    $display("[D5-ctl] mode1 gate held high, CLK ran first: out=%b count=%0d", out, cnt());

    // ---- D5: gate held high since reset, first CLK arrives after programming
    do_reset(1);
    wr(2'b11, 8'h12); wr(2'b00, 8'h03);
    repeat (3) tick();
    $display("[D5] mode1 gate held high, no CLK before load: out=%b count=%0d (datasheet: no rising edge, out=1)", out, cnt());

    $finish;
  end
endmodule
