//
// pit_cov
// Functional coverage from docs/verification_plan.md section 5. The scoreboard calls the
// sample_* functions with the model state, so every bin is measured from observed traffic
// and the datasheet model, never from what a test meant to do.
//
class pit_cov;
    // Plan bin names: cp_count_class, cp_load_timing, cp_load_clk_phase and so on.
    localparam int CLS_ZERO = 0, CLS_ONE = 1, CLS_TWO = 2, CLS_SMALL = 3, CLS_MID = 4,
                   CLS_LARGE = 5, CLS_MAX = 6;
    localparam int LT_IDLE = 0, LT_BEFORE_TC = 1, LT_AT_TC = 2, LT_AFTER_TC = 3;
    localparam int GE_HELD_HIGH = 0, GE_LOW = 1, GE_RISE_MID = 2, GE_RISE_AT_TC = 3;
    localparam int RW_BACK_TO_BACK = 0, RW_WHILE_OTHER_COUNTS = 1, RW_CTRL_MID_COUNT = 2;

    // R8, R10
    covergroup cg_ctrl with function sample(bit [1:0] sc, bit [2:0] m_code);
        cp_ctrl_sc: coverpoint sc {
            bins counter[] = {[0:2]};
            bins illegal   = {3};
        }
        cp_ctrl_mode: coverpoint m_code {
            bins code[] = {[0:7]};
        }
    endgroup

    // R9, R11, R14, R41: sampled when a full count is written, so the setting was used
    covergroup cg_cfg with function sample(int cnt, int mode, bit bcd, bit [1:0] rl);
        cp_cnt:  coverpoint cnt  { bins c[] = {[0:2]}; }
        cp_mode: coverpoint mode { bins m[] = {[0:5]}; }
        cp_bcd:  coverpoint bcd  { bins binary = {0}; bins decimal = {1}; }
        cp_rl:   coverpoint rl   { bins lsb = {1}; bins msb = {2}; bins lsb_msb = {3}; }
        cx_mode_bcd_rl: cross cp_cnt, cp_mode, cp_bcd, cp_rl;
    endgroup

    // R15, R16, R17, R24, R26, R27
    covergroup cg_load with function sample(int cls, bit odd, int timing, bit clk_high,
                                            bit lsb_reload);
        cp_count_class: coverpoint cls {
            bins zero  = {CLS_ZERO};
            bins one   = {CLS_ONE};
            bins two   = {CLS_TWO};
            bins small_n = {CLS_SMALL};
            bins mid   = {CLS_MID};
            bins large_n = {CLS_LARGE};
            bins max   = {CLS_MAX};
        }
        cp_count_parity: coverpoint odd { bins even = {0}; bins odd = {1}; }
        cp_load_timing: coverpoint timing {
            bins idle        = {LT_IDLE};
            bins before_tc   = {LT_BEFORE_TC};
            bins at_tc       = {LT_AT_TC};
            bins after_tc    = {LT_AFTER_TC};
        }
        // R24: an LSB-only reload while the counter runs (the "partial reload" of the plan)
        cp_load_partial: coverpoint lsb_reload { bins lsb_only_reload = {1}; }
        cp_load_clk_phase: coverpoint clk_high { bins clk_low = {0}; bins clk_high = {1}; }
    endgroup

    // R22, R30, R32
    covergroup cg_gate with function sample(int mode, int ev);
        cp_mode: coverpoint mode { bins m[] = {[0:5]}; }
        cp_gate_event: coverpoint ev {
            bins held_high = {GE_HELD_HIGH};
            bins low       = {GE_LOW};
            bins rise_mid  = {GE_RISE_MID};
            bins rise_at_tc = {GE_RISE_AT_TC};
        }
        cx_mode_gate: cross cp_mode, cp_gate_event;
    endgroup

    // R28: where in a mode 3 period the gate went low
    covergroup cg_gate_m3 with function sample(int where);
        cp_gate_vs_count: coverpoint where {
            bins high_half       = {0};
            bins low_half        = {1};
            bins reload_boundary = {2};
        }
    endgroup

    // R34
    covergroup cg_pulse with function sample(bit saw_rise, bit saw_fall);
        cp_gate_pulse_width: coverpoint {saw_rise, saw_fall} {
            // A pulse with no CLK rise inside it breaks tGS/tGH (p. 1-316); C7 keeps it out
            // of legal stimulus, so it is not a coverage goal.
            ignore_bins no_clk_edge = {2'b00};
            bins rise_only   = {2'b10};
            bins spans_fall  = {2'b01, 2'b11};
        }
    endgroup

    // R36, R37
    covergroup cg_read with function sample(bit latched, int when);
        cp_read_kind: coverpoint latched { bins unlatched = {0}; bins latched = {1}; }
        cp_read_when: coverpoint when {
            bins before_load = {0};
            bins mid_count   = {1};
            bins after_tc    = {2};
        }
    endgroup

    // R1, R2
    covergroup cg_bus with function sample(bit [1:0] addr, bit is_read);
        cp_addr: coverpoint addr { bins a[] = {[0:3]}; }
        cp_dir:  coverpoint is_read { bins write = {0}; bins read = {1}; }
        cp_bus_addr: cross cp_addr, cp_dir;
    endgroup

    // R20
    covergroup cg_rewrite with function sample(int kind);
        cp_bus_rewrite: coverpoint kind {
            bins back_to_back       = {RW_BACK_TO_BACK};
            bins while_other_counts = {RW_WHILE_OTHER_COUNTS};
            bins ctrl_mid_count     = {RW_CTRL_MID_COUNT};
        }
    endgroup

    // R12
    covergroup cg_order with function sample(int perm);
        cp_prog_order: coverpoint perm { bins order[] = {[0:5]}; }
    endgroup

    // R13
    covergroup cg_active with function sample(int n_modes);
        cx_counters_active: coverpoint n_modes { bins two = {2}; bins three = {3}; }
    endgroup

    // R40
    covergroup cg_bcd with function sample(int pos);
        cp_bcd_borrow: coverpoint pos {
            bins into_tens      = {1};
            bins into_hundreds  = {2};
            bins into_thousands = {3};
            bins from_10000     = {4};
        }
    endgroup

    int         order [$];
    bit [2:0]   seen;
    bit [2:0]   prev_gate = 3'b111;
    int         last_wr_sel = -1;
    bit         clk_since_write;

    function new();
        cg_ctrl    = new();
        cg_cfg     = new();
        cg_load    = new();
        cg_gate    = new();
        cg_gate_m3 = new();
        cg_pulse   = new();
        cg_read    = new();
        cg_bus     = new();
        cg_rewrite = new();
        cg_order   = new();
        cg_active  = new();
        cg_bcd     = new();
    endfunction

    function void reset();
        order.delete();
        seen        = 3'b000;
        last_wr_sel = -1;
    endfunction

    // Called before the scoreboard applies t to the models.
    function void sample_bus(bus_txn t, pit_counter_model m [3]);
        cg_bus.sample(t.addr, t.is_read());

        case (t.kind)
            CTRL_WORD: begin
                cg_ctrl.sample(t.sel, t.mode);
                if (t.sel != 2'b11) begin
                    if (m[t.sel].running)
                        cg_rewrite.sample(RW_CTRL_MID_COUNT);
                    if (!seen[t.sel]) begin
                        seen[t.sel] = 1'b1;
                        order.push_back(t.sel);
                        if (order.size() == 3)
                            cg_order.sample(perm_index());
                    end
                end
            end
            LOAD_LSB, LOAD_MSB: begin
                if (last_wr_sel == t.sel && !clk_since_write)
                    cg_rewrite.sample(RW_BACK_TO_BACK);
                for (int i = 0; i < 3; i++)
                    if (i != t.sel && m[i].running)
                        cg_rewrite.sample(RW_WHILE_OTHER_COUNTS);
                last_wr_sel     = t.sel;
                clk_since_write = 1'b0;
            end
            READ: begin
                if (t.sel != 2'b11 && m[t.sel].configured)
                    cg_read.sample(m[t.sel].latched_valid,
                                   !m[t.sel].loaded ? 0 :
                                   (m[t.sel].tc_reached || m[t.sel].wrapped) ? 2 : 1);
            end
            default: ;
        endcase
    endfunction

    // Called after a write completed a count; the pre-write state is passed in.
    function void sample_load(int cnt, pit_counter_model m, bit was_running, bit was_tc,
                              int was_count, bit clk_high);
        int cls;
        int timing;
        int v = m.preset;

        if (v == m.modulus())          cls = CLS_ZERO;
        else if (v == 1)               cls = CLS_ONE;
        else if (v == 2)               cls = CLS_TWO;
        else if (v < 16)               cls = CLS_SMALL;
        else if (v < 4096)             cls = CLS_MID;
        else if (v < m.modulus() - 1)  cls = CLS_LARGE;
        else                           cls = CLS_MAX;

        if (!was_running)                       timing = LT_IDLE;
        else if (was_tc && was_count == 0)      timing = LT_AT_TC;
        else if (was_tc)                        timing = LT_AFTER_TC;
        else                                    timing = LT_BEFORE_TC;

        cg_cfg.sample(cnt, m.mode, m.bcd, m.rl);
        cg_load.sample(cls, v % 2, timing, clk_high, was_running && m.rl == 2'b01);
    endfunction

    // Called on a CLK rise, before the model sees it.
    function void sample_rise(int cnt, pit_counter_model m, cnt_evt_t e);
        int ev;
        bit at_tc;

        clk_since_write = 1'b1;
        if (m.configured && m.loaded) begin
            at_tc = (m.mode == 2 || m.mode == 3) ? (m.count <= 2) : m.tc_reached;
            if (e.gate_rose)
                ev = at_tc ? GE_RISE_AT_TC : GE_RISE_MID;
            else
                ev = e.gate ? GE_HELD_HIGH : GE_LOW;
            cg_gate.sample(m.mode, ev);

            if (m.mode == 3 && prev_gate[cnt] && !e.gate)
                cg_gate_m3.sample(m.count <= 3 ? 2 : (m.out ? 0 : 1));
        end
        prev_gate[cnt] = e.gate;
    endfunction

    // Called on a CLK fall, after the model has stepped.
    function void sample_fall(pit_counter_model m [3], int cnt);
        int     modes [$];

        if (m[cnt].bcd && m[cnt].last_borrow != 0)
            cg_bcd.sample(m[cnt].last_borrow);

        for (int i = 0; i < 3; i++)
            if (m[i].running && !(m[i].mode inside {modes}))
                modes.push_back(m[i].mode);
        if (modes.size() >= 2)
            cg_active.sample(modes.size());
    endfunction

    function void sample_pulse(cnt_evt_t e);
        cg_pulse.sample(e.pulse_saw_rise, e.pulse_saw_fall);
    endfunction

    function int perm_index();
        // 012, 021, 102, 120, 201, 210
        return order[0] * 2 + ((order[1] > order[2]) ? 1 : 0);
    endfunction

    function void report();
        $display("[COV] cg_ctrl    %5.1f%%", cg_ctrl.get_coverage());
        $display("[COV] cg_cfg     %5.1f%%", cg_cfg.get_coverage());
        $display("[COV] cg_load    %5.1f%%", cg_load.get_coverage());
        $display("[COV] cg_gate    %5.1f%%", cg_gate.get_coverage());
        $display("[COV] cg_gate_m3 %5.1f%%", cg_gate_m3.get_coverage());
        $display("[COV] cg_pulse   %5.1f%%", cg_pulse.get_coverage());
        $display("[COV] cg_read    %5.1f%%", cg_read.get_coverage());
        $display("[COV] cg_bus     %5.1f%%", cg_bus.get_coverage());
        $display("[COV] cg_rewrite %5.1f%%", cg_rewrite.get_coverage());
        $display("[COV] cg_order   %5.1f%%", cg_order.get_coverage());
        $display("[COV] cg_active  %5.1f%%", cg_active.get_coverage());
        $display("[COV] cg_bcd     %5.1f%%", cg_bcd.get_coverage());
        $display("[COV] total      %5.1f%%", $get_coverage());
    endfunction
endclass
