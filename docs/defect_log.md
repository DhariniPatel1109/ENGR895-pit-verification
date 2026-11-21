# Defect and Ambiguity Log

`D-xxx` is RTL disagreeing with the Intel 8253 datasheet. `A-xxx` is the datasheet being silent
or ambiguous, with the decision taken for this project.

Evidence for "Confirmed" entries: `results/defect_probe_2026-11-01.sv` and `.log`, run on
Verilator 5.020 with a control case for each entry, and the directed defect tests on VCS
X-2025.06-SP1 (`results/eda_regression_2026-11-21.log`), where each one ends with
`KNOWN-FAIL D-00x reproduced`: D-001 `t_mode0_after_tc`, D-002 `t_mode3_gate`, D-003
`t_load_clk_phase`, D-004 `t_gate_min_pulse`, D-005 `t_gate_high_at_start` (which also fires
`a_m1_gate_edge_only`).

## Defects

| ID | Date | Datasheet | RTL | Observed | Expected | Status |
|---|---|---|---|---|---|---|
| D-001 | 2026-11-01 | p. 1-310 Mode 0 | `KF8253_Counter.sv:302-303` | Count stops at 0. Mode 0, N=3, 12 CLKs: readback 0000 | "The counter continues to decrement after terminal count", so FFF8 | Confirmed (Verilator, VCS) |
| D-002 | 2026-11-01 | p. 1-311 Mode 3, Fig. 6 | `KF8253_Counter.sv:386-389`, `:496-497` | Mode 3, N=4, gate low at count 2, then high: OUT goes low on the first CLK, skipping the high half | Gate rising initiates a full count, so OUT stays high for N/2 = 2 CLKs. Gate low at count 4 behaves correctly | Confirmed (Verilator, VCS) |
| D-003 | 2026-11-01 | p. 1-310 Counter Loading | `KF8253_Counter.sv:240-243`, `:355-356` | Write ends with CLK high: count loads on the next falling edge alone, one CLK early | Load needs a rising and then a falling edge after the write | Confirmed (Verilator, VCS) |
| D-004 | 2026-11-01 | p. 1-316 tGW, tGS, tGH | `KF8253_Counter.sv:222-234` | Mode 1, 160 ns gate pulse around CLK rise, gone before CLK fall: no trigger | Pulse meets tGW=150, tGS=100, tGH=50, so it triggers. A pulse spanning CLK fall does trigger | Confirmed (Verilator, VCS) |
| D-005 | 2026-11-01 | p. 1-310 Mode 1, p. 1-311 Mode 5 | `KF8253_Counter.sv:224`, `:234` | Mode 1, gate held high from reset, no CLK before load: OUT goes low with no gate edge | No rising edge, so OUT stays high. With CLK running before the load, OUT stays high correctly | Confirmed (Verilator, VCS) |

## Ambiguities

| ID | Date | Datasheet | RTL | Issue | Decision | Status |
|---|---|---|---|---|---|---|
| A-001 | 2026-11-01 | p. 1-310 General | `KF8253_Counter.sv:69-71`, `:457-459` | The 8253 has no reset pin and state is undefined before programming. The DUT adds `reset` | Check the RTL-defined state as R42 and report it as RTL-defined | Open |
| A-002 | 2026-11-01 | p. 1-308 table | `KF8253.sv:152-153` | The datasheet tri-states the bus. The DUT has split buses and drives 00 when idle | Treat 00 as the idle value; do not check Z | Open |
| A-003 | 2026-11-01 | p. 1-311 Modes 2, 3 | `KF8253_Counter.sv:376-378`, `:488` | N=1 is not addressed. By inspection, not simulated | Directed test records the behaviour; exclude N=1 from modes 2 and 3 random stimulus | Open |
| A-004 | 2026-11-01 | p. 1-310 BCD | `KF8253_Counter.sv:301-338` | Non-decimal digits (A–F) in BCD mode are undefined | Constrain random stimulus to legal digits; record behaviour in one directed test | Open |
| A-005 | 2026-11-01 | p. 1-311 Mode 2 | `KF8253_Counter.sv:140-143`, `:165-167` | A reload between the two bytes of a two-byte write can use a half-updated count. The datasheet does not cover this case | Keep as a directed test and record the result | Open |
| A-006 | 2026-11-01 | p. 1-314 | `KF8253_Counter.sv:97-110` | Latch then control word with no read, and a second latch before the read, are not specified. By inspection the flag stays set in both | Follows C4 in random stimulus; one directed test records behaviour | Open |
| A-007 | 2026-11-01 | p. 1-310 Mode 0 | `KF8253_Counter.sv:259-270`, `:421-424`, `:460-462` | "1st byte stops counting" does not say what happens to the count or OUT. By inspection the RTL clears the count, and modes 0 and 4 stop on byte 1 | Model holds the count, so a mismatch here is reviewed before it is classed | Open |
| A-008 | 2026-11-01 | p. 1-308 table | `KF8253_Control_Logic.sv:48`, `:84` | RD and WR low together is absent from the truth table | Forbidden by C3 | Open |
| A-009 | 2026-11-01 | p. 1-308, p. 1-316 | `KF8253_Control_Logic.sv:54-62`, `KF8253_Counter.sv:212-219` | The DUT adds a system `clock` not in the datasheet and samples asynchronous inputs on it without a synchronizer | Limits set by C1, C2 and C6 | Open |
