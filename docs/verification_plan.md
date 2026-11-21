# Verification Plan — KF8253 Programmable Interval Timer

ENGR 895, Dharini Patel, San Francisco State University, Fall 2026.
Covers the first PCE timeline item: DUT selection, specification extraction, coverage plan.

All page numbers refer to `docs/intel_8253_datasheet.pdf` (Intel 8253/8253-5, pp. 1-307 to 1-317).

## 1. DUT selection

The DUT is `kitune-san/KF8253`, vendored unmodified in `dut/` under the MIT license. It was
chosen for three reasons:

- It has an independent public specification, the Intel datasheet, so the checks are not
  derived from the code they check.
- Six modes, BCD and gate behaviour give a large state space from a small amount of RTL.
- It is small enough to run on EDA Playground within the runtime cap.

The original author's testbench has no self-checking, so passing it (`results/eda_smoke_dut_2026-10-04.log`)
shows only that the DUT compiles and simulates under VCS.

## 2. Scope

In scope: bus interface, control word, count loading, modes 0–5, binary and BCD counting,
gate behaviour, reading and latching, and counter independence.

Out of scope: DC characteristics, capacitance, and AC bus timing in nanoseconds (RTL
simulation has no pad delays). The exception is gate and count clock timing, kept in R34
because it decides whether a legal input is seen at all.

## 3. Environment constraints

These rules keep stimulus legal for the synchronous RTL. They are enforced by `rand`
constraints in `bus_txn` or `count_stim`, or by how `tb_top` and `cnt_driver` generate clocks
and gates.
A deliberate violation is a directed test, not random stimulus.

| ID | Constraint | Why |
|---|---|---|
| C1 | `clock` runs at 4× or more of the fastest counter CLK | RTL samples CLK on `clock` falling edges with no synchronizer (A-009) |
| C2 | `wr_n` and `rd_n` stay low for 2 or more `clock` cycles | A pulse between `clock` edges is never seen (A-009) |
| C3 | `rd_n` and `wr_n` are never low together | Combination absent from the truth table, p. 1-308 (A-008) |
| C4 | Two-byte reads finish before the next count write to that counter | Required by p. 1-313 and p. 1-314 |
| C5 | Reset is applied before the first control word | The 8253 has no reset pin; the DUT adds one (A-001) |
| C6 | Counter CLK and gate change on the `clock` rising edge | Keeps them half a cycle from the falling edge where the RTL samples (A-009) |
| C7 | A gate changes only while its CLK is low, and each gate level is held across at least one CLK rise | The datasheet samples the gate at the CLK rise (tGS, tGH, p. 1-316) and the RTL acts at the CLK fall; this makes both see the same level. Deliberate violations are the D-004 test |

## 4. Requirements

Every check named below exists in `tb/` and has run on VCS
(`results/eda_regression_2026-11-21.log`, 14 runs): every directed test and five random seeds
pass with no mismatch and no assertion failure, each known-defect test reproduces its defect,
and `+BREAK_MODEL` produces 85 mismatches. After coverage closure
(`results/eda_regression_2026-11-21_closure.log`, `results/coverage/coverage_closure.md`):
functional 100%, assertions 100%, `KF8253_Counter` line 98.28%, condition 99.39%, toggle
98.77%, branch 97.30%, with every remaining DUT hole waived as unreachable (W1–W8).
The model and every assertion were cross-checked against the DUT on Verilator at pin level
(about 260,000 OUT checks over 6 random seeds, no mismatch, no assertion failure, and each
assertion shown to trigger when its consequent is inverted).
Names: assertions `a_<area>_<check>`, coverage bins `cp_*`/`cx_*`, tests `t_*`.

### Bus interface

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R1 | `A1A0` = 00/01/10 with WR low loads counter 0/1/2; 11 writes the control word | p. 1-308 table | `t_bus_decode`, `cp_bus_addr` |
| R2 | `A1A0` = 00/01/10 with RD low reads counter 0/1/2 | p. 1-308 table | `t_bus_decode`, scoreboard read check, `cp_bus_addr` |
| R3 | Control word cannot be read; RD at `A1A0`=11 is a no-op | p. 1-309, p. 1-314 | `a_bus_ctrl_read_noop` |
| R4 | With CS high, no read or write takes effect | p. 1-308 | `a_bus_cs_blocks_access` |
| R5 | CS has no effect on the actual operation of the counters | p. 1-308 | `t_cs_toggle_counting`, scoreboard OUT check |
| R6 | RD and WR both high is a no-op | p. 1-308 table | `a_bus_idle_noop` |

### Control word

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R7 | SC selects counter 0, 1 or 2; the other counters are unchanged | p. 1-310 | `a_ctrl_own_write_only`, `t_ctrl_independent`, `cp_ctrl_sc` |
| R8 | SC=11 is illegal and has no effect | p. 1-310 | `a_ctrl_illegal_sc_noeffect`, `t_ctrl_illegal`, `cp_ctrl_sc.illegal` |
| R9 | RL selects latch, MSB only, LSB only, or LSB then MSB | p. 1-310 | `cx_mode_bcd_rl` |
| R10 | M selects the mode; M2 is a don't-care for modes 2 and 3 | p. 1-310 | `cp_ctrl_mode` (bins for 010, 110, 011, 111), scoreboard OUT check |
| R11 | BCD selects 16-bit binary or 4-decade BCD counting | p. 1-310 | `cx_mode_bcd_rl` |
| R12 | Control words may be written in any counter order | p. 1-313 | `t_prog_order`, `cp_prog_order` |
| R13 | Counters are fully independent in mode and counting | p. 1-309 | `t_three_counters`, `cx_counters_active` |

### Count loading

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R14 | Count bytes are loaded exactly as RL programmed | p. 1-313 | `t_load_rl`, `cx_mode_bcd_rl`, scoreboard |
| R15 | Count loads only after the write plus a rising and a falling CLK edge (D-003) | p. 1-310 Counter Loading | `t_load_clk_phase`, `cp_load_clk_phase` |
| R16 | Count 0 means 2^16 in binary and 10^4 in BCD | p. 1-313 | `t_count_max`, `cp_count_class.zero` |
| R17 | Count may be loaded at any time after the control word | p. 1-313 | `t_load_delay`, `cp_load_timing` |

### Modes

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R18 | Mode 0: OUT low after mode set, stays low until terminal count, then high until reload | p. 1-310 | `a_m0_out_low_before_tc`, scoreboard, `t_mode0` |
| R19 | Mode 0: counter continues to decrement after terminal count (D-001) | p. 1-310 | `t_mode0_after_tc`, scoreboard read check |
| R20 | Mode 0: rewriting during count: 1st byte stops, 2nd byte starts new count | p. 1-310 | `t_mode0_rewrite`, `cp_bus_rewrite` |
| R21 | Mode 1: OUT goes low on the count after the gate rising edge, high at terminal count | p. 1-310 | `a_m1_gate_edge_only`, scoreboard, `t_mode1` |
| R22 | Mode 1: retriggerable; low for the full count after any rising edge; new count takes effect at next trigger | p. 1-310 | `t_mode1_retrigger`, `cp_gate_event` |
| R23 | Mode 2: OUT low for exactly one CLK; period equals N | p. 1-311 | `a_m2_low_one_clk`, scoreboard, `t_mode2` |
| R24 | Mode 2: reload does not affect the present period; next period uses the new value | p. 1-311 | `t_mode2_reload`, `cp_load_timing` |
| R25 | Mode 2: gate low forces OUT high at once; gate rising restarts from the initial count | p. 1-311 | `a_m2_gate_low_out_high`, `t_mode2_gate` |
| R26 | Mode 3 even N: OUT high N/2, low N/2 | p. 1-311 | `a_m3_duration`, scoreboard, `t_mode3`, `cp_count_parity.even` |
| R27 | Mode 3 odd N: OUT high (N+1)/2, low (N−1)/2 | p. 1-311 | `a_m3_duration`, scoreboard, `cp_count_parity.odd` |
| R28 | Mode 3: gate low stops counting and forces OUT high; gate rising initiates a full count (D-002) | p. 1-311 Fig. 6 | `t_mode3_gate`, `cp_gate_vs_count` |
| R29 | Mode 4: OUT high after mode set, low for one CLK at terminal count, then high | p. 1-311 | `a_m4_strobe_one_clk`, scoreboard, `t_mode4` |
| R30 | Mode 4: reloading restarts counting from the new number; gate low inhibits counting | p. 1-311 | `t_mode4_reload`, `cp_gate_event` |
| R31 | Mode 5: starts after gate rising edge, low for one CLK at terminal count, retriggerable | p. 1-311 | `a_m5_gate_edge_only`, `a_m5_strobe_one_clk`, `t_mode5` |

### Gate

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R32 | Gate action matches Fig. 6 for every mode and level or edge | p. 1-311 Fig. 6 | `cx_mode_gate`, scoreboard |
| R33 | Modes 1 and 5 react to the rising edge only, not to a held level (D-005) | p. 1-310, p. 1-311 | `a_m1_gate_edge_only`, `a_m5_gate_edge_only`, `t_gate_high_at_start` |
| R34 | A gate pulse meeting tGW, tGS and tGH is recognised (D-004) | p. 1-316 | `t_gate_min_pulse`, `cp_gate_pulse_width` |

### Reading and latching

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R35 | First read returns LSB, second returns MSB, when two bytes are programmed | p. 1-314 | `t_read_order`, scoreboard read check |
| R36 | Simple read returns the count when counting is inhibited | p. 1-314 | `t_read_inhibited`, `cp_read_kind`, `cp_read_when` |
| R37 | Latch command (RL=00) captures the count without disturbing counting | p. 1-314 | `t_latch`, scoreboard, `cp_read_kind` |
| R38 | Latch command does not change the mode | p. 1-314 | `a_ctrl_latch_keeps_mode` |
| R39 | Latched value is held until the programmed read completes | p. 1-314 | `t_latch_hold`, scoreboard read check |

### BCD

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R40 | BCD counting decrements across decades; 0100 goes to 0099 | p. 1-310 | `t_bcd_borrow`, `cp_bcd_borrow` |
| R41 | Mode 3 even and odd rules hold in BCD | p. 1-310, p. 1-311 | `cx_mode_bcd_rl`, `cp_count_parity`, `t_bcd_borrow`, scoreboard |

### RTL-defined behaviour (no datasheet basis)

| ID | Requirement | Source | Checked by |
|---|---|---|---|
| R42 | After reset each OUT is low and each counter idles in mode 0 | RTL only; A-001 | `a_rst_out_state` |

## 5. Coverage plan

| Bin | Contents | Requirements |
|---|---|---|
| `cx_mode_bcd_rl` | Per counter: mode × BCD × RL (LSB, MSB, LSB+MSB) | R9, R11, R14, R41 |
| `cp_ctrl_sc` | Counters 0, 1, 2; illegal | R7, R8 |
| `cp_ctrl_mode` | All eight M codes | R10 |
| `cp_count_class` | zero (2^16 or 10^4), 1, 2, small (3–15), mid (16–4095), large, max (FFFF or 9999) | R16 |
| `cp_count_parity` | odd; even | R26, R27, R41 |
| `cp_gate_event` | Held high, pulsed low, rising edge mid-count, edge at terminal count | R22, R30 |
| `cx_mode_gate` | Mode × gate event | R32 |
| `cp_gate_vs_count` | Gate low at each count phase, including the reload boundary | R28 |
| `cp_gate_pulse_width` | Pulse around CLK rise only; pulse spanning CLK fall; pulse with no CLK edge | R34 |
| `cp_load_timing` | Before the first load, before, at and after terminal count | R17, R24 |
| `cp_load_partial` | LSB-only reload while the counter runs | R24 |
| `cp_load_clk_phase` | Write ends with CLK low; write ends with CLK high | R15 |
| `cp_read_kind` | Latched, unlatched | R36, R37 |
| `cp_read_when` | Before the first load; mid-count; after terminal count | R36, R37 |
| `cp_bus_addr` | Read and write at each address | R1, R2 |
| `cp_bus_rewrite` | Back-to-back writes; write N while M counts; control word rewrite mid-count | R20 |
| `cp_prog_order` | Each order of programming the three counters | R12 |
| `cx_counters_active` | Two and three counters running together in different modes | R13 |
| `cp_bcd_borrow` | Borrow across each decade boundary | R40 |

Code coverage (line, branch, toggle) is collected on `KF8253_Counter.sv`. Closure target is
100% functional, with any exclusion justified in writing in `results/coverage/`. Reached on
2026-11-21: 100% functional; the triage and the eight waivers are in
`results/coverage/coverage_closure.md`.

## 6. Handling known defects

The reference model follows the datasheet, not the RTL, so confirmed defects will fail in the
scoreboard. Each defect has one directed test (`t_mode0_after_tc` D-001, `t_mode3_gate` D-002,
`t_load_clk_phase` D-003, `t_gate_min_pulse` D-004, `t_gate_high_at_start` D-005) whose
mismatch lines carry the `D-xxx` tag and whose result line reads `KNOWN-FAIL`. Random and
other directed stimulus stays clear of the defects (C6, C7, CLK priming after reset, mode 3
gate rule), so a mismatch there is a new finding. The RTL is not changed to make a check pass.

Reads the datasheet leaves undefined are not compared: before the first load, and between a
count write and the CLK edge that loads it ("any read of the counter prior to that falling
clock edge may yield invalid data", p. 1-310). Reads after a wrap are compared only in the
D-001 test.

## 7. Traceability summary

42 requirements, each with at least one named check. The coverage table lists the
requirements for each bin; every bin named in section 4 appears in section 5.
