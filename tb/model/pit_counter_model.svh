//
// pit_counter_model
// Behavioral model of one 8253 counter, written from the Intel datasheet and stepped once
// per counter CLK edge. One instance per counter. Page numbers refer to the datasheet.
//
// The gate is seen the way the datasheet times it: its level is sampled on the CLK rising
// edge (tGS, tGH, p. 1-316), and a high sample after a low one is the rising edge that
// Fig. 6 (p. 1-311) acts on. The count is kept as its value (1 to 65536, or 1 to 10000 in
// BCD) and turned into register bits only when read.
//
class pit_counter_model;
    bit             configured;
    bit             loaded;         // counting has started since the control word
    bit     [1:0]   rl;
    int             mode;           // 0-5, with the M2 don't-care already resolved
    bit             bcd;

    int             count;
    int             preset;
    bit             have_preset;
    bit     [7:0]   lsb_hold;
    bit             wr_msb_next;
    bit             rd_msb_next;

    bit             running;
    bit             load_pending;   // count written, waiting for CLK rise then fall
    bit             load_armed;     // CLK rise seen since the write

    bit             gate = 1'b1;    // level at the last CLK rise
    bit             trig_pending;   // gate rising edge seen at the last CLK rise
    bit             tc_reached;     // terminal count passed since the last load or trigger
    bit             wrapped;        // count went through 0 and wrapped (D-001 territory)
    bit             strobe_done;    // modes 4 and 5 strobe once per load or trigger

    bit     [15:0]  latched;
    bit             latched_valid;
    bit             latched_ok;         // the latched value is one the datasheet defines
    bit             latched_wrapped;

    bit             out;
    int             last_borrow;    // BCD digit position the last decrement borrowed into
    int             break_offset;   // +BREAK_MODEL adds this to every load, to prove the
                                    // scoreboard fires. Always 0 in a real run.

    function void reset();
        configured   = 1'b0;
        loaded       = 1'b0;
        running      = 1'b0;
        load_pending = 1'b0;
        load_armed   = 1'b0;
        trig_pending = 1'b0;
        gate         = 1'b1;
    endfunction

    function bit supported();
        return configured;
    endfunction

    // Reads are checked only where the datasheet defines the value:
    //   - not before the first load, and not between a count write and the CLK edge that
    //     loads it ("any read ... prior to that falling clock edge may yield invalid data",
    //     p. 1-310 Counter Loading), which also covers a half-written two-byte count
    //   - not after a wrap, where the RTL holds 0 (D-001); the D-001 test asks for those
    function bit read_reliable();
        if (!configured || !loaded)
            return 1'b0;
        return latched_valid ? latched_ok : (count_defined() && !wrapped);
    endfunction

    function bit count_defined();
        return !load_pending && !wr_msb_next;
    endfunction

    function bit read_after_wrap();
        return latched_valid ? latched_wrapped : wrapped;
    endfunction

    function int modulus();
        return bcd ? 10000 : 65536;
    endfunction

    // p. 1-313: a count of 0 is the largest count, 2^16 binary or 10^4 BCD.
    function int to_value(bit [15:0] r);
        int v;
        if (bcd)
            v = r[15:12] * 1000 + r[11:8] * 100 + r[7:4] * 10 + r[3:0];
        else
            v = r;
        return (v == 0) ? modulus() : v;
    endfunction

    function bit [15:0] to_reg(int v);
        int     w = v % modulus();
        if (!bcd)
            return w[15:0];
        return {4'(w / 1000), 4'((w / 100) % 10), 4'((w / 10) % 10), 4'(w % 10)};
    endfunction

    // p. 1-310 control word; M2 is a don't-care for modes 2 and 3.
    function void control_word(bit [1:0] rl_in, bit [2:0] m, bit bcd_in);
        configured    = 1'b1;
        loaded        = 1'b0;
        rl            = rl_in;
        bcd           = bcd_in;
        mode          = (m[1:0] == 2'b10) ? 2 : (m[1:0] == 2'b11) ? 3 : int'(m);
        count         = 0;
        have_preset   = 1'b0;
        wr_msb_next   = 1'b0;
        rd_msb_next   = 1'b0;
        running       = 1'b0;
        load_pending  = 1'b0;
        load_armed    = 1'b0;
        trig_pending  = 1'b0;
        tc_reached    = 1'b0;
        wrapped       = 1'b0;
        strobe_done   = 1'b0;
        latched_valid = 1'b0;
        // p. 1-310 mode 0 starts low; p. 1-310, 1-311 every other mode starts high.
        out           = (mode != 0);
    endfunction

    // p. 1-313: bytes arrive exactly as RL programmed. Returns 1 when a full count is in.
    function bit write_count(bit [7:0] value);
        case (rl)
            2'b01: commit({8'h00, value});
            2'b10: commit({value, 8'h00});
            default: begin
                if (!wr_msb_next) begin
                    lsb_hold    = value;
                    wr_msb_next = 1'b1;
                    // p. 1-310 mode 0: "Write 1st byte stops the current counting."
                    if (mode == 0) begin
                        running      = 1'b0;
                        load_pending = 1'b0;
                        load_armed   = 1'b0;
                    end
                    return 1'b0;
                end
                wr_msb_next = 1'b0;
                commit({value, lsb_hold});
            end
        endcase
        return 1'b1;
    endfunction

    function void commit(bit [15:0] value);
        preset      = to_value(value);
        have_preset = 1'b1;
        case (mode)
            // p. 1-310 mode 0, p. 1-311 mode 4: a new count restarts counting.
            0, 4: begin
                load_pending = 1'b1;
                load_armed   = 1'b0;
            end
            // p. 1-311: a reload waits for the next period.
            2, 3: begin
                if (!running) begin
                    load_pending = 1'b1;
                    load_armed   = 1'b0;
                end
            end
            // p. 1-310 mode 1, p. 1-311 mode 5: the count is used at the next trigger.
            default: ;
        endcase
    endfunction

    // p. 1-314 latch command. A second latch before the read is ignored (A-006).
    function void latch();
        if (!latched_valid) begin
            latched         = to_reg(count);
            latched_valid   = 1'b1;
            latched_ok      = loaded && count_defined() && !wrapped;
            latched_wrapped = wrapped;
        end
    endfunction

    // p. 1-314: LSB first, then MSB. A latch holds until the programmed read completes.
    function bit [7:0] read();
        bit [15:0]  source = latched_valid ? latched : to_reg(count);

        case (rl)
            2'b01: begin
                latched_valid = 1'b0;
                return source[7:0];
            end
            2'b10: begin
                latched_valid = 1'b0;
                return source[15:8];
            end
            default: begin
                if (!rd_msb_next) begin
                    rd_msb_next = 1'b1;
                    return source[7:0];
                end
                rd_msb_next   = 1'b0;
                latched_valid = 1'b0;
                return source[15:8];
            end
        endcase
    endfunction

    // p. 1-310 Counter Loading: the count loads on a rising then a falling edge after the
    // write. p. 1-316 tGS/tGH: the gate is sampled at the CLK rise, so a rising edge is a
    // high sample after a low one. A gate held high since reset is not an edge.
    function void clk_rise(bit gate_level);
        if (load_pending)
            load_armed = 1'b1;
        if (gate_level && !gate)
            trig_pending = 1'b1;
        gate = gate_level;
    endfunction

    function void clk_fall();
        bit trig = trig_pending;

        trig_pending = 1'b0;
        last_borrow  = 0;

        case (mode)
            0, 4: begin
                if (load_armed)
                    start_count();
                else if (running) begin
                    if (mode == 4)
                        out = 1'b1;         // the strobe lasts one CLK
                    if (gate)               // Fig. 6: gate low disables counting
                        step_down();
                end
            end
            1, 5: begin
                // Fig. 6: the rising edge initiates counting; the level does nothing.
                if (trig && have_preset)
                    start_count();
                else if (running) begin
                    if (mode == 5)
                        out = 1'b1;
                    step_down();
                end
            end
            default: begin
                if (load_armed)
                    start_count();
                else if (running) begin
                    if (trig) begin
                        // Fig. 6 modes 2, 3: the rising edge reloads and initiates counting.
                        count = preset + break_offset;
                        out   = 1'b1;
                    end
                    else if (!gate)
                        out = 1'b1;         // Fig. 6: disables counting, output high
                    else if (mode == 2)
                        step_mode2();
                    else
                        step_mode3();
                end
            end
        endcase
    endfunction

    function void start_count();
        count        = preset + break_offset;
        running      = 1'b1;
        loaded       = 1'b1;
        load_pending = 1'b0;
        load_armed   = 1'b0;
        tc_reached   = 1'b0;
        wrapped      = 1'b0;
        strobe_done  = 1'b0;
        case (mode)
            0:       out = 1'b0;    // p. 1-310: low until terminal count, also after a reload
            1:       out = 1'b0;    // p. 1-310: low on the count after the trigger
            default: out = 1'b1;
        endcase
    endfunction

    // One decrement with the wrap the datasheet describes for modes 0, 1, 4 and 5
    // ("the counter continues to decrement after terminal count", p. 1-310).
    function void step_down();
        if (count == 0) begin
            count   = modulus() - 1;
            wrapped = 1'b1;
        end
        else
            count = dec(count);

        if (count == 0 && !tc_reached) begin
            tc_reached = 1'b1;
            case (mode)
                0, 1: out = 1'b1;           // p. 1-310: high at terminal count
                default: begin              // p. 1-311: low for one CLK at terminal count
                    if (!strobe_done) begin
                        out         = 1'b0;
                        strobe_done = 1'b1;
                    end
                end
            endcase
        end
    endfunction

    // Decrement by one, noting which BCD digit borrowed (for coverage).
    function int dec(int v);
        if (bcd) begin
            if (v == 10000)      last_borrow = 4;
            else if (v % 1000 == 0) last_borrow = 3;
            else if (v % 100 == 0)  last_borrow = 2;
            else if (v % 10 == 0)   last_borrow = 1;
        end
        return v - 1;
    endfunction

    // p. 1-311: low for one CLK; period equals N.
    function void step_mode2();
        if (count == 1) begin
            count = preset + break_offset;
            out   = 1'b1;
        end
        else begin
            count = dec(count);
            if (count == 1)
                out = 1'b0;
        end
    endfunction

    // p. 1-311: even N counts by 2. Odd N takes 1 at the start of the high half and 3 at the
    // start of the low half, which gives (N+1)/2 high and (N-1)/2 low.
    function void step_mode3();
        int step_size = 2;

        if (count % 2 == 1)
            step_size = out ? 1 : 3;

        if (count <= step_size) begin
            out   = ~out;
            count = preset + break_offset;
        end
        else begin
            repeat (step_size)
                count = dec(count);
        end
    endfunction
endclass
