# ENGR 895 — Coverage-Driven SystemVerilog Verification of an Open-Source Programmable Interval Timer

Student: Dharini Patel, MS ECE, San Francisco State University, Fall 2026
Course: ENGR 895 (Field Study or Applied Research), Report of Completion required

## Goal

Build a reusable, coverage-driven, class-based SystemVerilog verification environment for an
open-source 8253-style programmable interval timer, run it to functional and code coverage
closure, document every RTL defect and specification ambiguity found, and evaluate the
testbench's effectiveness with a bug-injection study.

## DUT

- `kitune-san/KF8253` — synchronous SystemVerilog implementation of the Intel 8253 PIT.
  Three 16-bit counters, modes 0–5, binary and BCD, per-counter clock/gate/out.
  Vendored under `dut/` (MIT license, unmodified). Original author's directed testbench kept
  under `dut/original_tb/` for reference only.
- Specification: Intel 8253/8254 datasheet (`docs/intel_8253_datasheet.pdf`). The repo's
  `DOCUMENT.md` is a Japanese translation and is not used as the spec.

## Simulation

- EDA Playground with Synopsys VCS (or Siemens Questa). ~60 s runtime cap per run, small
  file-count limit, so classes are grouped into `pit_pkg.sv` via `include`.
- `files.txt` lists the exact compile order for EDA Playground.
- Verilator is used only for linting the DUT, interface and assertion module; it cannot
  run the class-based testbench.

## Deliverables (what the final submission contains)

1. `docs/verification_plan.md` — requirements table R1…Rn extracted from the datasheet,
   each mapped to the assertion / coverage bin / test that checks it (traceability).
2. `tb/` — testbench source.
3. `tb/model/` — cycle-accurate behavioral model of one 8253 counter, instantiated ×3.
4. `results/coverage/` — functional + code coverage at closure, with uncovered-bin triage log.
5. `docs/defect_log.md` — every RTL deviation from the datasheet and every spec ambiguity.
6. `docs/bug_injection.md` — 10 RTL mutations, which check caught each, seeds required.
7. `docs/report/` — final written report.

## Testbench architecture

| Component | File | Role |
|---|---|---|
| Interface | `tb/pit_if.sv` | CPU bus (cs_n, rd_n, wr_n, addr[1:0], data in/out) + 3× counter clock/gate/out, with clocking blocks |
| Bus transaction | `tb/pit_pkg.sv` → `bus_txn` | read/write, addr, data, `kind` enum {CTRL_WORD, LOAD_LSB, LOAD_MSB, LATCH, READ}; randomizable |
| Counter stimulus | `cnt_stim` | per-counter gate pattern and counter-clock ratio |
| Sequences | `tb/seq/` | directed (program mode M, load N) and constrained-random |
| Driver | `bus_driver`, `cnt_driver` | bus_txn → pins; gate/clock patterns → pins |
| Monitors | `bus_monitor`, `out_monitor` | reconstruct bus transactions; sample each OUT every counter clock and emit edge events |
| Reference model | `tb/model/pit_counter_model.svh` | predicts OUT waveform and readback per datasheet |
| Scoreboard | `scoreboard` | OUT events vs model; read data vs model |
| Coverage | `tb/cov/pit_cov.sv` | covergroups below |
| Assertions | `tb/sva/pit_assertions.sv` | SVA module `bind`-ed to KF8253; RTL untouched |
| Tests | `tb/tests/` | one test per plusarg; seed from plusarg |

## Specification areas to extract (→ R1…Rn)

Control word fields (SC, RW, M, BCD); illegal combinations; RW=00 latch; LSB-only, MSB-only,
LSB-then-MSB loading and partial loads mid-count; mode 0; mode 1 (gate edge trigger /
retrigger); mode 2 (periodic, gate-low behaviour); mode 3 (square wave, odd/even rule);
mode 4; mode 5; count 0 = 65536 (10000 BCD); BCD counting and invalid digits; read with /
without latch; read while counting; counter clock asynchronous to system clock and
KF8253's synchronisation; reset state of all outputs.

## Coverage model

- Per counter: mode × BCD × RW access mode (cross).
- Count classes: 0, 1, 2, small, mid, max, odd/even.
- Gate per mode: held high, pulsed low, rising edge mid-count, edge at terminal count.
- Load timing: before / at / after terminal count; partial LSB-only reload.
- Read: latched vs unlatched, mid-count, right after terminal count.
- Bus: back-to-back writes, write counter N while M counts, control-word rewrite mid-count.
- Code coverage (line/branch/toggle) on `KF8253_Counter.sv`.

## Assertions (initial set)

Bus: never rd_n and wr_n low together; data_bus_out stable during read; cs_n high ⇒ no
counter state change from bus. Mode 0: OUT never high before terminal count. Mode 2: OUT low
exactly one counter clock. Mode 3: high/low durations per datasheet formula. Modes 1/5:
gate level ignored, edge only. Reset: all OUTs in documented reset state. Illegal control
word: no effect.

## Milestones (biweekly review with advisor)

| Date | Deliverable | Demo |
|---|---|---|
| Oct 9 | Verification plan (R-table), DUT compiling on EDA Playground, `pit_if`, `bus_txn`, driver, bus_monitor, one directed test | Log of monitored transactions; R-table |
| Oct 23 | Reference model + scoreboard for modes 0, 2, 3 (binary, gate high); out_monitor; 5 directed smoke tests; first bus assertions | Scoreboard pass; then break the model to show a mismatch fires |
| Nov 6 | Modes 1, 4, 5; gate behaviour; LSB/MSB/latch; BCD; constrained-random across 3 counters; full assertion set; first covergroups; first regression (10–20 seeds) | Regression table, coverage %, first defect-log entries |
| Nov 20 | Coverage triage, directed tests for uncovered bins, exclusions with justification, code coverage, defect log final | Before/after coverage, triage table |
| Dec 4 | Bug-injection study (10 mutations); draft report | Mutation detection table |
| Dec 11 | Final report, Report of Completion | — |

## Repo layout

```
dut/                 KF8253 HDL (vendored, unmodified) + original_tb/
tb/                  pit_if.sv, pit_pkg.sv, model/, seq/, cov/, sva/, tests/
docs/                verification_plan.md, defect_log.md, bug_injection.md, datasheet, report/
results/             regression logs, coverage reports
files.txt            EDA Playground compile order
PLAN.md              this file
```

## Working rules for Claude Code sessions

- Never modify files under `dut/`; all checks go through `bind` and the testbench.
- Keep the testbench compilable on VCS via EDA Playground; verify Verilator lint passes on
  `dut/`, `tb/pit_if.sv`, `tb/sva/`.
- Update `files.txt` whenever a file is added.
- Every requirement added to `verification_plan.md` must name the check that covers it.
- Log every datasheet/RTL discrepancy in `docs/defect_log.md` the moment it is found.
