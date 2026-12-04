#!/bin/bash
#
# Waveform run for EPWave. In EDA Playground: tick "Use run.bash", tick "Open EPWave after
# run", and paste this file into the run.bash box in place of run.bash. Change TEST to pick
# the scenario: t_smoke (modes 0, 2, 3, RL formats, latch), t_mode3 (square wave only), or a
# defect test such as t_mode0_after_tc (D-001).
#

TEST=t_smoke

vcs -full64 -licqueue -sverilog -timescale=1ns/1ps design.sv testbench.sv > compile.log 2>&1
if [ ! -x ./simv ]; then
    cat compile.log
    exit 1
fi
./simv -licqueue +vcs+lic+wait +TEST=$TEST +DUMP > sim.log 2>&1
grep -E '^\[TEST\]|^\[SB\] checks=' sim.log
ls -l dump.vcd
