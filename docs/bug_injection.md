# Bug-injection study

Dec 4 milestone. The question: if the RTL had a bug, would this testbench notice? Ten
single-line mutations were injected into a copy of the RTL, one at a time, and the regression
was run against each.

- Script: `run_mutants.bash` (pasted into EDA Playground's run.bash box). It copies
  `design.sv`, changes exactly one line, compiles with VCS and runs the detection set. The
  vendored RTL under `dut/` is never changed.
- Each edit checks that the original text is on the expected line and the new text is there
  afterwards, so a stale line number cannot silently test the unmutated design.
- Detection set: `t_smoke`, `t_directed`, `t_random` seed 1 (r1), `t_random` seed 2 (r2).
  A mutant is killed when any run ends in anything but `[TEST] PASS` or fires an assertion.
- Baseline (M0, no mutation) passed all four runs.
- Simulator: Synopsys VCS X-2025.06-SP1. Log: `results/eda_bug_injection_2026-11-21.log`.

## Result: 10 of 10 killed

| ID | RTL line | Mutation | Area | smoke | directed | r1 | r2 | Caught by |
|---|---|---|---|---|---|---|---|---|
| M1 | `KF8253_Counter.sv:488` | Mode 2 OUT low at count 2 instead of 1 | Mode 2 output | ✓ | ✓ | ✓ | ✓ | Scoreboard OUT |
| M2 | `KF8253_Counter.sv:378` | Mode 3 odd N low half steps by 2, not 3 | Mode 3 counting | ✓ | ✓ | ✓ | ✓ | Scoreboard OUT, `a_m3_duration` |
| M3 | `KF8253_Counter.sv:331` | BCD units digit borrows to 8, not 9 | BCD counting | – | ✓ | ✓ | ✓ | Scoreboard read and OUT, `a_m3_duration` |
| M4 | `KF8253_Counter.sv:101` | Latch command ignored | Latch | ✓ | ✓ | ✓ | ✓ | Scoreboard read |
| M5 | `KF8253_Counter.sv:198` | RL=11 reads MSB first | Read path | ✓ | ✓ | ✓ | ✓ | Scoreboard read |
| M6 | `KF8253_Control_Logic.sv:73` | Counter 1 writes decoded at address 2 | Bus decode | ✓ | ✓ | ✓ | ✓ | Scoreboard OUT |
| M7 | `KF8253_Counter.sv:168` | Count 0 means 0, not 2^16 / 10^4 | Count loading | – | ✓ | – | – | Scoreboard read of a BCD count of 0 (`t_bcd_borrow`) |
| M8 | `KF8253_Counter.sv:360` | Mode 1 no retrigger while OUT is low | Mode 1 gate | – | ✓ | ✓ | ✓ | Scoreboard OUT and read |
| M9 | `KF8253_Counter.sv:502` | Mode 4 strobe stays low after terminal count | Mode 4 output | – | ✓ | ✓ | ✓ | Scoreboard OUT, `a_m4_strobe_one_clk` |
| M10 | `KF8253_Counter.sv:352` | Mode 0 gate low no longer stops counting | Mode 0 gate | – | ✓ | ✓ | ✓ | Scoreboard OUT and read |

✓ = that run caught the mutant; – = that run passed.

## What it shows

- **Every mutant was caught by the directed tests.** No mutant needed a particular random
  seed to be found, so the "seeds required" figure for this set is zero; both random seeds
  independently caught 9 of 10.
- **The scoreboard caught all ten.** Assertions independently caught three (M2, M3, M9), on
  the same runs. For those three, a failure does not depend on the reference model being
  right.
- **`t_smoke` alone catches 5 of 10**, which is why the regression does not stop at smoke
  tests: M3 (BCD), M7 (count 0), M8 (mode 1 retrigger), M9 (mode 4 after terminal count) and
  M10 (mode 0 gate) are outside what the smoke tests exercise.
- **M7 is caught only by `t_directed`**: the first mismatch (`read dut=00 model=98`) is
  `t_bcd_borrow` reading back a BCD count of 0 that should have become 9998; `t_count_max`
  loads 0 as well. Random stimulus never loads a count of 0 (a full period takes too long per
  step), so these directed scenarios, required by the `zero` bin of `cp_count_class`, are
  what protect R16.

## Choice of mutations

One mutation per area of the verification plan, each a plausible single-line slip: a wrong
constant (M1, M3, M7), a wrong expression (M2, M9), a wrong polarity (M4, M5), a wrong decode
(M6), an added condition (M8) and a removed condition (M10). They touch the bus decode, the
control and read paths, count loading, BCD arithmetic and the output logic of modes 0, 1, 2,
3 and 4.

## Limits

- Ten mutants is a sample, not an exhaustive mutation analysis. Mode 5 was not mutated; its
  output logic is the same code shape as mode 4 (M9).
- The five known RTL defects (D-001 to D-005) are not mutants: they are real deviations
  already reported by their own directed tests.
