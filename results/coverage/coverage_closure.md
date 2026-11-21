# Coverage closure: triage and waivers

Nov 20 milestone. Simulator: Synopsys VCS X-2025.06-SP1 on EDA Playground, 14-run regression
from `run.bash` merged with `urg`.

Logs: before `results/eda_regression_2026-11-21.log`, after
`results/eda_regression_2026-11-21_closure.log`.

## Result

| Metric | Before | After |
|---|---|---|
| Functional coverage (12 covergroups, merged) | 95.91% | **100.00%** |
| Assertion coverage | 100.00% | 100.00% |
| `KF8253` line / toggle / branch | 100 / 100 / 100 | 100 / 100 / 100 |
| `KF8253_Control_Logic` line / cond / toggle / branch | 100 / 96.61 / 97.44 / 100 | 100 / **100** / 97.44 / 100 |
| `KF8253_Counter` line / cond / toggle / branch | 97.84 / 98.79 / 96.32 / 96.62 | **98.28 / 99.39 / 98.77 / 97.30** |
| Regression | 14/14 as expected | 14/14 as expected |

Every DUT code-coverage item still uncovered is listed under Waivers and is unreachable by
construction. No functional bin is waived except one excluded as illegal stimulus (W8).

## Holes closed

| Hole | Root cause | Action |
|---|---|---|
| `cp_count_class` one, max | Stimulus bug: `dist` used `:=`, which weights every value alone, so the 1,700 values in 301–2000 buried N=1 and N=2 | `count_stim` uses `:/` (weight per range). `t_count_extremes` loads FFFF and BCD 9999 |
| `cp_load_timing` at_tc | Coverage-model flaw: an LSB-only load was always classed as "partial", so it could never count as at_tc | Partial reload split into its own coverpoint `cp_load_partial`; `t_load_at_tc` writes a count exactly at terminal count |
| 10 BCD cells of `cx_mode_bcd_rl` | BCD in only 25% of random programs | BCD 50%, 800 steps per seed, and `t_cfg_sweep` programs all 108 counter × mode × BCD × RL combinations so the cross closes without depending on seeds |
| `cx_mode_gate` mode 4 × rise_at_tc | Gate never re-raised after terminal count in mode 4 | `t_load_at_tc`, second half |
| `KF8253_Counter` toggle `count_preset[15:13]`, `count_preset_load[15:13]` | No count ≥ E000 was loaded and then replaced | `t_count_extremes`: FFFF then 0001 on all three counters |
| `KF8253_Counter.sv:426` (latched count held while not counting) and its condition | No latch command before a count was loaded | `t_latch_before_load` (that read is not compared: undefined before loading, p. 1-310) |
| `KF8253_Control_Logic.sv` conditions `~WR & ~CS` and `~RD & ~CS` with CS high | Driver always lowers CS with a strobe | `t_cs_blocks` (R4): WR and RD strobes with CS high must change nothing |

## Waivers

Line numbers are in the vendored RTL under `dut/` (urg reports them in the concatenated
`design.sv`, 116 lines later).

| ID | Item | Why it cannot be covered |
|---|---|---|
| W1 | `KF8253_Counter.sv:156` line and branch: `default` of the RL case for `write_count_step` | The case runs only under `update_counter_config`, which requires RL ≠ 00, and the other three RL values have their own arms |
| W2 | `KF8253_Counter.sv:199` line and branch: same `default` for `read_count_step` | Same reason as W1 |
| W3 | `KF8253_Counter.sv:468` line and branch: `default` of the mode `casez` when not counting | `3'b?10` and `3'b?11` with the four explicit codes cover all eight mode values |
| W4 | `KF8253_Counter.sv:514` line and branch: `default` of the mode `casez` on a CLK edge | Same reason as W3 |
| W5 | `KF8253_Counter.sv:428` condition `start_counting & count_edge` with `start_counting = 0` | The branch before it (`start_counting == 1'b0`) already takes every cycle where `start_counting` is 0 |
| W6 | `KF8253_Counter.sv:341-342` toggle of `dec_count[16]`, `dec2_count[16]` | A decrement never produces bit 16: binary 10000h becomes FFFFh, BCD 10000 becomes 09999h, 0 stays 0 |
| W7 | `KF8253_Control_Logic.sv:38` toggle of `stable_address[2]` | Declared 3 bits wide but assigned from the 2-bit address (line 68), so bit 2 is always 0. A width mismatch in the RTL with no functional effect; not a datasheet deviation |
| W8 | Functional bin `cp_gate_pulse_width.no_clk_edge` (now `ignore_bins`) | A gate pulse with no CLK rise inside it violates tGS/tGH (p. 1-316), so it is illegal stimulus under constraint C7, not a coverage goal |

## Not counted

`tb_top`-level line, condition and branch figures include the testbench and assertion modules.
Closure is judged on the DUT modules and the covergroups above.
