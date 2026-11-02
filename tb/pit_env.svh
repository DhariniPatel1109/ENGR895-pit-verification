//
// pit_env
// Owns the bus agent. The scoreboard and counter agents attach here in later milestones.
//
class pit_env;
    mailbox #(bus_txn)  drv_mbx;
    mailbox #(bus_txn)  mon_mbx;
    bus_driver          drv;
    bus_monitor         mon;

    function new(virtual pit_if vif);
        drv_mbx = new();
        mon_mbx = new();
        drv     = new(vif, drv_mbx);
        mon     = new(vif, mon_mbx);
    endfunction

    task start();
        fork
            mon.run();
        join_none
        drv.reset();
        fork
            drv.run();
        join_none
    endtask
endclass

//
// pit_test
// Base for all tests. Each access waits for the monitor, so sent and observed traffic are
// compared one for one; this is what ties driver and monitor together until the scoreboard.
//
virtual class pit_test;
    pit_env         env;
    int unsigned    errors;

    function new(virtual pit_if vif);
        env = new(vif);
    endfunction

    pure virtual task body();

    task run();
        env.start();
        body();
        if (errors == 0)
            $display("[TEST] PASS");
        else
            $display("[TEST] FAIL errors=%0d", errors);
    endtask

    task transfer(bus_txn t, output bus_txn seen);
        env.drv_mbx.put(t);
        env.mon_mbx.get(seen);
        if (!t.matches_op(seen))
            fail($sformatf("sent [%s] but monitor saw [%s]", t.convert2string(), seen.convert2string()));
    endtask

    task ctrl_word(bit [1:0] c, bit [1:0] r, bit [2:0] m, bit b);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == CTRL_WORD; sel == c; rl == r; mode == m; bcd == b; })
            $fatal(1, "[TEST] ctrl_word randomize failed");
        transfer(t, seen);
    endtask

    task load(bus_kind_e k, bit [1:0] c, bit [7:0] value);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == k; sel == c; data == value; })
            $fatal(1, "[TEST] load randomize failed");
        transfer(t, seen);
    endtask

    task latch(bit [1:0] c);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == LATCH; sel == c; })
            $fatal(1, "[TEST] latch randomize failed");
        transfer(t, seen);
    endtask

    task read(bit [1:0] c, output bit [7:0] value);
        bus_txn t = new();
        bus_txn seen;
        if (!t.randomize() with { kind == READ; sel == c; })
            $fatal(1, "[TEST] read randomize failed");
        transfer(t, seen);
        value = seen.data;
    endtask

    function void check_range(string what, int value, int low, int high);
        if (value < low || value > high)
            fail($sformatf("%s = %0h, expected %0h to %0h", what, value, low, high));
        else
            $display("[TEST] ok %s = %0h", what, value);
    endfunction

    function void fail(string msg);
        errors++;
        $display("[TEST] ERROR %s", msg);
    endfunction
endclass
