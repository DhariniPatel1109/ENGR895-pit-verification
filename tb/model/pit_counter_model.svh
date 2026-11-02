//
// pit_counter_model
// Behavioral model of one 8253 counter, written from the Intel datasheet and stepped once
// per counter CLK edge. One instance per counter. Page numbers refer to the datasheet.
//
// Oct 23 scope: modes 0, 2 and 3, binary, gate held high. supported() is false otherwise
// and the scoreboard skips that counter.
//
class pit_counter_model;
    bit             configured;
    bit             loaded;         // a count has reached the counter since the control word
    bit     [1:0]   rl;
    int             mode;           // 0-5, with the M2 don't-care already resolved
    bit             bcd;

    int             count;          // 17 bits' worth: a load of 0 is 65536 (p. 1-313)
    int             preset;
    bit     [7:0]   lsb_hold;
    bit             wr_msb_next;
    bit             rd_msb_next;

    bit             running;
    bit             load_pending;   // count written, waiting for CLK rise then fall
    bit             load_armed;     // CLK rise seen since the write

    bit     [15:0]  latched;
    bit             latched_valid;

    bit             out;
    int             break_offset;   // +BREAK_MODEL adds this to every load, to prove the
                                    // scoreboard fires. Always 0 in a real run.

    function void reset();
        configured = 1'b0;
        loaded     = 1'b0;
    endfunction

    function bit supported();
        return configured && !bcd && (mode == 0 || mode == 2 || mode == 3);
    endfunction

    // p. 1-310 control word; M2 is a don't-care for modes 2 and 3.
    function void control_word(bit [1:0] rl_in, bit [2:0] m, bit bcd_in);
        configured    = 1'b1;
        loaded        = 1'b0;
        rl            = rl_in;
        bcd           = bcd_in;
        mode          = (m[1:0] == 2'b10) ? 2 : (m[1:0] == 2'b11) ? 3 : int'(m);
        wr_msb_next   = 1'b0;
        rd_msb_next   = 1'b0;
        running       = 1'b0;
        load_pending  = 1'b0;
        load_armed    = 1'b0;
        latched_valid = 1'b0;
        // p. 1-310 mode 0 starts low; p. 1-311 modes 2 and 3 stay high until loaded.
        out           = (mode != 0);
    endfunction

    // p. 1-313: bytes arrive exactly as RL programmed.
    function void write_count(bit [7:0] value);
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
                end
                else begin
                    wr_msb_next = 1'b0;
                    commit({value, lsb_hold});
                end
            end
        endcase
    endfunction

    function void commit(bit [15:0] value);
        preset = (value == 16'h0000) ? 65536 : int'(value);     // p. 1-313
        // p. 1-311: in modes 2 and 3 a reload waits for the next period.
        if (mode == 0 || !running) begin
            load_pending = 1'b1;
            load_armed   = 1'b0;
        end
    endfunction

    // p. 1-314 latch command. A second latch before the read is ignored (A-006).
    function void latch();
        if (!latched_valid) begin
            latched       = count[15:0];
            latched_valid = 1'b1;
        end
    endfunction

    // p. 1-314: LSB first, then MSB. A latch holds until the programmed read completes.
    function bit [7:0] read();
        bit [15:0]  source = latched_valid ? latched : count[15:0];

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

    // p. 1-310 Counter Loading: the count loads on a rising then a falling edge after the write.
    function void clk_rise();
        if (load_pending)
            load_armed = 1'b1;
    endfunction

    function void clk_fall();
        if (load_armed) begin
            count        = preset + break_offset;
            running      = 1'b1;
            loaded       = 1'b1;
            load_pending = 1'b0;
            load_armed   = 1'b0;
            if (mode == 0)
                out = 1'b0;     // p. 1-310: low until terminal count, also after a reload
        end
        else if (running) begin
            case (mode)
                0: step_mode0();
                2: step_mode2();
                3: step_mode3();
                default: ;
            endcase
        end
    endfunction

    // p. 1-310: high at terminal count; "continues to decrement after terminal count".
    function void step_mode0();
        count = (count == 0) ? 65535 : count - 1;
        if (count == 0)
            out = 1'b1;
    endfunction

    // p. 1-311: low for one CLK; period equals N.
    function void step_mode2();
        if (count == 1) begin
            count = preset + break_offset;
            out   = 1'b1;
        end
        else begin
            count = count - 1;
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
        else
            count = count - step_size;
    endfunction
endclass
