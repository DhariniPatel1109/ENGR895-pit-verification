"""Rebuild the EDA Playground file set from the repo.

    python tools/make_eda_bundle.py [out_dir]          (default: eda_bundle/)

Writes, flat in out_dir, every file EDA Playground needs:
  design.sv     KF8253_Definitions.svh + Control_Logic + Counter + KF8253, with the
                `include "KF8253_Definitions.svh" lines removed (EDA compiles only design.sv
                and testbench.sv, so the RTL has to be one self-contained file). The dut/
                files themselves are never changed. Line numbers in design.sv are the ones
                urg reports and run_mutants.bash relies on: KF8253_Counter.sv line N is
                design.sv line N + 116.
  testbench.sv  tb/tb_top.sv
  <one file per testbench tab>, named by base name, as listed in files.txt
  run.bash, run_mutants.bash, run_wave.bash  with Unix line endings

Also writes eda/design.sv in the repo, so the design file can be copied straight from
GitHub if this script is not at hand.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TABS = [
    "tb/pit_if.sv", "tb/pit_pkg.sv", "tb/bus_txn.svh", "tb/bus_driver.svh",
    "tb/bus_monitor.svh", "tb/cnt_driver.svh", "tb/out_monitor.svh",
    "tb/model/pit_counter_model.svh", "tb/pit_cov.svh", "tb/scoreboard.svh",
    "tb/pit_env.svh", "tb/tests/t_bus_decode.svh", "tb/tests/t_smoke.svh",
    "tb/tests/t_directed.svh", "tb/tests/t_random.svh", "tb/sva/pit_assertions.sv",
]
SCRIPTS = ["run.bash", "run_mutants.bash", "run_wave.bash"]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def design_sv():
    defs = read("dut/KF8253_Definitions.svh")
    body = "\n".join(read(f) for f in
                     ["dut/KF8253_Control_Logic.sv", "dut/KF8253_Counter.sv", "dut/KF8253.sv"])
    body = re.sub(r'(?m)^`include "KF8253_Definitions\.svh"\n', "", body)
    return defs + "\n" + body


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "eda_bundle")
    design = design_sv()
    write(os.path.join(out, "design.sv"), design)
    write(os.path.join(ROOT, "eda", "design.sv"), design)
    write(os.path.join(out, "testbench.sv"), read("tb/tb_top.sv"))
    for rel in TABS + SCRIPTS:
        write(os.path.join(out, os.path.basename(rel)), read(rel))
    print(f"{2 + len(TABS) + len(SCRIPTS)} files in {out}; design.sv {design.count(chr(10))} lines")


if __name__ == "__main__":
    main()
