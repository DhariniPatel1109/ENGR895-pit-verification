`ifndef PIT_PKG_SV
`define PIT_PKG_SV

//
// pit_pkg
// All testbench classes. Include order follows class dependencies.
//
package pit_pkg;

    typedef enum {CTRL_WORD, LOAD_LSB, LOAD_MSB, LATCH, READ} bus_kind_e;

    // One counter CLK edge and the OUT value that followed it, or (is_pulse) the end of a
    // gate high pulse and which CLK edges it spanned
    typedef struct packed {
        bit [1:0]   counter;
        bit         rising;
        bit         out;
        bit         gate;           // gate level at this sample
        bit         gate_rose;      // gate rose since the previous CLK rise
        bit         is_pulse;
        bit         pulse_saw_rise;
        bit         pulse_saw_fall;
    } cnt_evt_t;

    `include "bus_txn.svh"
    `include "bus_driver.svh"
    `include "bus_monitor.svh"
    `include "cnt_driver.svh"
    `include "out_monitor.svh"
    `include "pit_counter_model.svh"
    `include "pit_cov.svh"
    `include "scoreboard.svh"
    `include "pit_env.svh"
    `include "t_bus_decode.svh"
    `include "t_smoke.svh"
    `include "t_directed.svh"
    `include "t_random.svh"

endpackage

`endif
