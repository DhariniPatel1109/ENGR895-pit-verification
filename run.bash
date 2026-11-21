#!/bin/bash
#
# EDA Playground regression script. In EDA Playground tick "Use run.bash" and paste this
# file into the run.bash box. It compiles once with code coverage, runs every test, prints
# one result line per run, then prints the merged code and functional coverage.
#
# Expected result lines:
#   t_smoke, t_bus_decode, t_directed, t_random_s*   [TEST] PASS
#   the five defect tests                            [TEST] KNOWN-FAIL D-00x reproduced
#   break_model                                      [TEST] FAIL (proves the scoreboard fires)
#
# If the run hits the EDA Playground time limit, shorten SEEDS or drop t_directed from
# TESTS and run it on its own with +TEST=t_directed.
#

SEEDS="1 2 3 4 5"
TESTS="t_smoke t_bus_decode t_directed"
DEFECTS="t_mode0_after_tc t_mode3_gate t_load_clk_phase t_gate_min_pulse t_gate_high_at_start"
CM="line+cond+tgl+branch"

vcs -full64 -licqueue -sverilog -timescale=1ns/1ps +vcs+flush+all -cm $CM design.sv testbench.sv \
    > compile.log 2>&1
if [ ! -x ./simv ]; then
    cat compile.log
    exit 1
fi

run() {
    name=$1
    shift
    ./simv -licqueue +vcs+lic+wait -cm $CM -cm_name "$name" "$@" > "$name.log" 2>&1
    result=$(grep -E '^\[TEST\] (PASS|FAIL|KNOWN-FAIL|NOT-REPRODUCED)' "$name.log" | tail -1)
    sva=$(grep -c '\[SVA\]' "$name.log")
    checks=$(grep -E '^\[SB\] checks=' "$name.log" | tail -1)
    printf "%-22s %-55s %s sva_errors=%s\n" "$name" "${result:-NO RESULT, see below}" "$checks" "$sva"
    case "$result" in
        *PASS*|*KNOWN-FAIL*) ;;
        *)
            if [ "$name" != "break_model" ]; then
                grep -m 20 -E 'MISMATCH|ERROR|Error|SVA|FAIL|Fatal' "$name.log"
            fi
            ;;
    esac
}

echo "==================== regression"
for t in $TESTS; do
    run "$t" +TEST="$t"
done
for s in $SEEDS; do
    run "t_random_s$s" +TEST=t_random +SEED="$s"
done
for t in $DEFECTS; do
    run "$t" +TEST="$t"
done
run break_model +TEST=t_smoke +BREAK_MODEL
grep -m 3 'MISMATCH' break_model.log

echo "==================== functional coverage (last t_random run)"
grep -E '^\[COV\]' "t_random_s${SEEDS##* }.log"

echo "==================== merged coverage (urg)"
urg -full64 -dir simv.vdb -format text -report urgReport > urg.log 2>&1
if [ -f urgReport/dashboard.txt ]; then
    cat urgReport/dashboard.txt
    echo "---- groups"
    grep -E '^[[:space:]]*[0-9.]+[[:space:]]' urgReport/groups.txt | head -40
    echo "---- DUT code coverage (score line cond toggle branch)"
    for m in KF8253 KF8253_Control_Logic KF8253_Counter; do
        awk -v m="$m" '$0 ~ "^Module : "m"$" {f=1; next} /^Module : / {f=0} f' \
            urgReport/modinfo.txt > "cov_$m.txt"
        printf "%-22s %s\n" "$m" "$(grep -m1 -A1 '^SCORE' "cov_$m.txt" | tail -1)"
    done
    echo "---- uncovered functional bins"
    grep -A8 '^Uncovered bins' urgReport/grpinfo.txt | grep -vE '^(Uncovered bins|NAME|--)?$' | head -40
    echo "---- uncovered DUT lines (==>)"
    grep -h '[0-9]/[0-9] *==>' cov_KF8253*.txt | head -20
    echo "---- uncovered DUT toggles"
    for m in KF8253_Control_Logic KF8253_Counter; do
        awk '/^Toggle Coverage for Module/{f=1} /^Branch Coverage for Module/{f=0} f' "cov_$m.txt" \
            | grep -E '[[:space:]]No[[:space:]]' | sed "s/^/$m: /" | head -20
    done
else
    tail -20 urg.log
fi
