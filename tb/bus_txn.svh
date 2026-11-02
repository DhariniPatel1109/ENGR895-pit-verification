//
// bus_txn
// One CPU bus access. Constraints keep random stimulus legal; directed tests fix fields
// with randomize() with {...}. Turn c_sel_legal off to reach SC=11 on purpose.
//
class bus_txn;
    rand bus_kind_e         kind;
    rand bit    [1:0]       sel;            // target counter (SC field for control words)
    rand bit    [1:0]       rl;
    rand bit    [2:0]       mode;
    rand bit                bcd;
    rand bit    [1:0]       addr;
    rand bit    [7:0]       data;           // for READ, filled in by the monitor
    rand int unsigned       pulse_cycles;   // rd_n/wr_n low time
    rand int unsigned       idle_cycles;    // gap before the next access

    constraint c_sel_legal { sel != 2'b11; }

    // p. 1-308 address table
    constraint c_addr {
        if (kind inside {CTRL_WORD, LATCH})
            addr == 2'b11;
        else
            addr == sel;
    }

    // p. 1-310 control word format, p. 1-314 latch command
    constraint c_ctrl {
        kind == CTRL_WORD -> rl != 2'b00;
        kind == LATCH     -> rl == 2'b00;
        kind inside {CTRL_WORD, LATCH} -> data == {sel, rl, mode, bcd};
    }

    constraint c_pulse { pulse_cycles inside {[2:4]}; }     // verification plan C2
    constraint c_idle  { idle_cycles  inside {[1:4]}; }

    function bit is_read();
        return kind == READ;
    endfunction

    function string convert2string();
        return $sformatf("%s cnt=%0d addr=%0d data=%02h", kind.name(), sel, addr, data);
    endfunction

    // Reads return data the sender cannot know, so data is compared on writes only.
    function bit matches_op(bus_txn other);
        return kind == other.kind && addr == other.addr && (is_read() || data == other.data);
    endfunction
endclass
