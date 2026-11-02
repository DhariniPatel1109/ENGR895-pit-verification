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

    assign any_write = write_counter_0 | write_counter_1 | write_counter_2 |
                       write_control_0 | write_control_1 | write_control_2;
    assign any_read  = read_counter_0 | read_counter_1 | read_counter_2;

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

    // Proof that the read-at-control check above ran on real traffic, not just vacuously
    c_bus_ctrl_read: cover property (@(negedge clock) !chip_select_n && !read_enable_n && address == 2'b11);

endmodule

bind KF8253 pit_assertions u_pit_assertions (
    .clock              (clock),
    .reset              (reset),
    .chip_select_n      (chip_select_n),
    .read_enable_n      (read_enable_n),
    .write_enable_n     (write_enable_n),
    .address            (address),
    .data_bus_out       (data_bus_out),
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

`endif
