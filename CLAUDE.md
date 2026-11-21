# Project context for Claude Code

Read `PLAN.md` first. It holds the goal, DUT, architecture, coverage plan, assertion list,
milestones and repo layout. This file holds only the rules of engagement.

## What this is

SFSU ENGR 895 culminating-experience project: a class-based, coverage-driven SystemVerilog
testbench for the KF8253 (Intel 8253 clone) under `dut/`. Simulation runs on EDA Playground
with VCS; there is no commercial simulator on this machine.

## Current milestone

See the milestone table in `PLAN.md`. Update the line below whenever a milestone is done.

- NOW: Dec 11 — final report and Report of Completion, written together with the user.
  Dec 4 milestone done: bug injection 10/10 killed (`docs/bug_injection.md`). Nov 20 done:
  100% functional coverage, waivers in `results/coverage/coverage_closure.md`.

## Hard rules

- Never edit anything under `dut/`. Checks attach via `bind` in `tb/sva/`.
- Everything must compile on VCS via EDA Playground (IEEE 1800-2017). No vendor-only
  extensions, no UVM library (hand-rolled class-based environment per the approved
  proposal), no `$system` calls, no file I/O beyond `$display`/`$fdisplay`.
- Classes live in `tb/pit_pkg.sv` via `` `include ``; EDA Playground has a small file
  limit, so do not scatter one class per compiled file.
- Keep `files.txt` as the exact compile order for EDA Playground and update it whenever a
  file is added or renamed.
- Lint with Verilator (`verilator --lint-only -Wall`) on `dut/`, `tb/pit_if.sv` and
  `tb/sva/*.sv` after every change to those. Verilator cannot compile the class-based
  testbench; do not try to make it.
- Every requirement added to `docs/verification_plan.md` names the assertion, coverage bin
  or test that checks it. No orphan requirements.
- When you notice the RTL disagreeing with the Intel 8253 datasheet, or the datasheet being
  ambiguous, add an entry to `docs/defect_log.md` immediately with: ID, date, datasheet
  section, RTL file:line, observed vs expected, status.
- All work happens on feature branches. Never commit directly to `main` and never push
  to `main`; `main` only changes through a merge the user does themselves.
- Prefer small, reviewable commits with messages that name the milestone component
  (e.g. `tb: add bus_monitor; files.txt updated`).

## How the user runs things

The user copies files into EDA Playground by hand, runs under VCS, and pastes compile
errors or logs back here. Assume every run costs a manual round trip; batch changes and
make each compile attempt count. When asking the user to run something, say exactly which
files changed and what to look for in the log.

## Style

- Reference model is a plain SV class, cycle-accurate at the counter-clock level, one
  instance per counter. Comment it against datasheet section numbers.
- Transactions and sequences use `rand` with constraints; directed tests are thin wrappers
  that fix the constraints.
- Assertions are named `a_<area>_<check>` and carry a one-line comment citing the
  requirement ID they cover.
- Keep `$display` output grep-able: prefix lines with `[DRV]`, `[MON]`, `[SB]`, `[COV]`.
