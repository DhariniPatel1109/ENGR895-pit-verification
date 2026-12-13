# KF8253 verification: a coverage-driven SystemVerilog testbench for an Intel 8253 clone

A class-based, coverage-driven SystemVerilog testbench that checks
[KF8253](https://github.com/kitune-san/KF8253), an open-source clone of the Intel 8253
programmable interval timer, against the original 1981 Intel datasheet.

The expected behaviour comes from a reference model written from the datasheet, never from the
RTL under test. That is how the testbench found five places where the clone does not behave
like the real 8253.

This is my ENGR 895 Applied Research project (MS ECE, San Francisco State University,
Fall 2026), advised by Prof. Hamid Mahmoodi and Prof. Hao Jiang.

## Results at a glance

| | |
|---|---|
| Simulator | Synopsys VCS X-2025.06-SP1 on EDA Playground (Verilator 5.020 for lint and a model cross-check) |
| Regression | 14 runs, every one gives its expected result |
| Scoreboard comparisons | about 124,000 in the passing runs, 0 mismatches |
| Functional coverage | **100%** (12 covergroups, including a 108-cell configuration cross) |
| Assertion coverage | 100% (16 assertions bound to the RTL) |
| Code coverage, `KF8253_Counter` | 98.3% line, 99.4% condition, 98.8% toggle, 97.3% branch. Every hole left is unreachable code, waived with a reason |
| Requirements | 42, each traced to the assertion, coverage bin or test that checks it |
| RTL defects found | 5 (D-001 to D-005), each reproduced by its own test |
| Fault injection | 10 of 10 injected faults detected |

## What's in this repository

```
dut/            KF8253 RTL, vendored unmodified from kitune-san/KF8253 @ 1b4dca3 (MIT)
tb/             the testbench
  pit_if.sv       bus and counter interface with clocking blocks
  pit_pkg.sv      package that includes every class below
  bus_txn.svh     randomized bus transaction with datasheet constraints
  bus_driver.svh, bus_monitor.svh, cnt_driver.svh, out_monitor.svh
  model/          cycle-accurate reference model of one 8253 counter (used x3)
  scoreboard.svh  compares DUT and model on every OUT edge and every read
  pit_cov.svh     12 covergroups
  pit_env.svh     builds and connects the environment
  sva/            16 assertions, attached to the RTL with bind
  tests/          t_bus_decode, t_smoke, t_directed (24 scenarios), t_random
  tb_top.sv       top module, clocks, reset, test selection
docs/
  verification_plan.md   42 requirements with traceability
  defect_log.md          RTL defects (D-xxx) and datasheet ambiguities (A-xxx)
  bug_injection.md       fault-injection study
  intel_8253_datasheet.pdf, datasheet_SOURCE.txt
  report/                final report (PDF, Word, Markdown source, figures)
  presentation/          defense slides and speaker script
  qa/                    questions and answers about the project
results/        VCS and Verilator logs, coverage closure notes
eda/design.sv   the four DUT files joined, ready to paste into EDA Playground
run.bash        regression script (compile once, 14 runs, merged coverage)
run_mutants.bash  fault-injection script
run_wave.bash   waveform dump for EPWave
files.txt       exact compile order and EDA Playground layout
tools/          scripts that build the EDA bundle, report, slides, script and Q&A
PLAN.md         the original project plan and milestones
```

## The design under test

The Intel 8253 has three independent 16-bit down counters. Each one can run in six modes
(interrupt on terminal count, one-shot, rate generator, square wave, software strobe and
hardware strobe), count in binary or BCD, and be loaded and read as one or two bytes.

KF8253 is a SystemVerilog clone written by kitune-san for retro PC projects. I took it
unchanged from a fixed commit and never edited it. Every check attaches from outside, through
the interfaces or with `bind`. See `dut/VENDOR.txt` for the source and commit.

The specification is the Intel 8253 datasheet (1981 Intel Peripheral Design Handbook),
not the clone's own documentation. A clone's README describes what its author meant to build.
The datasheet describes the chip it is supposed to copy.

## Testbench architecture

![Testbench architecture](docs/report/img/fig_architecture.png)

- **Stimulus.** `bus_txn` is a randomized transaction whose constraints come from the
  datasheet, each with its page number. Seven environment rules (C1 to C7) keep the stimulus
  inside legal timing, for example no gate pulse so short that no counter clock edge can see it.
- **Drivers.** `bus_driver` runs the CPU bus (CS, RD, WR, A1:A0, data) and `cnt_driver` runs the
  three counter clocks and gates, both through clocking blocks.
- **Monitors.** `bus_monitor` and `out_monitor` turn pin activity back into transactions for the
  scoreboard and coverage.
- **Reference model.** One SystemVerilog class per counter, cycle-accurate at the counter clock,
  commented against datasheet sections. Behaviour the datasheet leaves undefined, such as some
  reads before a count is loaded, is marked "not checkable" instead of guessed.
- **Scoreboard.** Checks every OUT transition and every read value against the model.
  `+BREAK_MODEL` deliberately corrupts the model to prove the comparison is live (85 mismatches).
- **Assertions.** 16 SVA properties named `a_<area>_<check>`, each citing a requirement ID.
- **Coverage.** Modes, read/load formats, BCD, count classes, load timing, gate behaviour, latch
  and read sequences, and a counter x mode x BCD x RL cross.

The environment is hand-written classes rather than the UVM library. It's small enough to read
in one sitting, and it compiles on EDA Playground's file limits.

## Running it

Everything runs on [EDA Playground](https://www.edaplayground.com) with Synopsys VCS. There's no
commercial simulator needed locally.

The fastest route is the saved public playground: <https://www.edaplayground.com/x/KiRT>. Open it
and press Run. The log ends with the regression table and merged coverage.

To set it up from this repository:

1. Run `python tools/make_eda_bundle.py`. It writes every file into `eda_bundle/`, named the way
   EDA Playground's tabs expect. `files.txt` lists the same files in compile order.
2. In EDA Playground, choose **SystemVerilog/Verilog**, simulator **Synopsys VCS**, and paste
   `eda/design.sv` into `design.sv` and `tb/tb_top.sv` into `testbench.sv`. Add one tab per
   remaining file.
3. Tick **Use run.bash**, paste `run.bash` into it, and run.

Other scripts go in the same run.bash box:

- `run_wave.bash`: dumps a waveform for EPWave. Tick "Open EPWave after run" and set `TEST`
  to a scenario such as `t_smoke` or `t_mode0_after_tc`.
- `run_mutants.bash`: the fault-injection study. Run it in batches of about four faults,
  because of EDA Playground's time limit.

The RTL, the interface and the assertions are also linted with `verilator --lint-only -Wall`.
Verilator can't compile the class-based testbench, so the classes are checked on VCS only.

## RTL defects found

| ID | Datasheet rule | What KF8253 does instead |
|---|---|---|
| D-001 | Mode 0: the counter keeps decrementing after terminal count (p. 1-310) | The count stops at 0. A read returns 0000 instead of FFF8 |
| D-002 | Mode 3: a gate rising edge starts a full count (Fig. 6) | With the gate low at count 2 and then high, OUT goes low at once and skips the high half |
| D-003 | A count loads after a CLK rising edge and then a falling edge (p. 1-310) | A write that ends with CLK high loads one clock early |
| D-004 | A gate pulse meeting tGW, tGS and tGH is recognised (p. 1-316) | A legal 160 ns mode 1 trigger pulse around the CLK rise is missed |
| D-005 | Modes 1 and 5 react only to a gate rising edge (pp. 1-310, 1-311) | With the gate high since reset, mode 1 fires with no edge |

These are differences between the clone and the datasheet. They say nothing about Intel's
silicon, which was never tested. Full details, RTL line numbers and the test for each defect
are in [`docs/defect_log.md`](docs/defect_log.md).

The datasheet is also silent or ambiguous in nine places (A-001 to A-009), for example what
happens with RD and WR low together, or with non-decimal digits in BCD mode. Each one has a
written decision in the same file.

## Testing the testbench: fault injection

Reaching 100% coverage shows that the stimulus visited every case. It doesn't show that the
checks would notice a bug. So I injected ten single-line faults into a copy of the RTL, one at a
time: wrong constants, wrong expressions, flipped polarity, a wrong address decode, and added or
removed conditions.

All ten were caught. The directed test caught all ten, each random seed caught nine, and the
smoke test caught only five. Assertions caught three on their own, without the scoreboard. The
most useful finding was that coverage closure and fault injection expose different weaknesses,
so a testbench needs both. Details are in [`docs/bug_injection.md`](docs/bug_injection.md).

## Scope

This is functional verification in zero-delay RTL simulation. Out of scope: timing (STA),
clock-domain crossing and metastability, gate-level simulation, and anything about the real
Intel part. The 8253 has no prescaler or interrupt controller, so neither is covered.

## Documents

- Final report: [`docs/report/KF8253_Final_Report.pdf`](docs/report/KF8253_Final_Report.pdf)
- Verification plan: [`docs/verification_plan.md`](docs/verification_plan.md)
- Coverage closure and waivers: [`results/coverage/coverage_closure.md`](results/coverage/coverage_closure.md)
- Defense slides: [`docs/presentation/KF8253_defense.pptx`](docs/presentation/KF8253_defense.pptx)

## Credits and license

The design under test is [KF8253](https://github.com/kitune-san/KF8253) by kitune-san, released
under the MIT License. A copy of that license is in `dut/LICENSE`. The Intel 8253 datasheet is
from the 1981 Intel Peripheral Design Handbook, retrieved from bitsavers.org
(see `docs/datasheet_SOURCE.txt`).

Testbench, reference model, documentation and results by Dharini Patel.
