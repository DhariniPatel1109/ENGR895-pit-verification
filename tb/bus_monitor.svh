//
// bus_monitor
// Rebuilds bus_txn objects from pins alone. It tracks each counter's RL setting so it can
// name a count byte as LSB or MSB (p. 1-313) without any link to the driver.
//
class bus_monitor;
    virtual pit_if      vif;
    mailbox #(bus_txn)  out_mbx;
    mailbox #(bus_txn)  sb_mbx;

    bit [1:0]   rl_q     [4];   // indexed by SC, so SC=11 needs no special case
    bit         msb_next [4];

    function new(virtual pit_if vif, mailbox #(bus_txn) out_mbx, mailbox #(bus_txn) sb_mbx);
        this.vif     = vif;
        this.out_mbx = out_mbx;
        this.sb_mbx  = sb_mbx;
        clear_state();
    endfunction

    // RL=10 matches the RTL reset value; the datasheet leaves it undefined (A-001).
    function void clear_state();
        foreach (rl_q[i]) begin
            rl_q[i]     = 2'b10;
            msb_next[i] = 1'b0;
        end
    endfunction

    task run();
        bit         wr_active = 1'b0;
        bit         rd_active = 1'b0;
        bit         wr_now;
        bit         rd_now;
        bit [1:0]   addr_q;
        bit [7:0]   data_q;

        forever begin
            @(vif.mon_cb);

            if (vif.mon_cb.reset === 1'b1) begin
                clear_state();
                wr_active = 1'b0;
                rd_active = 1'b0;
                continue;
            end

            wr_now = (vif.mon_cb.cs_n === 1'b0) && (vif.mon_cb.wr_n === 1'b0);
            rd_now = (vif.mon_cb.cs_n === 1'b0) && (vif.mon_cb.rd_n === 1'b0);

            // A write takes effect on the WR rising edge; CS rising first cancels it.
            if (wr_active && (vif.mon_cb.wr_n === 1'b1))
                emit_write(addr_q, data_q);
            if (rd_active && !rd_now)
                emit_read(addr_q, data_q);

            if (wr_now) begin
                addr_q = vif.mon_cb.addr;
                data_q = vif.mon_cb.data_in;
            end
            else if (rd_now) begin
                addr_q = vif.mon_cb.addr;
                data_q = vif.mon_cb.data_out;
            end

            wr_active = wr_now;
            rd_active = rd_now;
        end
    endtask

    function void emit_write(bit [1:0] a, bit [7:0] d);
        bus_txn t = new();
        t.addr = a;
        t.data = d;

        if (a == 2'b11) begin
            t.sel  = d[7:6];
            t.rl   = d[5:4];
            t.mode = d[3:1];
            t.bcd  = d[0];
            t.kind = (t.rl == 2'b00) ? LATCH : CTRL_WORD;
            if (t.kind == CTRL_WORD) begin
                rl_q[t.sel]     = t.rl;
                msb_next[t.sel] = 1'b0;
            end
        end
        else begin
            t.sel = a;
            t.rl  = rl_q[a];
            case (t.rl)
                2'b01:   t.kind = LOAD_LSB;
                2'b10:   t.kind = LOAD_MSB;
                default: begin
                    t.kind      = msb_next[a] ? LOAD_MSB : LOAD_LSB;
                    msb_next[a] = ~msb_next[a];
                end
            endcase
        end

        publish(t);
    endfunction

    function void emit_read(bit [1:0] a, bit [7:0] d);
        bus_txn t = new();
        t.kind = READ;
        t.addr = a;
        t.sel  = a;
        t.data = d;
        publish(t);
    endfunction

    function void publish(bus_txn t);
        $display("[MON] %0t %s", $time, t.convert2string());
        void'(out_mbx.try_put(t));
        void'(sb_mbx.try_put(t));
    endfunction
endclass
