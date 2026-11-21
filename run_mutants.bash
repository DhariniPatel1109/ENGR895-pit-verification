#!/bin/bash
#
# Bug-injection study for EDA Playground. Paste into the run.bash box (with "Use run.bash"
# ticked) in place of run.bash. For each mutant it copies design.sv, changes exactly one
# RTL line, compiles, runs the detection set, and prints whether the testbench caught it
# and which check fired first. dut/ and design.sv are never changed.
#
# MUTANTS picks which ones run; 0 is the unmutated design and must survive every test.
# Run them in a few batches if EDA Playground's time limit cuts a run short.
#
# Line numbers are design.sv lines (KF8253_Counter.sv line N = design.sv line N + 116).
# Each edit checks that the original text is on that line, so a stale line number is
# reported instead of silently testing nothing.
#

MUTANTS="0 1 2 3 4 5 6 7 8 9 10"

# Detection set: the directed tests and two random seeds.
DETECT="t_smoke:+TEST=t_smoke t_directed:+TEST=t_directed r1:+TEST=t_random,+SEED=1 r2:+TEST=t_random,+SEED=2"

# id ~ design.sv line ~ original text ~ mutated text ~ description
MUTATION_TABLE=$(cat <<'EOF'
1~604~17'b0_0000_0000_0000_0001)~17'b0_0000_0000_0000_0010)~Mode 2: OUT goes low at count 2 instead of 1
2~494~count_next = {dec2_count[16:1], 1'b0};~count_next = dec2_count;~Mode 3: odd N low half steps by 2, not 3
3~447~decrement[3:0]  = 4'd9;~decrement[3:0]  = 4'd8;~BCD: units digit borrows to 8, not 9
4~217~count_latched_flag <= 1'b1;~count_latched_flag <= 1'b0;~Latch command ignored
5~314~read_count_step <= 1'b1;~read_count_step <= 1'b0;~RL=11 reads MSB first
6~99~`ADDRESS_COUNTER_1)~`ADDRESS_COUNTER_2)~Bus decode: counter 1 writes land on address 2
7~284~? 1'b1 : 1'b0;~? 1'b0 : 1'b0;~Count 0 is 0, not 2^16 / 10^4
8~476~if (gate_edge)~if (gate_edge && counter_out)~Mode 1: no retrigger while OUT is low
9~618~if ((count_period) && (prev_count_period == 1'b0))~if (count_period)~Mode 4: strobe stays low after terminal count
10~468~if (counter_gate == 1'b0)~if (1'b0)~Mode 0: gate low no longer stops counting
EOF
)

mutate() {
    # $1 line, $2 old, $3 new; writes mut.sv. Fails unless the original text is on that line
    # and the mutated text is on it afterwards. (No cmp or diff on the EDA runner.)
    sed -n "${1}p" design.sv | grep -qF -- "$2" || return 1
    LN="$1" OLD="$2" NEW="$3" perl -pe 'if ($. == $ENV{LN}) { s/\Q$ENV{OLD}\E/$ENV{NEW}/ }' design.sv > mut.sv
    sed -n "${1}p" mut.sv | grep -qF -- "$3" || return 1
    [ "$(wc -l < mut.sv)" = "$(wc -l < design.sv)" ] || return 1
    return 0
}

run_set() {
    # $1 mutant id; prints one line per detection test and returns 0 if any test caught it
    local id=$1 caught=1 name args log result sva svas first
    for d in $DETECT; do
        name=${d%%:*}
        args=$(echo "${d#*:}" | tr ',' ' ')
        log="m${id}_${name}.log"
        ./simv_m"$id" -licqueue +vcs+lic+wait $args > "$log" 2>&1
        result=$(grep -E '^\[TEST\] (PASS|FAIL)' "$log" | tail -1)
        sva=$(grep -c '\[SVA\]' "$log")
        svas=$(grep -o '\[SVA\] a_[a-z0-9_]*' "$log" | sort -u | sed 's/\[SVA\] //' | tr '\n' ' ')
        first=$(grep -m1 -E 'MISMATCH|\[SVA\]|\[TEST\] ERROR|Fatal|timeout' "$log" | cut -c1-110)
        if [ "$result" != "[TEST] PASS" ] || [ "$sva" != "0" ]; then
            caught=0
            printf "    %-10s CAUGHT  %s sva=%s %s| %s\n" "$name" "${result:-NO RESULT}" "$sva" "$svas" "$first"
        else
            printf "    %-10s passed\n" "$name"
        fi
    done
    return $caught
}

echo "==================== bug injection"
for id in $MUTANTS; do
    if [ "$id" = "0" ]; then
        cp design.sv mut.sv
        desc="unmutated design (must survive every test)"
    else
        line=$(echo "$MUTATION_TABLE" | awk -F'~' -v i="$id" '$1 == i')
        IFS='~' read -r _ ln old new desc <<< "$line"
        if ! mutate "$ln" "$old" "$new"; then
            echo "M$id: ORIGINAL TEXT NOT FOUND ON LINE $ln, not run"
            continue
        fi
    fi
    echo "M$id: $desc"
    [ "$id" != "0" ] && echo "    line $ln now:$(sed -n "${ln}p" mut.sv)"
    vcs -full64 -licqueue -sverilog -timescale=1ns/1ps -o simv_m"$id" mut.sv testbench.sv \
        > "m${id}_compile.log" 2>&1
    if [ ! -x ./simv_m"$id" ]; then
        echo "    COMPILE FAILED"
        grep -m5 -E 'Error' "m${id}_compile.log"
        continue
    fi
    if run_set "$id"; then
        if [ "$id" = "0" ]; then echo "  => BASELINE BROKEN"; else echo "  => KILLED"; fi
    else
        if [ "$id" = "0" ]; then echo "  => baseline clean"; else echo "  => SURVIVED"; fi
    fi
done
