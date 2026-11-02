`ifndef PIT_PKG_SV
`define PIT_PKG_SV

//
// pit_pkg
// All testbench classes. Include order follows class dependencies.
//
package pit_pkg;

    typedef enum {CTRL_WORD, LOAD_LSB, LOAD_MSB, LATCH, READ} bus_kind_e;

    // One counter CLK edge and the OUT value that followed it
    typedef struct packed {
        bit [1:0]   counter;
        bit         rising;
        bit         out;
    } cnt_evt_t;

    `include "bus_txn.svh"
    `include "bus_driver.svh"
    `include "bus_monitor.svh"
    `include "cnt_driver.svh"
    `include "out_monitor.svh"
    `include "pit_counter_model.svh"
    `include "scoreboard.svh"
    `include "pit_env.svh"
    `include "t_bus_decode.svh"
    `include "t_smoke.svh"

endpackage

`endif
