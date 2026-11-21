//
// count_stim
// One random count for a counter whose mode, RL and BCD setting are fixed by the caller.
// Constraints keep the stimulus inside what the datasheet defines and away from known
// RTL defects and open ambiguities:
//   - no N=1 in modes 2 and 3 (A-003)
//   - BCD digits 0-9 only (A-004)
//   - MSB-only counts stay small enough to reach terminal count now and then
//
class count_stim;
    rand int unsigned   value;      // the count as a number, 1 to 9999 / 65535
    int                 mode;
    bit         [1:0]   rl;
    bit                 bcd;

    constraint c_range {
        value inside {[1:2000]};
        (mode inside {2, 3}) -> value >= 2;
        bcd -> value <= 9999;
        // :/ spreads each weight over its range, so N=1 and N=2 come up as often as
        // the plan needs (:= would weight every value alone and bury them).
        value dist { [1:2] :/ 10, [3:15] :/ 50, [16:300] :/ 30, [301:2000] :/ 10 };
    }

    // The value must fit the bytes RL lets through.
    constraint c_rl {
        (rl == 2'b01) -> value <= (bcd ? 99 : 255);
        (rl == 2'b10) -> value inside {[1:3]};      // MSB byte; the count is value * 256
    }

    function bit [15:0] reg_value();
        int v = value;
        if (rl == 2'b10)
            return bcd ? {4'(v / 10), 4'(v % 10), 8'h00} : {8'(v), 8'h00};
        if (!bcd)
            return v[15:0];
        return {4'(v / 1000), 4'((v / 100) % 10), 4'((v / 10) % 10), 4'(v % 10)};
    endfunction
endclass

//
// t_random
// Constrained-random stimulus across all three counters: control words in every mode,
// RL and BCD setting, loads and reloads, latches, reads, gate changes and runs of CLK.
// The scoreboard checks everything; the test itself only chooses what happens next.
//
// +ITERS=<n> sets the number of steps (default 800). +SEED picks the sequence.
//
// Stimulus rules (plan section 3 and the defect log):
//   - writes happen with every CLK stopped low (C6, avoids D-003)
//   - gates change only through set_gate(), so only while CLK is low (C7, avoids D-004)
//   - the environment primes CLK after reset (avoids D-005)
//   - in mode 3 the gate goes low only above count 3 (avoids D-002)
//   - a latch is always followed by its full read (C4, A-006)
//   - reads after a wrap are not checked by the scoreboard (D-001)
//
class t_random extends pit_test;
    int     iters = 800;
    bit     [2:0]   mode_code [3];  // last mode code given to each counter

    function new(virtual pit_if vif);
        super.new(vif);
        void'($value$plusargs("ITERS=%d", iters));
    endfunction

    virtual task body();
        $display("[TEST] --- t_random iters=%0d", iters);
        for (int k = 0; k < iters; k++) begin
            randcase
                12: do_program();
                10: do_reload();
                 6: do_latch_read();
                 6: do_read();
                10: do_gate();
                40: do_tick();
                 2: do_illegal();
            endcase
        end
        foreach (mode_code[i])
            env.clk.set_gate(i, 1'b1);
        env.clk.tick(3'b111, 20);
    endtask

    function int pick_counter();
        return $urandom_range(2, 0);
    endfunction

    task do_program();
        int         c    = pick_counter();
        bit [2:0]   m    = 3'($urandom_range(5, 0));
        bit [1:0]   r    = 2'($urandom_range(3, 1));
        bit         b    = $urandom_range(1, 0);

        // Modes 2 and 3 may use either M2 value (R10).
        if (m[1] && $urandom_range(1, 0))
            m[2] = 1'b1;
        mode_code[c] = m;

        // Mode 3 with a low gate and a small count would set up D-002 on the next rise.
        if (m[1:0] == 2'b11)
            env.clk.set_gate(c, 1'b1);

        ctrl_word(c, r, m, b);
        load_random(c);
    endtask

    task do_reload();
        int c = pick_counter();
        if (env.sb.model[c].configured)
            load_random(c);
    endtask

    task load_random(int c);
        count_stim s = new();
        pit_counter_model m = env.sb.model[c];

        s.mode = m.mode;
        s.rl   = m.rl;
        s.bcd  = m.bcd;
        if (!s.randomize())
            $fatal(1, "[TEST] count_stim randomize failed");
        load16(c, s.reg_value());
    endtask

    task do_latch_read();
        int         c = pick_counter();
        bit [15:0]  v;
        if (!env.sb.model[c].configured)
            return;
        latch(c);
        if ($urandom_range(1, 0))
            env.clk.tick(3'b111, $urandom_range(4, 1));
        read16(c, v);
    endtask

    task do_read();
        int         c = pick_counter();
        bit [15:0]  v;
        if (env.sb.model[c].configured)
            read16(c, v);
    endtask

    task do_gate();
        int                 c = pick_counter();
        pit_counter_model   m = env.sb.model[c];
        bit                 high = env.clk.gate_q[c];

        if (high) begin
            if (m.mode == 3 && m.running && m.count <= 3)
                return;
            env.clk.set_gate(c, 1'b0);
            // Modes 1 and 5 mostly see a full trigger pulse.
            if (m.mode inside {1, 5} && $urandom_range(3, 0) != 0)
                env.clk.set_gate(c, 1'b1);
        end
        else begin
            if (m.mode == 3 && m.running && m.count <= 3)
                return;
            env.clk.set_gate(c, 1'b1);
        end
    endtask

    task do_tick();
        bit [2:0] mask = 3'($urandom_range(7, 1));
        env.clk.tick(mask, $urandom_range(30, 1));
    endtask

    // R8 in random traffic: SC=11 must change nothing.
    task do_illegal();
        ctrl_word_illegal(2'($urandom_range(3, 1)), 3'($urandom_range(7, 0)), 1'($urandom_range(1, 0)));
    endtask
endclass
