//
// t_smoke
// Five directed scenarios for modes 0, 2 and 3 in binary with gate high. The scoreboard
// does the checking. CLK rests low during every write, so each load sees a rising then a
// falling edge (R15) and D-003 stays out of the way; D-003 has its own directed test later.
// Nothing reads a mode 0 counter after terminal count, because that is D-001.
//
// +TEST=t_smoke runs all five; +TEST=t_mode0 and so on runs one.
//
class t_smoke extends pit_test;
    localparam bit [1:0] RL_LSB  = 2'b01;
    localparam bit [1:0] RL_MSB  = 2'b10;
    localparam bit [1:0] RL_BOTH = 2'b11;

    string which;

    function new(virtual pit_if vif, string which);
        super.new(vif);
        this.which = which;
    endfunction

    virtual task body();
        case (which)
            "t_smoke": begin
                t_mode0();
                env.restart();
                t_mode2();
                env.restart();
                t_mode3();
                env.restart();
                t_load_rl();
                env.restart();
                t_latch();
            end
            "t_mode0":   t_mode0();
            "t_mode2":   t_mode2();
            "t_mode3":   t_mode3();
            "t_load_rl": t_load_rl();
            "t_latch":   t_latch();
            default:     $fatal(1, "[TEST] unknown scenario %s", which);
        endcase
    endtask

    task load16(bit [1:0] c, bit [15:0] value);
        load(LOAD_LSB, c, value[7:0]);
        load(LOAD_MSB, c, value[15:8]);
    endtask

    task read16(bit [1:0] c);
        bit [7:0]   lo;
        bit [7:0]   hi;
        read(c, lo);
        read(c, hi);
        $display("[TEST] cnt=%0d read %02h%02h", c, hi, lo);
    endtask

    // R18, and R3 through a read at the control address
    task t_mode0();
        bit [7:0]   value;

        $display("[TEST] --- t_mode0");
        ctrl_word(0, RL_LSB, 3'b000, 1'b0);
        ctrl_word(1, RL_LSB, 3'b000, 1'b0);
        ctrl_word(2, RL_LSB, 3'b000, 1'b0);
        load(LOAD_LSB, 0, 8'd5);
        load(LOAD_LSB, 1, 8'd3);
        load(LOAD_LSB, 2, 8'd7);
        env.clk.tick(3'b111, 12);

        read_control(value);
        check_range("control read", value, 0, 0);
    endtask

    // R23, R24: period, then a reload that takes effect on the next period
    task t_mode2();
        $display("[TEST] --- t_mode2");
        ctrl_word(0, RL_LSB, 3'b010, 1'b0);
        ctrl_word(1, RL_LSB, 3'b010, 1'b0);
        ctrl_word(2, RL_LSB, 3'b110, 1'b0);      // M2 is a don't-care (R10)
        load(LOAD_LSB, 0, 8'd4);
        load(LOAD_LSB, 1, 8'd2);
        load(LOAD_LSB, 2, 8'd7);
        env.clk.tick(3'b111, 20);

        load(LOAD_LSB, 0, 8'd3);
        env.clk.tick(3'b111, 12);
    endtask

    // R26, R27: even and odd N
    task t_mode3();
        $display("[TEST] --- t_mode3");
        ctrl_word(0, RL_LSB, 3'b011, 1'b0);
        ctrl_word(1, RL_LSB, 3'b011, 1'b0);
        ctrl_word(2, RL_LSB, 3'b111, 1'b0);      // M2 is a don't-care (R10)
        load(LOAD_LSB, 0, 8'd6);
        load(LOAD_LSB, 1, 8'd5);
        load(LOAD_LSB, 2, 8'd3);
        env.clk.tick(3'b111, 24);
    endtask

    // R14, R35, R36: each RL setting, read back through a stopped CLK
    task t_load_rl();
        bit [7:0]   value;

        $display("[TEST] --- t_load_rl");
        ctrl_word(0, RL_LSB,  3'b000, 1'b0);
        ctrl_word(1, RL_MSB,  3'b000, 1'b0);
        ctrl_word(2, RL_BOTH, 3'b000, 1'b0);
        load(LOAD_LSB, 0, 8'h20);
        load(LOAD_MSB, 1, 8'h01);
        load16(2, 16'h0123);
        env.clk.tick(3'b111, 5);

        read(0, value);
        read(1, value);
        read16(2);
    endtask

    // R37, R39: the latched value holds while the counter moves on
    task t_latch();
        $display("[TEST] --- t_latch");
        ctrl_word(0, RL_BOTH, 3'b000, 1'b0);
        ctrl_word(1, RL_BOTH, 3'b010, 1'b0);
        load16(0, 16'h0123);
        load16(1, 16'h0040);
        env.clk.tick(3'b011, 4);

        latch(0);
        latch(1);
        env.clk.tick(3'b011, 6);

        read16(0);      // latched
        read16(1);
        read16(0);      // live again
        read16(1);
    endtask
endclass
