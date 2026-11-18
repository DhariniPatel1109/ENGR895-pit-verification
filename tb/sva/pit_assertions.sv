`ifndef PIT_ASSERTIONS_SV
`define PIT_ASSERTIONS_SV

//
// pit_assertions
// Bus checks, bound to KF8253 so the RTL stays untouched. Sampled on the clock falling edge,
// where the DUT samples. "strobe" is any internal read or write request.
//
module pit_assertions (
    input   logic           clock,
    input   logic           reset,
    input   logic           chip_select_n,
    input   logic           read_enable_n,
    input   logic           write_enable_n,
    input   logic   [1:0]   address,
    input   logic   [7:0]   data_bus_out,
    /* verilator lint_off UNUSEDSIGNAL */
    input   logic   [7:0]   internal_data_bus,  // only SC, bits 7:6, is checked
    /* verilator lint_on UNUSEDSIGNAL */
    input   logic           write_counter_0,
    input   logic           write_counter_1,
    input   logic           write_counter_2,
    input   logic           write_control_0,
    input   logic           write_control_1,
    input   logic           write_control_2,
    input   logic           read_counter_0,
    input   logic           read_counter_1,
    input   logic           read_counter_2
);

    logic   any_write;
    logic   any_read;
    logic   any_control;

    assign any_control = write_control_0 | write_control_1 | write_control_2;
    assign any_write   = write_counter_0 | write_counter_1 | write_counter_2 | any_control;
    assign any_read    = read_counter_0 | read_counter_1 | read_counter_2;

    // C3: environment rule, RD and WR are never low together
    a_bus_no_rd_wr_overlap: assert property (
        @(negedge clock) disable iff (reset)
        read_enable_n || write_enable_n
    ) else $error("[SVA] a_bus_no_rd_wr_overlap");

    // R3: read at the control address selects nothing and returns the idle value (A-002)
    a_bus_ctrl_read_noop: assert property (
        @(negedge clock) disable iff (reset)
        (!chip_select_n && !read_enable_n && address == 2'b11) |-> (!any_read && data_bus_out == 8'h00)
    ) else $error("[SVA] a_bus_ctrl_read_noop");

    // R4: CS high blocks reads and writes. CS may rise with WR, so it must be high for two samples.
    a_bus_cs_blocks_access: assert property (
        @(negedge clock) disable iff (reset)
        (chip_select_n && $past(chip_select_n)) |-> (!any_write && !any_read)
    ) else $error("[SVA] a_bus_cs_blocks_access");

    // R6: RD and WR both high is a no-op, once the last WR has passed
    a_bus_idle_noop: assert property (
        @(negedge clock) disable iff (reset)
        (read_enable_n && write_enable_n && $past(write_enable_n)) |-> (!any_write && !any_read)
    ) else $error("[SVA] a_bus_idle_noop");

    // R8: a control word with SC=11 reaches no counter
    a_ctrl_illegal_sc_noeffect: assert property (
        @(negedge clock) disable iff (reset)
        (internal_data_bus[7:6] == 2'b11) |-> !any_control
    ) else $error("[SVA] a_ctrl_illegal_sc_noeffect");

    // Proof that the checks above ran on real traffic, not just vacuously
    c_bus_ctrl_read: cover property (@(negedge clock) !chip_select_n && !read_enable_n && address == 2'b11);
    c_ctrl_illegal_sc: cover property (
        @(negedge clock) !chip_select_n && !write_enable_n && address == 2'b11 && internal_data_bus[7:6] == 2'b11);

endmodule

//
// pit_counter_assertions
// Per-counter checks, bound to every KF8253_Counter instance. They read the counter's
// internal state, which is the only place "terminal count" and "mode" exist in the RTL;
// the expected behaviour still comes from the datasheet section named on each check.
//
/* verilator lint_off DECLFILENAME */
module pit_counter_assertions (
/* verilator lint_on DECLFILENAME */
    input   logic           clock,
    input   logic           reset,
    /* verilator lint_off UNUSEDSIGNAL */
    input   logic   [7:0]   internal_data_bus,  // only RL, bits 5:4, is checked
    /* verilator lint_on UNUSEDSIGNAL */
    input   logic           write_control,
    input   logic           write_counter,
    input   logic   [1:0]   select_read_write,
    input   logic   [2:0]   select_mode,
    input   logic           select_bcd,
    input   logic           start_counting,
    input   logic           count_edge,
    input   logic   [16:0]  count,
    input   logic   [16:0]  count_preset_load,
    input   logic           counter_gate,
    input   logic           counter_out
);

    logic   mode0;
    logic   mode1;
    logic   mode2;
    logic   mode3;
    logic   mode4;
    logic   mode5;

    assign mode0 = (select_mode == 3'b000);
    assign mode1 = (select_mode == 3'b001);
    assign mode2 = (select_mode[1:0] == 2'b10);
    assign mode3 = (select_mode[1:0] == 2'b11);
    assign mode4 = (select_mode == 3'b100);
    assign mode5 = (select_mode == 3'b101);

    // ---------------------------------------------------------------- helpers

    // Gate rising edges seen since the last CLK falling edge. A gate held high from reset
    // is a level, not an edge (p. 1-310 mode 1), so the history starts high.
    logic   gate_q;
    logic   rise_flag;
    logic   trig_at_edge;       // a rising edge led up to the last CLK falling edge
    logic   rise_now;

    assign rise_now = counter_gate && !gate_q;

    always_ff @(negedge clock, posedge reset) begin
        if (reset) begin
            gate_q       <= 1'b1;
            rise_flag    <= 1'b0;
            trig_at_edge <= 1'b0;
        end
        else begin
            gate_q <= counter_gate;
            if (count_edge) begin
                trig_at_edge <= rise_flag || rise_now;
                rise_flag    <= 1'b0;
            end
            else if (rise_now)
                rise_flag <= 1'b1;
        end
    end

    // Mode 3 half-period length, counted in CLK falling edges between OUT toggles. A half
    // is checked only when nothing disturbed it: no gate low, no write, no reprogramming.
    function automatic int unsigned count_value(logic [16:0] r, logic bcd);
        int unsigned v;
        if (bcd)
            v = 32'(r[16]) * 10000 + 32'(r[15:12]) * 1000 + 32'(r[11:8]) * 100
              + 32'(r[7:4]) * 10 + 32'(r[3:0]);
        else
            v = 32'(r);
        return v;
    endfunction

    logic           out_q;
    logic           clean_q;
    int unsigned    edges_q;
    logic           toggle_seen;
    logic           disturbed;
    int unsigned    half_expected;

    assign toggle_seen   = start_counting && (counter_out != out_q);
    assign disturbed     = write_control || write_counter || !counter_gate || !start_counting || !mode3;
    // p. 1-311: even N gives N/2 and N/2; odd N gives (N+1)/2 high and (N-1)/2 low.
    assign half_expected = out_q ? (count_value(count_preset_load, select_bcd) + 1) / 2
                                 : count_value(count_preset_load, select_bcd) / 2;

    always_ff @(negedge clock, posedge reset) begin
        if (reset) begin
            out_q   <= 1'b0;
            clean_q <= 1'b0;
            edges_q <= 0;
        end
        else begin
            out_q <= counter_out;
            if (toggle_seen) begin
                edges_q <= count_edge ? 1 : 0;
                clean_q <= !disturbed;
            end
            else begin
                if (count_edge)
                    edges_q <= edges_q + 1;
                if (disturbed)
                    clean_q <= 1'b0;
            end
        end
    end

    // ---------------------------------------------------------------- checks

    // R42 (A-001, RTL-defined): after reset OUT is low and the counter idles in mode 0
    a_rst_out_state: assert property (
        @(negedge clock)
        $fell(reset) |-> (!counter_out && mode0)
    ) else $error("[SVA] a_rst_out_state");

    // R7: only this counter's own control word changes its mode, RL or BCD setting
    a_ctrl_own_write_only: assert property (
        @(negedge clock) disable iff (reset)
        !write_control |=> ($stable(select_mode) && $stable(select_read_write) && $stable(select_bcd))
    ) else $error("[SVA] a_ctrl_own_write_only");

    // R38: the latch command (RL=00) leaves mode, RL and BCD alone
    a_ctrl_latch_keeps_mode: assert property (
        @(negedge clock) disable iff (reset)
        (write_control && internal_data_bus[5:4] == 2'b00)
            |=> ($stable(select_mode) && $stable(select_read_write) && $stable(select_bcd))
    ) else $error("[SVA] a_ctrl_latch_keeps_mode");

    // R18: mode 0 OUT stays low while the count is above terminal count
    a_m0_out_low_before_tc: assert property (
        @(negedge clock) disable iff (reset)
        (mode0 && start_counting && count != 17'd0) |-> !counter_out
    ) else $error("[SVA] a_m0_out_low_before_tc");

    // R21, R33: mode 1 OUT goes low only on the CLK after a gate rising edge (D-005)
    a_m1_gate_edge_only: assert property (
        @(negedge clock) disable iff (reset)
        (mode1 && start_counting && $fell(counter_out)) |-> trig_at_edge
    ) else $error("[SVA] a_m1_gate_edge_only");

    // R23: mode 2 OUT is low for one CLK at most
    a_m2_low_one_clk: assert property (
        @(negedge clock) disable iff (reset)
        (mode2 && start_counting && count_edge && !counter_out) |=> counter_out
    ) else $error("[SVA] a_m2_low_one_clk");

    // R25: in mode 2 a low gate forces OUT high
    a_m2_gate_low_out_high: assert property (
        @(negedge clock) disable iff (reset)
        (mode2 && !counter_gate) |=> counter_out
    ) else $error("[SVA] a_m2_gate_low_out_high");

    // R26, R27: an undisturbed mode 3 half period has the datasheet length
    a_m3_duration: assert property (
        @(negedge clock) disable iff (reset)
        (mode3 && toggle_seen && clean_q && !disturbed) |-> (edges_q == half_expected)
    ) else $error("[SVA] a_m3_duration edges=%0d expected=%0d", edges_q, half_expected);

    // R29: the mode 4 strobe lasts one CLK
    a_m4_strobe_one_clk: assert property (
        @(negedge clock) disable iff (reset)
        (mode4 && start_counting && count_edge && !counter_out) |=> counter_out
    ) else $error("[SVA] a_m4_strobe_one_clk");

    // R31, R33: mode 5 starts counting only on the CLK after a gate rising edge
    a_m5_gate_edge_only: assert property (
        @(negedge clock) disable iff (reset)
        (mode5 && start_counting && $past(count_edge) && $past(count) == 17'd0 && count != 17'd0)
            |-> trig_at_edge
    ) else $error("[SVA] a_m5_gate_edge_only");

    // R31: the mode 5 strobe lasts one CLK
    a_m5_strobe_one_clk: assert property (
        @(negedge clock) disable iff (reset)
        (mode5 && start_counting && count_edge && !counter_out) |=> counter_out
    ) else $error("[SVA] a_m5_strobe_one_clk");

    // Non-vacuity: each mode check saw its trigger at least once
    c_m1_fire:   cover property (@(negedge clock) mode1 && start_counting && $fell(counter_out));
    c_m3_half:   cover property (@(negedge clock) mode3 && toggle_seen && clean_q && !disturbed);
    c_m4_strobe: cover property (@(negedge clock) mode4 && start_counting && count_edge && !counter_out);
    c_m5_start:  cover property (@(negedge clock) mode5 && start_counting && $past(count_edge) && $past(count) == 17'd0 && count != 17'd0);

endmodule

bind KF8253 pit_assertions u_pit_assertions (
    .clock              (clock),
    .reset              (reset),
    .chip_select_n      (chip_select_n),
    .read_enable_n      (read_enable_n),
    .write_enable_n     (write_enable_n),
    .address            (address),
    .data_bus_out       (data_bus_out),
    .internal_data_bus  (internal_data_bus),
    .write_counter_0    (write_counter_0),
    .write_counter_1    (write_counter_1),
    .write_counter_2    (write_counter_2),
    .write_control_0    (write_control_0),
    .write_control_1    (write_control_1),
    .write_control_2    (write_control_2),
    .read_counter_0     (read_counter_0),
    .read_counter_1     (read_counter_1),
    .read_counter_2     (read_counter_2)
);

bind KF8253_Counter pit_counter_assertions u_pit_counter_assertions (
    .clock              (clock),
    .reset              (reset),
    .internal_data_bus  (internal_data_bus),
    .write_control      (write_control),
    .write_counter      (write_counter),
    .select_read_write  (select_read_write),
    .select_mode        (select_mode),
    .select_bcd         (select_bcd),
    .start_counting     (start_counting),
    .count_edge         (count_edge),
    .count              (count),
    .count_preset_load  (count_preset_load),
    .counter_gate       (counter_gate),
    .counter_out        (counter_out)
);

`endif
