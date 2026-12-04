## Abstract

This project verifies KF8253, an open-source SystemVerilog clone of the Intel 8253
programmable interval timer, against the original Intel datasheet. I built a class-based,
coverage-driven testbench around a reference model written from the datasheet, so that the
expected behaviour never comes from the RTL being tested. The testbench has a scoreboard
that checks every counter output and every read, 16 assertions bound to the RTL, 12
covergroups, and directed and constrained-random tests. A plan of 42 requirements links each
datasheet rule to the check that covers it.

On Synopsys VCS the final 14-run regression gives the expected result in every run, with
about 124,000 scoreboard comparisons. Functional coverage is 100%, and code coverage of the
counter module is 98.3% for lines, 99.4% for conditions, 98.8% for toggles and 97.3% for
branches. Every remaining code coverage hole is unreachable code. The testbench found five
places where the RTL does not follow the datasheet, and each one is reproduced by its own
test on two simulators. To measure the testbench itself, I injected ten single-line faults
into a copy of the RTL, and all ten were detected. Coverage closure and fault injection
turned out to find different weaknesses, which is the main lesson of the project.

[[TOC]]

# 1. Introduction

## 1.1 Motivation

Most of the effort in a chip project goes into verification, and it still often falls
short. The 2024 Wilson Research Group study found that only 14% of IC/ASIC projects worked
on first silicon, the lowest figure in over twenty years of that survey [6]. Most respins
were caused by logic or functional bugs, which is the class of bug simulation is supposed
to catch.

The usual industry approach is coverage-driven verification [4], [5]. Random stimulus is
generated inside constraints, a scoreboard checks the outputs automatically, and
functional coverage shows when enough of the design has been exercised. Coverage has a
known blind spot, though. It records what the stimulus reached, and says nothing about
whether the checker would have noticed a wrong answer there. Mutation analysis, called
functional qualification in hardware, tests the checker directly by putting faults into the
design and confirming that the testbench fails [7], [8].

## 1.2 Problem statement

The device under test (DUT) is KF8253 [2], a synchronous SystemVerilog implementation of the
Intel 8253 [1]. It has three independent 16-bit counters, six counting modes, binary and BCD
counting, a gate input on each counter, and a CPU bus for programming and reading back the
counters. The original repository includes a directed testbench, but it has no self-checking,
so nobody had measured how closely the design follows the datasheet.

I set out to answer three questions:

1. Can a hand-built SystemVerilog testbench reach coverage closure on this design using only a free, browser-based simulator?
2. Does the RTL match the Intel datasheet, and where it does not, can each difference be reproduced and documented?
3. How good is the finished testbench at catching bugs, when measured separately from coverage?

## 1.3 Objectives

- Turn the Intel 8253 datasheet into a list of requirements, and link each one to an assertion, a coverage bin or a test.
- Build a class-based environment with a datasheet reference model, a scoreboard, bound assertions, functional coverage, and directed and random tests.
- Reach functional and code coverage closure, with a written reason for anything left out.
- Log every place the RTL differs from the datasheet, and every place the datasheet is unclear.
- Inject ten faults into the RTL and record which check catches each one.

## 1.4 Contributions

The main result is a verification environment of about 2,860 lines of SystemVerilog for an
810-line design, with a reference model that covers all six modes in binary and BCD. Using
it, I found five RTL defects (D-001 to D-005), each with a small test that reproduces it,
and logged nine places where the datasheet is ambiguous (A-001 to A-009). Functional coverage
reached 100%, and the eight code coverage items left over are each shown to be unreachable.
The fault-injection study detected 10 of 10 faults and also shows which test layer catches
which kind of fault. Every number in this report comes from a script in the project
repository and a saved simulator log.

## 1.5 Scope

The verification covers the bus interface, the control word, count loading, all six modes,
binary and BCD counting, gate behaviour, reading and latching, and counter independence.
Electrical characteristics are out of scope, since an RTL simulation has no pad delays. So
are features the 8253 does not have, such as a prescaler or an interrupt controller
protocol. The mode 0 OUT pin, which the datasheet calls "interrupt on terminal count", is
covered. The project advisor agreed to this scope.

## 1.6 Organization

Section 2 reviews background and related work, and Section 3 describes the DUT. Sections 4
to 6 cover the verification plan, the testbench and the tool flow. Section 7 gives the
results, including waveforms, and Section 8 discusses them and their limits. Section 9 maps
the work to the course rubric, and Section 10 concludes. The appendices hold the full
requirements table, the coverage waivers, the datasheet ambiguities, the steps to reproduce
the results, the source files with key excerpts, and the regression log.

# 2. Background and related work

## 2.1 The Intel 8253 programmable interval timer

The 8253 has three 16-bit down-counters (Figure 1). The CPU sets up a counter by writing a
control word. Its fields select the counter (SC), the read and load format (RL), the mode (M)
and binary or BCD counting [1]. RL can select the least significant byte only, the most
significant byte only, or both. The six modes are interrupt on terminal count (0), a
programmable one-shot (1), a rate generator (2), a square wave generator (3), and software-
and hardware-triggered strobes (4 and 5). Depending on the mode, the gate input either
enables counting or triggers it (datasheet Fig. 6). A count of 0 means the largest count,
2^16 in binary or 10^4 in BCD.

![Figure 1. Intel 8253 block structure, simplified from the datasheet block diagram [1].](img/fig_8253_block.png|3.6)

## 2.2 Coverage-driven verification

Directed tests only check the cases the engineer thought of, and the number needed grows
quickly with the size of the design. Coverage-driven verification replaces most of them with
constrained-random stimulus and tracks progress with covergroups that record which
combinations have actually occurred [4], [5]. A scoreboard compares the DUT with a reference
model, and SystemVerilog assertions check timing rules on every clock [3]. UVM standardizes
the class structure of such a testbench [9]. The same parts (transaction, driver, monitor,
scoreboard, test) can also be written without the UVM library, which is what I did here
(Section 5.8).

Several recent master's theses apply this approach to a single IP block. Heikura wraps a C++
reference model in a UVM predictor [10]. Tiikkainen adds an automated coverage-driven flow to
an existing SystemVerilog testbench [11]. Ferraro builds a UVM environment for an I2S master
with a scoreboard and merged regression coverage [12]. None of them measures how well the
finished testbench detects faults.

## 2.3 Measuring testbench quality with mutation analysis

Coverage depends on how well the tests exercise the design, but it cannot tell whether the
checkers would detect an error [7]. Mutation testing comes from software testing. DeMillo,
Lipton and Sayward introduced it [13], and Jia and Harman survey its development [14]. Small
faults, called mutants, are injected into the code. A mutant the tests detect is "killed",
and one that survives points to a weak check or a missing test. In hardware verification the
same idea is called functional qualification. Brownell describes how Analog Devices used
Synopsys Certitude for verification sign-off [8]. Lisherness, Lesperance and Cheng explain
surviving mutants in terms of functional coverpoints to reduce the analysis effort [7], and
Große et al. use mutation analysis to qualify software tests for IP integration [15].

I used a small, manual version of the method that needs no commercial tool. I chose ten
single-line faults by hand, each in a different part of the design, and a script applies
them one at a time.

## 2.4 Gap addressed

The student projects I found either stop at coverage or rely on a commercial qualification
tool. This project puts a datasheet-derived reference model, coverage closure with
documented waivers, real defects found in the RTL and a fault-injection study together, all
on free tools, and compares what each kind of evidence shows.

# 3. Design under test and specification

## 3.1 KF8253

KF8253 [2] is included in the project repository without changes (MIT licence, upstream
commit 1b4dca3). It has three modules. `KF8253_Control_Logic` decodes the bus and generates
write strobes, `KF8253_Counter` implements one counter and is instantiated three times, and
`KF8253` is the top level. Figure 2 shows the ports and Table 1 lists them.

The real 8253 is asynchronous, but KF8253 is fully synchronous. A system `clock` samples
every input on its falling edge, including the CLK and GATE of each counter. As a result the
design reacts to a counter clock edge one system clock after the edge, and the system clock
has to run well above the counter clocks.

![Figure 2. KF8253 top-level ports (from the KF8253 repository [2]). The system clock and reset are not on the 8253 itself.](img/fig_kf8253_ports.png|3.8)

| Signal | Width | Direction | Meaning |
|---|---|---|---|
| clock | 1 | input | System clock; samples every other input (not on the real 8253) |
| reset | 1 | input | Reset (not on the real 8253) |
| chip_select_n, read_enable_n, write_enable_n | 1 each | input | CPU bus strobes, active low |
| address | 2 | input | A1:A0; selects counter 0, 1, 2 or the control word |
| data_bus_in / data_bus_out | 8 each | input / output | Split CPU data bus |
| counter_n_clock, counter_n_gate | 1 each | input | CLK and GATE of counter n (n = 0, 1, 2) |
| counter_n_out | 1 | output | OUT of counter n |

*Table 1. KF8253 interface signals.*

## 3.2 Why the datasheet is the specification

If the reference model were written by reading the RTL, it would copy the RTL's bugs and the
comparison would always pass. I therefore took every expected value from the Intel datasheet
[1], pages 1-307 to 1-317 of the 1981 Peripheral Design Handbook. I used the RTL only for
things the datasheet cannot provide, such as port names, the sampling edge of the
synchronous design, and internal signal names for binding assertions.

## 3.3 Specification ambiguities

Some situations are not covered by the datasheet at all. In those cases the RTL cannot be
wrong, so I did not count them as defects. I logged nine of them (A-001 to A-009). Examples
are the state after reset (the 8253 has no reset pin), BCD counts with digits above 9, and RD
and WR low at the same time. My advisor asked me to decide how to handle these myself, and
each one has a recorded decision. Either the random stimulus avoids the case, a directed test
records what the RTL does, or the RTL's behaviour is accepted as a design choice. Appendix C
lists all nine.

# 4. Verification plan

## 4.1 Requirements and traceability

I went through the datasheet section by section and wrote 42 requirements, R1 to R42, in
eight groups. R1 to R6 cover the bus interface, R7 to R13 the control word, R14 to R17 count
loading, R18 to R31 the six modes, R32 to R34 the gate, R35 to R39 reading and latching, and
R40 and R41 BCD counting. R42, the state after reset, is the only requirement taken from the
RTL. Each requirement names the assertion, coverage bin or test that checks it, so every
requirement has at least one check (Appendix A).

## 4.2 Environment constraints

Because the RTL is synchronous, the stimulus has to follow some rules the real chip does not
need. Table 2 lists them. Each rule is consistent with the datasheet's own timing, and where
breaking a rule exposes a real defect, that case has a separate directed test.

| ID | Constraint | Reason |
|---|---|---|
| C1 | System clock at least 4x the fastest counter clock | The RTL samples CLK with no synchronizer |
| C2 | RD and WR low for at least 2 system clocks | A shorter pulse is never sampled |
| C3 | RD and WR never low together | Not in the datasheet truth table |
| C4 | Two-byte reads finish before the next count write | Datasheet pp. 1-313, 1-314 |
| C5 | Reset before the first control word | The DUT adds a reset pin |
| C6 | Counter CLK and GATE change on the system-clock rising edge | Half a cycle from the RTL's sampling edge |
| C7 | GATE changes only while CLK is low and each level is held across a CLK rise | The datasheet samples GATE at the CLK rise (tGS, tGH, p. 1-316) |

*Table 2. Environment constraints enforced by the stimulus.*

## 4.3 Coverage model

The coverage plan is implemented as twelve covergroups. The largest, `cg_cfg`, crosses
counter, mode, BCD and RL, which gives 108 cells. `cg_load` covers the class and parity of
the count, when it is loaded, and the CLK phase at the moment of loading. `cg_ctrl` covers
the control word fields, including the illegal select value. The remaining groups cover gate
events in each mode (`cg_gate`), a gate going low inside a mode 3 period (`cg_gate_m3`), gate
pulse width (`cg_pulse`), read kind and timing (`cg_read`), bus address by direction
(`cg_bus`), reprogramming (`cg_rewrite`), programming order (`cg_order`), counters active at
the same time (`cg_active`) and BCD borrows (`cg_bcd`). Line, condition, toggle and branch
coverage are collected on all three RTL modules.

# 5. Testbench architecture

## 5.1 Overview

Figure 3 shows the structure of the testbench. The test produces directed or random work
for two drivers. The bus driver acts as the CPU, and the counter driver generates the three
counter clocks and gates. Both drive the DUT through the interface `pit_if`. Two monitors
look only at the pins and send what they see through mailboxes to the scoreboard. The
scoreboard steps three reference models, one per counter, compares them with the DUT and
samples coverage. Sixteen assertions are bound directly to the RTL.

![Figure 3. Testbench architecture.](img/fig_architecture.png|6.3)

All classes are in one package, `pit_pkg`, and are pulled in with `include because EDA
Playground compiles only two top-level files. The interface drives and samples on the rising
edge of the system clock through clocking blocks. The DUT samples on the falling edge, so
there is half a clock period of margin in each direction and no race between the testbench
and the design. Table 3 lists the components.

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

*Table 3. Testbench components.*

## 5.2 Clock generation and reset

The top module `tb_top` generates a 100 MHz system clock with one `always #5` statement. It
instantiates the interface and the DUT, and reads the test name and seed from the `+TEST`
and `+SEED` plusargs. The counter clocks are generated separately by the counter driver, at
a quarter of the system clock or slower (C1). Reset is a task in the bus driver. It holds
`reset` high for three system clocks with CS, RD and WR inactive, then releases it and waits
three more clocks. Every scenario starts with a reset followed by two counter clocks. This
gives the gate edge detector in the RTL a known starting level.

## 5.3 Stimulus, transactions and constraints

A `bus_txn` object represents one CPU bus access, which can be a control word, a latch
command, a count write or a read. All of its fields are `rand`, and the constraints keep every
access legal. Each constraint cites the datasheet page it comes from. Control words and latch
commands always go to address 3, and count accesses go to the counter's own address (p.
1-308). The data byte of a control word is built from the SC, RL, M and BCD fields, so the
fields and the byte cannot disagree (p. 1-310). A latch command has RL = 00 (p. 1-314), and
strobes last two to four clocks (C2). Directed tests use the same class with
`randomize() with {...}`. Turning off the `c_sel_legal` constraint lets a test reach the
illegal SC = 11 on purpose.

The random test picks each count from a weighted distribution between 1 and 2,000. Small
counts get the most weight because most corner cases are there. The value also has to fit
the RL format, so it is at most 255 (99 in BCD) when only the low byte is written. The
weights use `:/`, which spreads one weight over a whole range. My first version used `:=`,
which gives every value its own weight, and counts of 1 and 2 almost never appeared
(Section 7.4).

## 5.4 Reference model

The reference model predicts what the DUT should do. It is a plain class with one instance
per counter, and the scoreboard steps it on every edge of that counter's clock. Each rule in
the code is commented with its datasheet page.

The model keeps the count as a number from 1 to 65,536 (1 to 10,000 in BCD) and converts it
to register bits only when there is a read. This keeps the BCD arithmetic out of the counting
logic. Table 4 lists the three modelling decisions that affected the results.

| Topic | Datasheet rule | What the model does |
|---|---|---|
| Count loading | A count loads after a CLK rising edge and then a falling edge (p. 1-310) | Loads on that falling edge; in modes 2 and 3 the new count waits for the next period, in modes 1 and 5 for the next gate trigger |
| Gate sampling | Gate setup and hold are timed to the CLK rising edge (tGS, tGH, p. 1-316) | Samples GATE only on CLK rising edges; a high sample after a low one is a gate rising edge |
| Undefined reads | A read before the loading clock edge "may yield invalid data" (p. 1-310) | Marks the read as not checkable instead of guessing a value |

*Table 4. Reference model decisions.*

The gate sampling rule came from a mistake. My first version reacted to any gate edge, and
it reported false mismatches for gate pulses that no CLK edge could see. Since those pulses
are illegal input, the fix was constraint C7 together with the sampling rule above.

## 5.5 Scoreboard

The scoreboard compares the DUT with the model. It runs on the falling edge of the system
clock, after both monitors have sampled, and makes two kinds of check. On every counter clock
falling edge it compares OUT for all three counters. On every read it compares the returned
byte, whenever the datasheet defines its value.

Two features make the results easier to trust. Tests that reproduce a known defect tag their
mismatches with the defect ID, so their log line reads `KNOWN-FAIL D-00x reproduced` instead
of a plain failure. A `+BREAK_MODEL` switch adds one to every count the model loads. That run
has to fail, and it is how I confirmed that the comparison actually fires.

## 5.6 Assertions

The 16 assertions are a second check that does not depend on the model. Five are bound to the
top level and eleven to every counter instance (Table 5). Some of them read RTL-internal
state such as the count and the mode register, because terminal count only exists inside the
RTL. The expected behaviour in each one still comes from the datasheet.

| Assertion | Bound to | Checks | Req. |
|---|---|---|---|
| `a_bus_no_rd_wr_overlap` | top | RD and WR are never low together | C3 |
| `a_bus_ctrl_read_noop` | top | A read at the control address changes nothing | R3 |
| `a_bus_cs_blocks_access` | top | With CS high, no read or write takes effect | R4 |
| `a_bus_idle_noop` | top | An idle bus changes nothing | R6 |
| `a_ctrl_illegal_sc_noeffect` | top | SC = 11 reaches no counter | R8 |
| `a_rst_out_state` | each counter | OUT low and mode 0 after reset | R42 |
| `a_ctrl_own_write_only` | each counter | Control registers change only on the counter's own control word | R7 |
| `a_ctrl_latch_keeps_mode` | each counter | The latch command does not change the mode | R38 |
| `a_m0_out_low_before_tc` | each counter | Mode 0 OUT stays low until terminal count | R18 |
| `a_m1_gate_edge_only` | each counter | Mode 1 starts only on a gate rising edge | R21, R33 |
| `a_m2_low_one_clk` | each counter | Mode 2 OUT is low for exactly one CLK | R23 |
| `a_m2_gate_low_out_high` | each counter | In mode 2, gate low forces OUT high | R25 |
| `a_m3_duration` | each counter | Mode 3 half periods have the datasheet length | R26, R27 |
| `a_m4_strobe_one_clk` | each counter | The mode 4 strobe lasts one CLK | R29 |
| `a_m5_gate_edge_only` | each counter | Mode 5 starts only on a gate rising edge | R31, R33 |
| `a_m5_strobe_one_clk` | each counter | The mode 5 strobe lasts one CLK | R31 |

*Table 5. The 16 assertions.*

## 5.7 Tests and handling of known defects

There are three layers of tests. The smoke test, `t_smoke`, has five short scenarios
covering modes 0, 2 and 3, the three RL formats and the latch command. The directed test,
`t_directed`, has 24 scenarios that should pass. Each targets something random stimulus does
not reach on its own, for example a full 65,536-clock period (`t_count_max`), all 108
configuration cells (`t_cfg_sweep`), or WR and RD strobes with CS high (`t_cs_blocks`).
`t_directed` also holds five scenarios that reproduce the known defects. The random test,
`t_random`, runs 800 steps per seed on all three counters at once. A step can write a control
word, load or reload a count, latch, read, change a gate, or let the clocks run.

After I found the first defect, the random test kept failing on it, which would hide any new
bug behind the old one. The random stimulus now avoids the five defect conditions. It writes
only while CLK is low, which avoids D-003, and it runs the counter clocks after reset, which
avoids D-005. Each defect has its own directed test with KNOWN-FAIL as the expected result.
The defects stay visible in every regression, and any mismatch in random traffic is new. If
the RTL is fixed, the defect test reports NOT-REPRODUCED.

Coverage is sampled by the scoreboard with the model state at each event. A bin therefore
counts only if the event was seen on the pins, whatever the test intended.

## 5.8 Why not the UVM library

The approved proposal called for a hand-built class-based environment. Each class maps
directly to a UVM role (transaction, driver, monitor, scoreboard, environment, test).
Writing them by hand kept the code small enough to read in full, avoided UVM's phasing and
factory for a design with a single agent, and fit within EDA Playground's file limits.
Porting to UVM would mostly mean replacing the mailboxes with TLM ports and the test base
with `uvm_test`.

# 6. Tool flow

| Tool | Use |
|---|---|
| Synopsys VCS X-2025.06-SP1 on EDA Playground | Sign-off simulation, functional and code coverage, `urg` merging, EPWave waveforms |
| Verilator 5.020 (WSL) | Lint of RTL, interface and assertions; type-checking the testbench; a pin-level cross-check of the model against the DUT |
| `run.bash` | Compiles once, runs the 14-run regression, prints one result line per run and the merged coverage, including every uncovered bin, line and toggle |
| `run_mutants.bash` | Fault-injection study (Section 7.5) |
| `run_wave.bash` | One test with `+DUMP`, writing `dump.vcd` for EPWave (Section 7.2) |
| `tools/make_eda_bundle.py` | Rebuilds every EDA Playground file from the repository |

*Table 6. Tools and scripts.*

There is no commercial simulator on my machine, so every VCS run meant copying files into
EDA Playground by hand. To avoid wasting those runs, I first cross-checked the reference
model against the DUT on Verilator with a separate pin-level harness. Over six random seeds
it made about 260,000 OUT comparisons with no unexplained mismatch, and I confirmed that
every assertion fires when its consequent is inverted. This found two errors in my model,
the gate sampling and undefined read problems described in Section 5.4, before the first
VCS run.

# 7. Results

All results in this section come from Synopsys VCS X-2025.06-SP1 on EDA Playground. The
logs are in the `results/` folder of the repository, and Appendix F contains the full
regression log.

## 7.1 Regression and self-checking results

| Run | Result | Scoreboard checks | Assertion failures |
|---|---|---|---|
| `t_smoke` | PASS | 251 | 0 |
| `t_bus_decode` | PASS | own range checks | 0 |
| `t_directed` (24 scenarios) | PASS | 76,604 | 0 |
| `t_random`, seeds 1 to 5 | PASS (all) | 47,385 in total | 0 |
| 5 known-defect tests | KNOWN-FAIL, each defect reproduced | 80 in total | 1 (expected, D-005) |
| `+BREAK_MODEL` | FAIL, 85 mismatches | 251 | 0 |

*Table 7. Final regression (`results/eda_regression_2026-11-21_closure.log`).*

Each of the 14 runs gave its expected result. The passing runs made about 124,000 scoreboard
comparisons without a mismatch, and the only assertion failure was the expected one in the
D-005 test. With `+BREAK_MODEL`, the same smoke test failed with 85 mismatches, which shows
the comparison is active.

## 7.2 Simulation waveforms

I captured waveforms in EPWave using `run_wave.bash`, which runs a single test with the
`+DUMP` plusarg. Figure 4 shows `t_smoke` on counter 0, with time in picoseconds. The pulses
on `write_enable_n` are the CPU writing the control word and then the count, and
`count_preset` and `select_mode` show what was loaded.

In mode 0 with a count of 5 (Figure 4a), OUT goes low when the count is written and goes high
again at terminal count. In mode 2 with counts of 4 and then 3 (Figure 4b), OUT stays high and
drops low for exactly one counter clock in each period. In mode 3 with a count of 6
(Figure 4c), OUT is a square wave, three clocks high and three clocks low. The scoreboard
checked every OUT edge in this run, 251 checks with no mismatch.

![Figure 4a. t_smoke, counter 0, mode 0 with a count of 5.](img/wave_mode0.png|5.0)

![Figure 4b. t_smoke, counter 0, mode 2 with counts of 4 and then 3.](img/wave_mode2.png|6.3)

![Figure 4c. t_smoke, counter 0, mode 3 with a count of 6 (square wave).](img/wave_mode3.png|6.0)

Figure 5 shows defect D-001. The test loads a count of 3 in mode 0. The count goes 3, 2, 1, 0
and OUT goes high at terminal count, which is correct (Figure 5a). After that the count stays
at 0 while the counter clock keeps running (Figure 5b). According to the datasheet the
counter continues to decrement after terminal count (p. 1-310). It should wrap to 65,535,
then 65,534, and a read after twelve clocks should return FFF8. The RTL returns 0000, the
scoreboard flags the read, and the test reports `KNOWN-FAIL D-001 reproduced`.

![Figure 5a. t_mode0_after_tc: the control word and a count of 3 are written, and the count goes 3, 2, 1, 0.](img/wave_d001_a.png|6.3)

![Figure 5b. After terminal count the counter clock keeps running but the count stays at 0 (defect D-001). The datasheet expects 65,535, 65,534 and so on.](img/wave_d001_b.png|6.3)

## 7.3 RTL defects found

| ID | Datasheet rule | Observed in the RTL | RTL location |
|---|---|---|---|
| D-001 | Mode 0: "the counter continues to decrement after terminal count" (p. 1-310) | The count stops at 0; a read returns 0000 instead of FFF8 | `KF8253_Counter.sv:302-303` |
| D-002 | Mode 3: a gate rising edge starts a full count (Fig. 6) | Gate low at count 2 and then high makes OUT go low at once, skipping the high half | `KF8253_Counter.sv:386-389, 496-497` |
| D-003 | A count loads after a CLK rising and then falling edge (p. 1-310) | A write that ends with CLK high loads on the next falling edge alone, one clock early | `KF8253_Counter.sv:240-243, 355-356` |
| D-004 | A gate pulse meeting tGW, tGS and tGH is recognised (p. 1-316) | A 160 ns mode 1 trigger pulse around the CLK rise, gone before the fall, is missed | `KF8253_Counter.sv:222-234` |
| D-005 | Modes 1 and 5 react to a gate rising edge only (pp. 1-310, 1-311) | With the gate high since reset and no CLK before the load, mode 1 fires with no edge | `KF8253_Counter.sv:224, 234` |

*Table 8. RTL defects against the Intel 8253 datasheet (`docs/defect_log.md`).*

Each defect was first found on Verilator and confirmed with a small probe
(`results/defect_probe_2026-11-01.log`). Each one now has its own directed test on VCS. Every defect test also contains a
control case that passes, for example the same mode 3 gate sequence at count 4 instead of
count 2 for D-002. The control case shows that the failure depends on exactly the stated
condition. D-005 is also caught by the assertion `a_m1_gate_edge_only`.

## 7.4 Coverage closure

| Metric | First full regression | After closure |
|---|---|---|
| Functional coverage (12 covergroups) | 95.91% | 100.00% |
| Assertion coverage | 100.00% | 100.00% |
| `KF8253` line / toggle / branch | 100 / 100 / 100 | 100 / 100 / 100 |
| `KF8253_Control_Logic` condition | 96.61% | 100.00% |
| `KF8253_Counter` line / condition / toggle / branch | 97.84 / 98.79 / 96.32 / 96.62 | 98.28 / 99.39 / 98.77 / 97.30 |

*Table 9. Coverage before and after closure (merged over the 14 runs, `urg`).*

![Figure 6. Coverage before and after closure. The axis starts at 90%.](img/fig_coverage.png|5.6)

The first full regression reached 95.91% functional coverage. When I went through the
holes, two of them turned out to be bugs in my own testbench, and adding tests would not have
fixed them.

The first was in the random stimulus. The count distribution used `:=`, which gives each
value its own weight. The 1,700 values from 301 to 2,000 together outweighed N = 1 and N = 2,
so those counts almost never occurred. Changing to `:/`, which weights each range as a whole,
fixed it, and it also doubled the number of scoreboard checks per random run.

The second was in the coverage model. A load of only the low byte was always classified as a
partial reload, so it could never be counted as a load at terminal count. I made partial
reload a separate coverpoint.

Five new directed scenarios closed the remaining holes. Eight items are still uncovered and
are waived as unreachable (Appendix B). Four are `default` branches of `case` statements
that already list every value. One is a condition masked by the branch before it, two are
decrement result bits that can never be set, and one is a register bit driven by a narrower
signal. The last is a functional bin that only illegal stimulus could reach. Functional
coverage of 100% means every bin in the plan was hit. It does not mean the design is free of
bugs, which is why Section 7.5 measures the testbench in a second way.

## 7.5 Fault injection

I injected ten single-line faults into a copy of the RTL, one at a time. Each fault imitates a
plausible mistake, such as a wrong constant, expression, polarity or decode, or a condition
added or removed. The script checks that each edit lands on the intended line, so a stale
line number cannot silently test the original design. The unmodified design passed every
test in the detection set.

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

*Table 10. Fault detection (`results/eda_bug_injection_2026-11-21.log`). ✓ marks the runs that caught the fault.*

All ten faults were detected. The directed test caught all ten, each random seed caught
nine, and the smoke test caught five. Assertions caught three of them (M2, M3 and M9)
independently of the scoreboard.

# 8. Discussion

## 8.1 Coverage and fault injection measure different things

The two measurements found different problems. Coverage triage found two bugs in the
testbench that fault injection would have missed, because the tests killed every fault even
with those bugs present. Fault injection showed which test layer catches which kind of bug,
and coverage cannot show that. The smoke test missed half of the faults. M7, which makes a
count of 0 mean 0, was caught only by directed scenarios that load a count of 0. The first of
them is `t_bcd_borrow`, where a BCD count of 0 should read back as 9998. Random stimulus never
loads 0, because a full period would take too long per step. The two measurements agree here,
since the `zero` bin of `cp_count_class` is the reason those directed scenarios were written.
In general, a coverage bin that only a directed test can reach shows where deleting that
test would let a whole class of bug through.

## 8.2 A specification-driven model finds real defects

All five defects were found because the model follows the datasheet. D-004 and D-005 only
appear with gate timing that the datasheet allows but that a quick directed test would rarely
produce. D-003 depends on the level of the counter clock at the moment a write finishes. A
model written from the RTL would have reproduced all five and reported none.

## 8.3 What was tricky

The hardest part was deciding which input timing is legal for a synchronous copy of an
asynchronous chip. The datasheet's gate setup and hold times settled it. A gate change that
no CLK rising edge can see is illegal, which became rule C7 and also fixed the gate sampling
in my model.

Undefined reads were the second difficulty. Some reads have no defined value in the
datasheet, and marking them as not checkable kept the scoreboard strict without false
failures.

Known defects were a problem for the random regression until the KNOWN-FAIL tests and the
steering described in Section 5.7 were in place. Before that, every random run failed on an
old defect.

The `:=` versus `:/` mistake is worth recording because it was a single character. It quietly
removed the most important corner cases, and nothing failed. Only the coverage report showed
it.

## 8.4 Cross-checking on a second simulator

Verilator cannot run the class-based testbench, but the pin-level harness on Verilator
checked the reference model and every assertion before the first VCS run. The five defects
reproduce the same way on both simulators. I also found two differences that only appear on
Verilator, caused by clock edges driven from timed processes and by clocking-block outputs,
and kept them out of the results.

## 8.5 Limitations

The design is small, about 810 lines. The method should scale, but EDA Playground's run time
limit already restricts fault injection to about four faults per run. Ten faults are a
sample, not a full mutation analysis. Mode 5 was not mutated, because its output logic has
the same structure as mode 4, which was.

The biggest risk is that I wrote both the model and the tests from my own reading of the
datasheet, so one misreading could affect both in the same way. The cross-check against the
DUT, the control cases in the defect tests and the `+BREAK_MODEL` run reduce this risk, but
they do not remove it. The per-counter assertions also read RTL-internal signals, so they
depend on the structure of the RTL.

# 9. Course rubric compliance

Table 11 maps each item of the course verification rubric to the section where it is
addressed.

| Rubric item | How it is satisfied | Section |
|---|---|---|
| Clock generation | 100 MHz system clock in `tb_top`; three counter clocks from `cnt_driver` at 1/4 or slower (C1) | 5.2 |
| Reset application | Reset task before every scenario, then two primed counter clocks | 5.2 |
| Random input generation | `bus_txn` with `rand` fields; random test of 800 steps over all modes, RL formats and BCD, 5 seeds | 5.3, 5.7 |
| Constraints on random inputs | Datasheet constraints with page numbers; environment rules C1 to C7; per-range weighted counts | 4.2, 5.3 |
| Application of inputs to the DUT | `bus_driver` and `cnt_driver` through the `pit_if` clocking blocks | 5.1 |
| Self-check of DUT outputs | Scoreboard against a datasheet reference model on every OUT edge and read; 16 assertions; `+BREAK_MODEL` check | 5.4 to 5.6, 7.1 |
| Functional coverage definition | 12 covergroups including the 108-cell configuration cross | 4.3 |
| Coverage collected, at least 90% | 100% functional, 100% assertion, code coverage above 97% with waivers | 7.4 |
| Simulation waveform | EPWave captures of modes 0, 2 and 3 and of defect D-001 | 7.2 |

*Table 11. Rubric compliance.*

# 10. Conclusion and future work

The testbench verified KF8253 against the Intel 8253 datasheet to 100% functional coverage,
with every remaining code coverage hole explained. This answers the first question from
Section 1.2, since a hand-built testbench on free tools did reach coverage closure. The
answer to the second is no. The RTL does not fully match the datasheet, and I found five
defects, each reproduced by its own test. For the third, the testbench detected all ten
injected faults. What I did not expect at the start is how little
the two measures overlap. Coverage closure exposed two bugs in my own testbench, and fault
injection showed that the smoke tests alone would have missed half of the injected faults.

Future work:

- Report D-001 to D-005 to the KF8253 maintainer, with the reproducing tests.
- Port the environment to UVM and compare code size and run time.
- Run a larger, tool-generated mutation set, for example with Certitude [8], and relate the surviving mutants to coverpoints as in [7].
- Add formal property checking for the per-mode assertions.
- Extend the model to the 8254, which adds a read-back command.

# References

[1] Intel Corporation, "8253/8253-5 Programmable Interval Timer," in *Peripheral Design Handbook*, Santa Clara, CA, USA: Intel, 1981, pp. 1-307 to 1-317.

[2] kitune-san, "KF8253: Intel 8253 compatible programmable interval timer," GitHub repository, commit 1b4dca3, MIT licence. [Online]. Available: https://github.com/kitune-san/KF8253

[3] *IEEE Standard for SystemVerilog: Unified Hardware Design, Specification, and Verification Language*, IEEE Std 1800-2017, 2018.

[4] J. Bergeron, *Writing Testbenches using SystemVerilog*. New York, NY, USA: Springer, 2006.

[5] C. Spear and G. Tumbush, *SystemVerilog for Verification: A Guide to Learning the Testbench Language Features*, 3rd ed. New York, NY, USA: Springer, 2012.

[6] H. Foster, "2024 IC/ASIC Functional Verification Trend Report," Siemens EDA and Wilson Research Group, 2024. [Online]. Available: https://verificationacademy.com

[7] P. Lisherness, N. Lesperance, and K.-T. Cheng, "Mutation analysis with coverage discounting," in *Proc. Design, Automation and Test in Europe (DATE)*, 2013.

[8] D. Brownell, "Who's watching the watchmen? The time has come to objectively measure the quality of your verification environment," in *Proc. Design and Verification Conference (DVCon)*, 2013. [Online]. Available: https://dvcon-proceedings.org/wp-content/uploads/whos-watching-the-watchmen-the-time-has-come-to-objectively-measure-the-quality-of-your-verification-environment.pdf

[9] *IEEE Standard for Universal Verification Methodology Language Reference Manual*, IEEE Std 1800.2-2020, 2020.

[10] J. Heikura, "High-level verification methodology for UVMF-based C++ reference model testbench implementation," M.S. thesis, University of Oulu, Oulu, Finland, 2021. [Online]. Available: https://core.ac.uk/download/481610934.pdf

[11] M. Tiikkainen, "Automated functional coverage driven verification with Universal Verification Methodology," M.S. thesis, University of Oulu, Oulu, Finland, 2017. [Online]. Available: https://core.ac.uk/download/131447425.pdf

[12] D. Ferraro, "UVM testbench development for I2S protocol verification," M.S. thesis, Politecnico di Torino, Turin, Italy, 2024. [Online]. Available: https://webthesis.biblio.polito.it/33061/1/tesi.pdf

[13] R. A. DeMillo, R. J. Lipton, and F. G. Sayward, "Hints on test data selection: Help for the practicing programmer," *Computer*, vol. 11, no. 4, pp. 34-41, Apr. 1978.

[14] Y. Jia and M. Harman, "An analysis and survey of the development of mutation testing," *IEEE Trans. Softw. Eng.*, vol. 37, no. 5, pp. 649-678, Sep./Oct. 2011.

[15] D. Große, H. M. Le, M. Hassan, and R. Drechsler, "Guided lightweight software test qualification for IP integration using virtual prototypes," in *Proc. IEEE Int. Conf. Computer Design (ICCD)*, 2016.

# Appendix A. Requirements and traceability

For each requirement, the table gives its datasheet source and the assertion, coverage bin
or test that checks it. Defect IDs in the requirement text mark requirements the RTL does
not meet.

[[REQUIREMENTS]]

# Appendix B. Coverage waivers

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

*Table B1. Coverage waivers (`results/coverage/coverage_closure.md`).*

# Appendix C. Specification ambiguities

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

*Table C1. Specification ambiguities and decisions (`docs/defect_log.md`).*

# Appendix D. Reproducing the results

1. Run `python tools/make_eda_bundle.py`. It writes every file EDA Playground needs, named the way the tabs expect, and `files.txt` gives the compile order.
2. In EDA Playground, select Synopsys VCS, tick "Use run.bash", paste `run.bash` into the run.bash box and run. The log ends with the regression table and the merged coverage.
3. For waveforms, paste `run_wave.bash` instead, tick "Open EPWave after run", and set `TEST` to the scenario, for example `t_smoke` or `t_mode0_after_tc`.
4. For the fault-injection study, paste `run_mutants.bash` and run it in batches of about four faults.

# Appendix E. Source files and key excerpts

The complete design and testbench files are submitted with this report and are also in the
project repository, https://github.com/DhariniPatel1109/ENGR895-pit-verification. Table E1
lists every file in compile order, and the excerpts below show the parts discussed most in
the report. The design files under `dut/` are the unmodified KF8253 sources [2].

[[SOURCES]]

# Appendix F. Regression log

This is the final regression log from Synopsys VCS X-2025.06-SP1 on EDA Playground
(`results/eda_regression_2026-11-21_closure.log`).

[[REGRESSION_LOG]]
