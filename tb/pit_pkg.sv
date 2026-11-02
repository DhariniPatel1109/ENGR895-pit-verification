`ifndef PIT_PKG_SV
`define PIT_PKG_SV

//
// pit_pkg
// All testbench classes. Include order follows class dependencies.
//
package pit_pkg;

    typedef enum {CTRL_WORD, LOAD_LSB, LOAD_MSB, LATCH, READ} bus_kind_e;

    `include "bus_txn.svh"
    `include "bus_driver.svh"
    `include "bus_monitor.svh"
    `include "pit_env.svh"
    `include "t_bus_decode.svh"

endpackage

`endif
