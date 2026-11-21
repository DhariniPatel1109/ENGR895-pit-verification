# Coverage-Driven SystemVerilog Verification of an Open-Source Programmable Interval Timer

Dharini Patel
Master of Science in Electrical and Computer Engineering
San Francisco State University, School of Engineering
ENGR 895 Applied Research Project, Fall 2026

Committee chair: ______________________
Committee member: ______________________

> Draft v1, 2026-11-21. Front matter (title page, certification of approval, table of
> contents, lists of tables and figures) is to be moved into the Graduate Studies Word
> template before submission. Items marked **[confirm]** need a check before the final version.

---

## Abstract

Functional verification takes most of the effort in a digital design project, and its
quality is hard to measure: a testbench can reach full coverage and still miss bugs if its
checks are weak. This project builds and evaluates a coverage-driven, class-based
SystemVerilog verification environment for KF8253, an open-source register-transfer-level
(RTL) clone of the Intel 8253 programmable interval timer. The environment checks the RTL
against the Intel datasheet, not against the RTL itself, through a cycle-level reference
model written from the datasheet, a scoreboard, 16 SystemVerilog assertions and 12
covergroups, driven by directed and constrained-random tests. A verification plan of 42
requirements traces each datasheet rule to the check that covers it.

Run on Synopsys VCS, the 14-run regression passes with no unexplained mismatch, reaches
100% functional coverage, and covers 98.3% of lines, 99.4% of conditions, 98.8% of toggles
and 97.3% of branches in the counter module; every remaining code-coverage hole is shown to
be unreachable. The environment found five places where the RTL departs from the datasheet,
each reproduced by a directed test on two simulators. To measure the testbench itself, ten
single-line faults were injected into the RTL; all ten were detected. The results show that
a small, spec-driven environment can reach both coverage closure and full fault detection,
and that coverage holes and fault injection each exposed weaknesses that the other metric
did not.

---

## 1. Introduction

### 1.1 Motivation

Verification dominates the cost of modern chip design. The 2024 Wilson Research Group
functional verification study reports that only 14% of IC/ASIC projects reached first-silicon
success, the lowest figure in over two decades of the survey [6]. Most respins trace back to
logic or functional flaws, which is exactly what simulation-based verification is meant to
catch.

The standard industry answer is coverage-driven verification: constrained-random stimulus,
self-checking scoreboards, assertions, and functional coverage that tells the engineer when
the stimulus has exercised enough of the design [4], [5]. Coverage, however, only measures
what the stimulus reached. It says nothing about whether the checkers would notice a wrong
result. Mutation analysis, also called functional qualification, addresses that gap by
injecting faults into the design and checking that the testbench fails [7], [8].

### 1.2 Problem statement

The device under test (DUT) is KF8253 [2], a synchronous SystemVerilog implementation of the
Intel 8253 programmable interval timer [1]: three independent 16-bit counters, six counting
modes, binary and BCD counting, a gate input per counter, and a CPU bus for programming and
read-back. The original repository ships a directed testbench with no self-checking, so its
correctness against the datasheet had never been measured.

The project asks three questions:

1. Can a hand-built, spec-driven SystemVerilog environment verify this design to coverage
   closure within the limits of a free, browser-based simulator?
2. Does the RTL match the Intel datasheet, and where it does not, can each difference be
   reproduced and documented?
3. How good is the resulting testbench at catching bugs, measured independently of coverage?

### 1.3 Objectives

- Extract a requirements table from the Intel 8253 datasheet and trace every requirement to an
  assertion, a coverage bin or a test.
- Build a class-based environment with a reference model written from the datasheet, a
  scoreboard, assertions bound to the RTL, functional coverage, and directed plus
  constrained-random tests.
- Reach functional and code coverage closure, with a written reason for any exclusion.
- Log every RTL deviation from the datasheet and every ambiguity in the datasheet.
- Evaluate the testbench by injecting ten RTL faults and recording which check caught each.

### 1.4 Contributions

- A verification environment of about 2,860 lines of SystemVerilog for an 810-line RTL design,
  with a datasheet-derived reference model for all six counter modes, binary and BCD.
- Five confirmed RTL defects (D-001 to D-005), each with a minimal reproducing test, and nine
  documented specification ambiguities (A-001 to A-009).
- Coverage closure: 100% functional coverage and full DUT code coverage apart from eight
  waivers, each shown to be unreachable.
- A fault-injection study with a 10/10 detection rate, which also shows which test layer and
  which check catches each class of fault.
- A reproducible flow: every result in this report comes from a script in the project
  repository and a saved simulator log.

### 1.5 Scope

In scope are the bus interface, control word, count loading, all six modes, binary and BCD
counting, gate behaviour, reading and latching, and counter independence. Out of scope are
DC and AC electrical characteristics (an RTL simulation has no pad delays), and features the
8253 does not have, such as a prescaler or an interrupt controller protocol; the mode 0 OUT
pin, which the datasheet calls "interrupt on terminal count", is covered. This scope was
agreed with the project advisor.

### 1.6 Organization

Section 2 reviews background and related work. Section 3 describes the DUT and the
specification. Section 4 presents the verification plan, Section 5 the testbench, and
Section 6 the tool flow. Section 7 reports the results, Section 8 discusses them and their
limits, and Section 9 concludes.

---

## 2. Background and Related Work

### 2.1 The Intel 8253 programmable interval timer

The 8253 contains three 16-bit down-counters. Each is programmed by a control word that
selects the counter (SC), the read/load format (RL: least significant byte only, most
significant byte only, or both), the mode (M) and binary or BCD counting [1]. The six modes
are: 0, interrupt on terminal count; 1, programmable one-shot; 2, rate generator; 3, square
wave; 4, software-triggered strobe; 5, hardware-triggered strobe. A gate input enables
counting in some modes and triggers it in others (datasheet Fig. 6). A count of 0 means the
largest count, 2^16 in binary or 10^4 in BCD.

### 2.2 Coverage-driven verification

Directed tests check the cases an engineer thinks of; they scale poorly and miss
interactions nobody anticipated. Coverage-driven verification replaces most of them with
constrained-random stimulus and measures progress with functional coverage: covergroups that
record which combinations of interest have occurred [4], [5]. A self-checking scoreboard
compares the DUT with a reference model, and SystemVerilog assertions check temporal rules
continuously [3]. The Universal Verification Methodology (UVM) standardises the class
structure of such environments [9]; the same concepts (transaction, driver, monitor,
scoreboard, test) can be written without the UVM library, which is the approach taken here
(Section 5.8).

Recent master's theses follow this pattern for single IP blocks. Examples include a UVM
environment with a C++ reference model wrapped in a predictor [10], an automated
coverage-driven flow added to an existing SystemVerilog testbench [11], and a UVM
environment for an I2S master with a scoreboard and merged regression coverage [12]. Each
covers part of the flow; none measures the fault-detection ability of the finished testbench.

### 2.3 Measuring testbench quality: mutation analysis

Coverage is sensitive to how well the tests exercise the design but blind to whether the
checkers would detect an error [7]. Mutation testing, introduced for software by DeMillo,
Lipton and Sayward [13] and surveyed by Jia and Harman [14], injects small faults into the
code under test; a fault the tests detect is "killed", and one they miss points to a weak
check or a missing test. In hardware verification the same idea is called functional
qualification. Brownell describes using Synopsys Certitude for verification sign-off at
Analog Devices [8]. Lisherness, Lesperance and Cheng relate undetected mutants to functional
coverpoints to cut analysis effort [7], and Große et al. apply mutation-based qualification
to software tests for IP integration [15].

This project applies a lightweight form of the same method with no commercial tool: ten
hand-chosen single-line faults, each targeting a different part of the design, applied by a
script.

### 2.4 Gap addressed

Published student projects either stop at coverage or use a commercial qualification tool.
This project combines a datasheet-derived reference model, coverage closure with documented
waivers, discovery of real RTL defects, and a fault-injection evaluation, all on freely
available tools, and reports how the three kinds of evidence complement each other.

---

## 3. Design Under Test and Specification

### 3.1 KF8253

KF8253 [2] is vendored unmodified in the project repository (MIT licence, upstream commit
1b4dca3). It has three modules: `KF8253_Control_Logic` (bus decode and write strobes),
`KF8253_Counter` (one counter, instantiated three times) and the top `KF8253`. Unlike the real
8253, it is fully synchronous: a system `clock` samples every input, including each counter's
CLK and GATE, on its falling edge. The design therefore reacts to a counter clock edge one
system-clock cycle after the edge, and it needs the system clock to run well above the
counter clocks.

### 3.2 Why the datasheet, not the RTL, is the specification

A reference model written from the RTL would copy the RTL's bugs, and the comparison would
always pass. The checks in this project therefore come from the Intel datasheet [1] (Intel
1981 Peripheral Design Handbook, pp. 1-307 to 1-317). The RTL is used only for what the
datasheet cannot say: port names, the synchronous sampling edge, and internal signal names
for binding assertions.

### 3.3 Specification ambiguities

Where the datasheet is silent, the RTL cannot be wrong, so these cases are not counted as
defects. Nine were found and logged (A-001 to A-009), for example the state after reset (the
8253 has no reset pin), BCD counts containing non-decimal digits, and RD and WR low together.
For each one the project records a decision: avoid it in random stimulus, record the RTL's
behaviour in a directed test, or accept the RTL's choice as a design difference. Appendix C
lists all nine. **[confirm: final treatment of A-001 to A-009 with advisor]**

---

## 4. Verification Plan

### 4.1 Requirements and traceability

The datasheet was read section by section and turned into 42 requirements (R1 to R42) in
eight groups: bus interface (R1 to R6), control word (R7 to R13), count loading (R14 to R17),
modes (R18 to R31), gate (R32 to R34), reading and latching (R35 to R39), BCD (R40, R41) and
one RTL-defined behaviour (R42, reset state). Every requirement names the assertion, coverage
bin or test that checks it, so none is left untested (Appendix A).

### 4.2 Environment constraints

The synchronous RTL needs some rules that the asynchronous 8253 does not. These are
enforced by the stimulus, and each deliberate violation is a separate directed test:

| ID | Constraint | Reason |
|---|---|---|
| C1 | System clock at least 4x the fastest counter clock | The RTL samples CLK with no synchronizer |
| C2 | RD and WR low for at least 2 system clocks | A shorter pulse is never sampled |
| C3 | RD and WR never low together | Not in the datasheet truth table |
| C4 | Two-byte reads finish before the next count write | Datasheet pp. 1-313, 1-314 |
| C5 | Reset before the first control word | The DUT adds a reset pin |
| C6 | Counter CLK and GATE change on the system-clock rising edge | Half a cycle from the RTL's sampling edge |
| C7 | GATE changes only while CLK is low and each level is held across a CLK rise | The datasheet samples GATE at the CLK rise (tGS, tGH, p. 1-316) |

### 4.3 Coverage model

Twelve covergroups implement the plan's coverage bins: control word fields and illegal
select (`cg_ctrl`); counter by mode by BCD by RL, 108 cells (`cg_cfg`); count class, parity,
load timing and the CLK phase at load (`cg_load`); gate events by mode (`cg_gate`); gate low
within a mode 3 period (`cg_gate_m3`); gate pulse width (`cg_pulse`); read kind and timing
(`cg_read`); bus address by direction (`cg_bus`); rewrites (`cg_rewrite`); programming order
(`cg_order`); counters active together (`cg_active`); and BCD borrows by digit (`cg_bcd`).
Code coverage (line, condition, toggle, branch) is collected on all three RTL modules.

---

## 5. Testbench Architecture

### 5.1 Overview

```mermaid
flowchart LR
  T[test: directed / random] --> D[bus_driver]
  T --> CD[cnt_driver: CLK and GATE]
  D --> IF((pit_if))
  CD --> IF
  IF --> DUT[KF8253]
  DUT --> IF
  IF --> BM[bus_monitor]
  IF --> OM[out_monitor]
  BM --> SB[scoreboard]
  OM --> SB
  SB --> M[3 x pit_counter_model]
  SB --> COV[pit_cov: 12 covergroups]
  SVA[pit_assertions, bound to KF8253 and each counter] -.-> DUT
```

*Figure 1. Testbench structure.*

All classes live in one package (`pit_pkg`), included file by file because EDA Playground
compiles only two top files. The interface `pit_if` drives and samples on the system-clock
rising edge through clocking blocks, half a cycle away from the DUT's falling-edge sampling.

| Component | File | Lines | Role |
|---|---|---|---|
| Interface | `pit_if.sv` | 41 | Bus and counter pins, clocking blocks |
| Transaction | `bus_txn.svh` | 49 | Randomizable bus access with legality constraints |
| Bus driver / monitor | `bus_driver.svh`, `bus_monitor.svh` | 173 | Pin-level bus protocol; monitor rebuilds transactions from pins only |
| Counter driver | `cnt_driver.svh` | 127 | Three counter clocks and gates, enforcing C6 and C7 |
| OUT monitor | `out_monitor.svh` | 89 | Reports every CLK edge with OUT and GATE, and gate pulses |
| Reference model | `pit_counter_model.svh` | 341 | One datasheet counter per instance |
| Scoreboard | `scoreboard.svh` | 134 | Steps the models, compares OUT and read data |
| Coverage | `pit_cov.svh` | 283 | The 12 covergroups |
| Environment and test base | `pit_env.svh` | 245 | Wiring, reset, helpers, pass/fail rules |
| Tests | `t_smoke`, `t_bus_decode`, `t_directed`, `t_random` | 941 | 5 smoke scenarios, 29 directed scenarios, constrained-random |
| Assertions | `pit_assertions.sv` | 306 | 16 assertions and 6 covers, bound to the RTL |

### 5.2 Reference model

The model is a plain class stepped once per counter-clock edge, one instance per counter,
with each rule commented with its datasheet page. Three design decisions matter:

- **Loading.** A written count loads only after a CLK rising edge and then a falling edge
  (p. 1-310). In modes 2 and 3 a reload waits for the next period; in modes 1 and 5 it waits
  for the next gate trigger.
- **Gate sampling.** The datasheet times the gate against the CLK rising edge (tGS, tGH). The
  model therefore samples GATE only at CLK rises and treats a high sample after a low one as
  the rising edge of Fig. 6. An earlier version that latched any gate edge produced false
  mismatches for pulses no CLK rise could see; those pulses are illegal stimulus, which led
  to constraint C7.
- **Undefined reads.** The datasheet states that a read before the loading CLK edge "may yield
  invalid data" (p. 1-310). The model marks such reads, and reads before the first load, as
  not comparable instead of guessing a value.

The count is held as a number (1 to 65,536, or 1 to 10,000 in BCD) and converted to register
bits only on a read, which keeps BCD arithmetic out of the counting logic.

### 5.3 Scoreboard

The scoreboard runs on the system-clock falling edge, after both monitors have sampled. It
steps the matching model on every CLK edge and compares OUT on every falling edge, and
compares every read whose value the datasheet defines. A test that reproduces a known defect
tags its mismatches with the defect ID, so its log reads `KNOWN-FAIL D-00x reproduced`
rather than a plain failure. A `+BREAK_MODEL` switch offsets every model load by one to prove
that the scoreboard fires.

### 5.4 Assertions

Five assertions on the top level check the bus: RD and WR never overlap, a read at the
control address is a no-op, CS high blocks every access, idle is a no-op, and SC=11 reaches no
counter. Eleven more are bound to every counter instance: the reset state, control registers
changed only by their own control word, the latch command leaving the mode alone, mode 0 OUT
low before terminal count, mode 1 and 5 starting only on a gate edge, mode 2 OUT low for one
clock and forced high by a low gate, mode 3 half-period lengths, and the one-clock strobes of
modes 4 and 5. Assertions read RTL-internal state (the count, the mode register) because
terminal count exists only there; the expected behaviour still comes from the datasheet.

### 5.5 Tests

- **Smoke (`t_smoke`):** five scenarios for modes 0, 2 and 3, the three RL formats and latching.
- **Directed (`t_directed`):** 24 scenarios that should pass, one for each requirement random
  stimulus does not reach on its own, for example a full 65,536-clock period (`t_count_max`),
  all 108 configuration cells (`t_cfg_sweep`), WR and RD strobes with CS high (`t_cs_blocks`),
  and five scenarios that reproduce the known defects.
- **Constrained-random (`t_random`):** 800 steps per seed across all three counters: control
  words in every mode, RL and BCD setting, loads and reloads, latches, reads, gate changes and
  runs of CLK. Constraints keep the stimulus legal and away from the known defects, so a
  random failure means a new finding.

### 5.6 Handling known defects

Random stimulus avoids the five defect windows (for example, writes only while CLK rests low
avoid D-003, and priming the counter clocks after reset avoids D-005). Each defect instead has
its own directed test. This keeps random regressions clean without hiding a defect, and any
mismatch in random traffic is new.

### 5.7 Coverage collection

The scoreboard calls the coverage class with the model state at each event, so every bin is
measured from observed traffic and the datasheet model, never from what a test meant to do.

### 5.8 Why not the UVM library

The approved proposal specifies a hand-built class-based environment. Each class maps directly
onto a UVM role (transaction, driver, monitor, scoreboard, environment, test). Writing them
by hand keeps the code small enough to read in full, avoids UVM's phasing and factory
machinery for a single-agent design, and fits EDA Playground's file limits. Porting to UVM
would mainly mean replacing the mailboxes with TLM ports and the test base with `uvm_test`.

---

## 6. Tool Flow

| Tool | Use |
|---|---|
| Synopsys VCS X-2025.06-SP1 on EDA Playground | Sign-off simulation, functional and code coverage, `urg` merging |
| Verilator 5.020 (WSL) | Lint of RTL, interface and assertions; type-checking the testbench; a pin-level cross-check of the model against the DUT |
| `run.bash` | Compiles once, runs the 14-run regression, prints one result line per run and the merged coverage, including every uncovered bin, line and toggle |
| `run_mutants.bash` | Fault-injection study (Section 7.4) |
| `tools/make_eda_bundle.py` | Rebuilds every EDA Playground file from the repository |

Before the first VCS run, the reference model was cross-checked against the DUT on Verilator
with a separate pin-level harness: about 260,000 OUT comparisons over six random seeds with
no unexplained mismatch, and every assertion shown to fire when its consequent is inverted.
This caught two model errors (gate sampling and undefined reads, Section 5.2) before they
cost a VCS run.

---

## 7. Results

All results are from Synopsys VCS. Logs are in the repository's `results/` folder.

### 7.1 Regression

| Run | Result | Scoreboard checks | Assertion failures |
|---|---|---|---|
| `t_smoke` | PASS | 251 | 0 |
| `t_bus_decode` | PASS | own range checks | 0 |
| `t_directed` (24 scenarios) | PASS | 76,604 | 0 |
| `t_random`, seeds 1 to 5 | PASS (all) | 47,385 in total | 0 |
| 5 known-defect tests | KNOWN-FAIL, each defect reproduced | 80 in total | 1 (expected, D-005) |
| `+BREAK_MODEL` | FAIL, 85 mismatches | 251 | 0 |

*Table: final regression (`results/eda_regression_2026-11-21_closure.log`).*

The passing runs made about 124,000 scoreboard comparisons with no mismatch. The
`+BREAK_MODEL` run shows the comparison is live.

### 7.2 RTL defects found

| ID | Datasheet rule | Observed in the RTL | RTL location |
|---|---|---|---|
| D-001 | Mode 0: "the counter continues to decrement after terminal count" (p. 1-310) | The count stops at 0; a read returns 0000 instead of FFF8 | `KF8253_Counter.sv:302-303` |
| D-002 | Mode 3: a gate rising edge starts a full count (Fig. 6) | Gate low at count 2 and then high makes OUT go low at once, skipping the high half | `KF8253_Counter.sv:386-389, 496-497` |
| D-003 | A count loads after a CLK rising and then falling edge (p. 1-310) | A write that ends with CLK high loads on the next falling edge alone, one clock early | `KF8253_Counter.sv:240-243, 355-356` |
| D-004 | A gate pulse meeting tGW, tGS and tGH is recognised (p. 1-316) | A 160 ns mode 1 trigger pulse around the CLK rise, gone before the fall, is missed | `KF8253_Counter.sv:222-234` |
| D-005 | Modes 1 and 5 react to a gate rising edge only (pp. 1-310, 1-311) | With the gate high since reset and no CLK before the load, mode 1 fires with no edge | `KF8253_Counter.sv:224, 234` |

Each defect was first found with a probe on Verilator, then reproduced by its own directed
test on VCS. Each defect test also contains a control case that passes, which pins the defect
to the stated condition. D-005 is also caught by the assertion `a_m1_gate_edge_only`.

### 7.3 Coverage closure

| Metric | First full regression | After closure |
|---|---|---|
| Functional coverage (12 covergroups) | 95.91% | **100.00%** |
| Assertion coverage | 100.00% | 100.00% |
| `KF8253` line / toggle / branch | 100 / 100 / 100 | 100 / 100 / 100 |
| `KF8253_Control_Logic` condition | 96.61% | **100.00%** |
| `KF8253_Counter` line / condition / toggle / branch | 97.84 / 98.79 / 96.32 / 96.62 | **98.28 / 99.39 / 98.77 / 97.30** |

Triage of the first regression found that two holes came from errors in the testbench, not
missing tests:

- **A stimulus bug.** The random count distribution used `:=`, which gives each value its own
  weight, so the 1,700 values from 301 to 2,000 outweighed N=1 and N=2 and those counts almost
  never occurred. Changing to `:/` (weight per range) fixed it and doubled the number of
  scoreboard checks per random run.
- **A coverage-model flaw.** A least-significant-byte-only load was always classed as a
  "partial reload", so it could never count as a load at terminal count. Partial reload became
  its own coverpoint.

The other holes were closed with five new directed scenarios. Eight items remain uncovered and
are waived as unreachable (Appendix B): four `default` branches of fully decoded `case`
statements, one condition masked by the branch before it, two decrement bits that can never
be set, a register bit driven by a narrower signal, and one functional bin that only illegal
stimulus could reach.

### 7.4 Fault injection

Ten single-line faults were injected, one at a time, into a copy of the RTL. Each one models a
plausible slip: a wrong constant, expression, polarity or decode, or an added or removed
condition. A script checked that each edit landed on its intended line. The unmodified design
passed every test.

| ID | Fault | smoke | directed | random 1 | random 2 | Caught by |
|---|---|---|---|---|---|---|
| M1 | Mode 2 OUT low at count 2 instead of 1 | ✓ | ✓ | ✓ | ✓ | Scoreboard |
| M2 | Mode 3 odd count low half steps by 2, not 3 | ✓ | ✓ | ✓ | ✓ | Scoreboard, `a_m3_duration` |
| M3 | BCD units digit borrows to 8, not 9 | | ✓ | ✓ | ✓ | Scoreboard, `a_m3_duration` |
| M4 | Latch command ignored | ✓ | ✓ | ✓ | ✓ | Scoreboard (reads) |
| M5 | Two-byte read returns MSB first | ✓ | ✓ | ✓ | ✓ | Scoreboard (reads) |
| M6 | Counter 1 writes decoded at address 2 | ✓ | ✓ | ✓ | ✓ | Scoreboard |
| M7 | Count 0 means 0, not 2^16 / 10^4 | | ✓ | | | Scoreboard (read of a BCD count of 0) |
| M8 | Mode 1 cannot retrigger while OUT is low | | ✓ | ✓ | ✓ | Scoreboard |
| M9 | Mode 4 strobe stays low after terminal count | | ✓ | ✓ | ✓ | Scoreboard, `a_m4_strobe_one_clk` |
| M10 | Mode 0 low gate no longer stops counting | | ✓ | ✓ | ✓ | Scoreboard |

*Table: fault detection (`results/eda_bug_injection_2026-11-21.log`). ✓ marks the runs that
caught the fault.*

All ten faults were killed. The directed tests caught all ten, each random seed caught nine,
and the smoke tests caught five. Assertions independently caught three.

---

## 8. Discussion

### 8.1 Coverage and fault injection measure different things

The two metrics found different weaknesses. Coverage triage exposed two testbench errors
(the distribution bug and the coverage-model flaw) that fault injection would not have shown,
since the tests still killed every fault. Fault injection showed something coverage could not:
which test layer actually detects which class of bug. The smoke tests alone miss half the
faults, and one fault (M7, count 0) is caught only by the directed scenarios that load a
count of 0 (first by `t_bcd_borrow`, whose BCD count of 0 should read back as 9998), because
random stimulus never loads a count of 0. Here the two metrics agree: the `zero` bin of
`cp_count_class` is what required those scenarios, and they are what catch the fault. A
coverage bin that only a directed test can reach marks a place where removing that test
would leave a class of bug undetected.

### 8.2 A specification-driven model finds real defects

All five defects came from the model following the datasheet. Two of them (D-004, D-005) show
up only with gate timing the datasheet allows but a quick directed test would rarely produce,
and D-003 depends on the counter clock's level at the moment a write completes. Writing the
model from the RTL would have hidden all five.

### 8.3 Cross-checking on a second simulator

Verilator could not run the class-based testbench, but a small pin-level harness on Verilator
validated the reference model and every assertion before the first VCS run, and the five
defects reproduced identically on both simulators. Two Verilator-only artifacts (clock edges
driven from timed processes and clocking-block outputs) were identified and kept out of the
results.

### 8.4 Limitations

- **Design size.** The DUT is small (810 lines). The methods scale, but run time on EDA
  Playground already limits the fault-injection batches to about four faults per run.
- **Sample of faults.** Ten faults are a sample, not an exhaustive mutation analysis; mode 5 was
  not mutated (its output logic matches mode 4's, which was).
- **Single author.** The model and the tests were written by the same person from the same
  reading of the datasheet, so a misreading could affect both. The cross-check against the
  DUT, the defect control cases and the `+BREAK_MODEL` run reduce, but do not remove, this risk.
- **White-box assertions.** The per-counter assertions read RTL-internal signals, so they depend
  on the RTL's structure.
- **Open ambiguities.** The nine ambiguity decisions are the author's and are listed for review.

---

## 9. Conclusion and Future Work

A hand-built, coverage-driven SystemVerilog environment verified the KF8253 timer against the
Intel 8253 datasheet to 100% functional coverage and near-complete code coverage, with every
remaining hole explained. It found five real RTL defects and detected all ten injected faults.
The project also shows that coverage closure and fault injection are complementary: each
exposed a weakness the other could not.

Future work:

- Report D-001 to D-005 to the KF8253 maintainer with the reproducing tests.
- Port the environment to UVM and compare the code size and run time.
- Run a larger, tool-generated mutation set (for example with Certitude [8]) and relate
  surviving mutants to coverpoints as in [7].
- Add formal property checking for the per-mode assertions.
- Extend the model to the 8254, a superset with a read-back command.

---

## References

[1] Intel Corporation, "8253/8253-5 Programmable Interval Timer," in *Peripheral Design
Handbook*, Santa Clara, CA, USA: Intel, 1981, pp. 1-307 to 1-317.

[2] kitune-san, "KF8253: Intel 8253 compatible programmable interval timer," GitHub
repository, commit 1b4dca3, MIT licence. [Online]. Available:
https://github.com/kitune-san/KF8253 **[confirm URL]**

[3] *IEEE Standard for SystemVerilog: Unified Hardware Design, Specification, and Verification
Language*, IEEE Std 1800-2017, 2018.

[4] J. Bergeron, *Writing Testbenches using SystemVerilog*. New York, NY, USA: Springer, 2006.

[5] C. Spear and G. Tumbush, *SystemVerilog for Verification: A Guide to Learning the Testbench
Language Features*, 3rd ed. New York, NY, USA: Springer, 2012.

[6] H. Foster, "2024 IC/ASIC Functional Verification Trend Report," Siemens EDA and Wilson
Research Group, 2024. [Online]. Available: https://verificationacademy.com

[7] P. Lisherness, N. Lesperance, and K.-T. Cheng, "Mutation analysis with coverage
discounting," in *Proc. Design, Automation and Test in Europe (DATE)*, 2013.

[8] D. Brownell, "Who's watching the watchmen? The time has come to objectively measure the
quality of your verification environment," in *Proc. Design and Verification Conference
(DVCon)*. **[confirm year]**

[9] *IEEE Standard for Universal Verification Methodology Language Reference Manual*, IEEE Std
1800.2-2020, 2020.

[10] University of Oulu, master's thesis on a UVM predictor wrapping a C++ reference model,
2021. [Online]. Available: https://core.ac.uk/download/481610934.pdf **[confirm author and title]**

[11] University of Oulu, master's thesis on automated functional coverage driven verification
with UVM, 2017. [Online]. Available: https://core.ac.uk/download/131447425.pdf **[confirm
author and title]**

[12] Politecnico di Torino, master's thesis on SystemVerilog/UVM verification of an I2S master.
[Online]. Available: https://webthesis.biblio.polito.it/33061/1/tesi.pdf **[confirm author,
title and year]**

[13] R. A. DeMillo, R. J. Lipton, and F. G. Sayward, "Hints on test data selection: Help for the
practicing programmer," *Computer*, vol. 11, no. 4, pp. 34-41, Apr. 1978.

[14] Y. Jia and M. Harman, "An analysis and survey of the development of mutation testing,"
*IEEE Trans. Softw. Eng.*, vol. 37, no. 5, pp. 649-678, Sep./Oct. 2011.

[15] D. Große, H. M. Le, M. Hassan, and R. Drechsler, "Guided lightweight software test
qualification for IP integration using virtual prototypes," in *Proc. IEEE Int. Conf.
Computer Design (ICCD)*, 2016.

---

## Appendix A. Requirements and traceability

The full table of 42 requirements, each with its datasheet source and the assertion, coverage
bin or test that checks it, is in `docs/verification_plan.md`, Section 4. **[to be copied in
for the final version]**

## Appendix B. Coverage waivers

| ID | Item | Why it cannot be covered |
|---|---|---|
| W1 | `KF8253_Counter.sv:156`, `default` of the RL case for `write_count_step` | Runs only when RL is not 00; the other three values have their own arms |
| W2 | `KF8253_Counter.sv:199`, same for `read_count_step` | As W1 |
| W3 | `KF8253_Counter.sv:468`, `default` of the mode `casez` when not counting | `?10` and `?11` with the four explicit codes cover all eight values |
| W4 | `KF8253_Counter.sv:514`, same on a CLK edge | As W3 |
| W5 | `KF8253_Counter.sv:428`, condition with `start_counting = 0` | The branch before it takes every such cycle |
| W6 | `KF8253_Counter.sv:341-342`, toggle of `dec_count[16]`, `dec2_count[16]` | A decrement never produces bit 16 |
| W7 | `KF8253_Control_Logic.sv:38`, toggle of `stable_address[2]` | A 3-bit register driven by a 2-bit address; bit 2 is always 0 |
| W8 | Bin `cp_gate_pulse_width.no_clk_edge` | A pulse with no CLK rise violates tGS/tGH; illegal under C7 |

## Appendix C. Specification ambiguities

| ID | Situation | Datasheet | Decision |
|---|---|---|---|
| A-001 | State after reset | The 8253 has no reset pin; state is undefined before programming | Check the RTL-defined state (R42) and report it as RTL-defined |
| A-002 | Bus value when not reading | The 8253 tri-states the bus; the DUT drives 00 | Treat 00 as the idle value |
| A-003 | Count of 1 in modes 2 and 3 | Not addressed | Excluded from random stimulus |
| A-004 | Non-decimal digits in BCD mode | Undefined | Random stimulus uses digits 0 to 9 only |
| A-005 | Reload between the two bytes of a two-byte write | Not covered | Writes complete with CLK stopped |
| A-006 | Latch without a read, or a second latch before the read | Not specified | Every latch is followed by its full read (C4) |
| A-007 | Count and OUT after "first byte stops counting" | Not specified | No reads or clocks between the two bytes |
| A-008 | RD and WR low together | Absent from the truth table | Forbidden (C3) |
| A-009 | The DUT's extra system clock | Not in the datasheet | Limits set by C1, C2 and C6 |

**[confirm: whether to add a directed test that records the RTL's behaviour for each, as
discussed with the advisor]**

## Appendix D. Reproducing the results

1. Open the saved playground, or rebuild it with `python tools/make_eda_bundle.py`, which writes
   every file EDA Playground needs, named as the tabs expect.
2. Select Synopsys VCS, tick "Use run.bash", and run: the log ends with the regression table
   and the merged coverage.
3. For the fault-injection study, paste `run_mutants.bash` into the run.bash box and run it in
   batches of about four faults.
