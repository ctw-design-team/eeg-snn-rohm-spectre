`timescale 1ns/1ps
// CTW SNN controller V0.4, Verilog-2001, one synchronous core clock domain.
// 144 -> 32 -> 16 -> 10. All PRE/POST and configuration nets are internal
// to the chip. Connect SDO to a pad whose output enable is !CS_N if shared.
//
// SPI Mode 0: MSB first within each byte, one command per CS_N assertion.
// CLK nominal 50 MHz; SPI oversampled by CLK, SCLK <= 5 MHz at 50 MHz.
// Host: high/low SCLK, CS setup/hold and CS-high gap >= 5 CLK periods;
// SDI changes on SCLK falling edge (first bit valid before first rise).
// Keep SCLK low outside transactions. Keep RST_N low >= 2 CLK periods.
// 01 LOAD_MASK  18 bytes, mask[143:136] first, mask[7:0] last;
//               pixel bit index = 12*y+x, x,y=0..11.
// 02 CFG        7 bytes: teacher[9:8] (bits 1:0), teacher[7:0],
//               control[7:0] = {2'b00, accum_mode, init, reset, grp[1:0], learn},
//               pulse_w, stagger_cyc, win_cycles[15:8], win_cycles[7:0].
//               Group 0=none, 1=L1->L2, 2=L2->L3, 3=L3->L4.
//               init/reset mutually exclusive; group must be nonzero.
//               W_RST/W_INIT hold the selected layer for 64 CLK periods
//               (1.28 us at 50 MHz). BUSY covers the preset interval.
//               Actual CW settling and peak current need analog verification.
// 03 START      no payload. Accepted only when idle.
// 04 READ       11 dummy bytes; SDO returns status, count0..count9.
//               Status = {VALID,TIE,OVERFLOW,0,WIN[3:0]}.
//               Read snapshot is frozen at opcode completion; while BUSY
//               or before first DONE, reads return eleven zero bytes.
// 05 SET_BURSTS 1 byte: 1..31 (bits 7:5 zero), default 16.
// 06 CLR_CNT    no payload. Clears counters and result flags when idle.
// START preserves counters and OVERFLOW when ACCUM_MODE is set.
// LOAD/CFG/SET_BURSTS/START/CLR_CNT commit on CS rising with exact length.
// Invalid/partial commands, or writes ending while BUSY, are ignored.
// DONE is sticky until an accepted START or CLR_CNT. BUSY covers frame
// finalize and preset. Preset does not assert or clear DONE.
// Zero PULSE_W/STAGGER_CYC -> 1. Effective slot period=max(width,stagger).
// WIN_CYCLES is from frame start; clamp to >=(16*N_BURSTS-1)*slot+width+3 clocks.
// Effective internal window is 17-bit to allow maximum 31*16*255 cycles.
// Count windows include synchronized events on final count cycle.
// POST high/low >=2 CLK periods recommended; narrow/closely spaced analog
// spikes require a pulse stretcher or event handshake upstream.
// No analog current, CDC MTBF, STA, or pad/PDK signoff implied by RTL.
module ctw_snn_ctrl_144 (
    input wire CLK,
    input wire RST_N,
    input wire SCLK,
    input wire SDI,
    input wire CS_N,
    output reg SDO,
    output wire [143:0] PRE_SPIKE,
    input wire [9:0] POST_L4_SPIKE,
    output reg [9:0] TEACHER_MASK,
    output reg LEARN_EN,
    output reg [1:0] PRESET_GRP,
    output reg [2:0] W_RST,
    output reg [2:0] W_INIT,
    output reg [7:0] PULSE_W,
    output reg [7:0] STAGGER_CYC,
    output reg [15:0] WIN_CYCLES,
    output reg [4:0] N_BURSTS,
    output wire BUSY,
    output reg DONE,
    output reg [3:0] WIN,
    output reg VALID,
    output reg TIE,
    output reg OVERFLOW,
    output wire [79:0] CNT_FLAT,
    output reg ACCUM_MODE
);
    localparam [7:0] CMD_LOAD_MASK   = 8'h01;
    localparam [7:0] CMD_CFG         = 8'h02;
    localparam [7:0] CMD_START_FRAME = 8'h03;
    localparam [7:0] CMD_READ_RESULT = 8'h04;
    localparam [7:0] CMD_SET_BURSTS = 8'h05;
    localparam [7:0] CMD_CLR_CNT    = 8'h06;

    // Asynchronous assertion, synchronous release of internal reset.
    (* ASYNC_REG = "TRUE" *) reg [1:0] reset_pipe;
    always @(posedge CLK or negedge RST_N)
        if (!RST_N) reset_pipe <= 2'b00;
        else reset_pipe <= {reset_pipe[0],1'b1};
    wire rst_n = reset_pipe[1];

    // Oversampled SPI: no wide asynchronous mailbox or clock mux.
    (* ASYNC_REG = "TRUE" *) reg [1:0] sclk_sync, sdi_sync, cs_sync;
    reg sclk_d, cs_d;
    wire spi_rise = sclk_sync[1] && !sclk_d;
    wire spi_fall = !sclk_sync[1] && sclk_d;
    wire spi_end = cs_sync[1] && !cs_d;
    always @(posedge CLK or negedge rst_n) begin
        if (!rst_n) begin
            sclk_sync <= 0; sdi_sync <= 0; cs_sync <= 2'b11;
            sclk_d <= 0; cs_d <= 1;
        end else begin
            sclk_sync <= {sclk_sync[0],SCLK};
            sdi_sync <= {sdi_sync[0],SDI};
            cs_sync <= {cs_sync[0],CS_N};
            sclk_d <= sclk_sync[1];
            cs_d <= cs_sync[1];
        end
    end

    reg [7:0] rx_byte, opcode;
    reg [2:0] bit_count;
    reg [5:0] byte_count;
    reg [143:0] payload;
    reg [87:0] tx_shift;
    reg tx_active;
    wire [7:0] assembled_byte = {rx_byte[6:0],sdi_sync[1]};

    reg [143:0] mask_in;
    reg [7:0] cnt [0:9];
    genvar n;
    generate for (n=0;n<10;n=n+1) begin : g_count_out
        assign CNT_FLAT[n*8 +: 8] = cnt[n];
    end endgenerate

    always @(posedge CLK or negedge rst_n) begin
        if (!rst_n) begin
            rx_byte <= 0; opcode <= 0; bit_count <= 0;
            byte_count <= 0; payload <= 0; tx_shift <= 0;
            tx_active <= 0; SDO <= 0;
        end else if (cs_sync[1]) begin
            rx_byte <= 0; opcode <= 0; bit_count <= 0;
            byte_count <= 0; tx_active <= 0; SDO <= 0;
        end else begin
            if (spi_rise) begin
                rx_byte <= assembled_byte;
                bit_count <= bit_count + 1'b1;
                if (bit_count == 3'd7) begin
                    if (byte_count == 0) begin
                        opcode <= assembled_byte;
                        if (assembled_byte == CMD_READ_RESULT) begin
                            tx_active <= 1'b1;
                            if (DONE && !BUSY)
                                tx_shift <= {{VALID,TIE,OVERFLOW,1'b0,WIN},
                                    cnt[0],cnt[1],cnt[2],cnt[3],cnt[4],
                                    cnt[5],cnt[6],cnt[7],cnt[8],cnt[9]};
                            else tx_shift <= 88'b0;
                        end
                    end else if (opcode == CMD_LOAD_MASK || opcode == CMD_CFG || opcode == CMD_SET_BURSTS)
                        payload <= {payload[135:0],assembled_byte};
                    if (byte_count != 6'd63)
                        byte_count <= byte_count + 1'b1;
                end
            end
            // First response bit appears on the falling edge after opcode.
            if (spi_fall) begin
                if (tx_active) begin
                    SDO <= tx_shift[87];
                    tx_shift <= {tx_shift[86:0],1'b0};
                end else SDO <= 1'b0;
            end
        end
    end

    // CFG payload bytes occupy bits 55:0, oldest byte at [55:48].
    wire [7:0] cfg_hi = payload[55:48];
    wire [7:0] cfg_ctrl = payload[39:32];
    wire [1:0] cfg_group = cfg_ctrl[2:1];
    wire cfg_valid = (cfg_hi[7:2] == 0) && (cfg_ctrl[7:6] == 0) &&
        !(cfg_ctrl[4] && cfg_ctrl[3]) &&
        (!(cfg_ctrl[4] || cfg_ctrl[3]) || cfg_group != 0);
    wire [7:0] width_eff = PULSE_W == 0 ? 8'd1 : PULSE_W;
    wire [7:0] stagger_eff = STAGGER_CYC == 0 ? 8'd1 : STAGGER_CYC;
    wire [7:0] slot_eff = width_eff > stagger_eff ? width_eff : stagger_eff;
    wire [16:0] slot17 = {9'b0,slot_eff};
    wire [12:0] burst_slots_product = N_BURSTS * slot_eff;
    wire [16:0] min_window = {burst_slots_product,4'b0} - slot17 +
                                  {9'b0,width_eff} + 17'd3;
    wire [16:0] effective_window = {1'b0,WIN_CYCLES} >= min_window ?
                                  {1'b0,WIN_CYCLES} : min_window;
    reg frame_busy;
    reg [6:0] preset_left;
    assign BUSY = frame_busy | (preset_left != 0);
    wire start_req = spi_end && !BUSY && bit_count == 0 &&
                     opcode == CMD_START_FRAME && byte_count == 1;
    wire clr_cnt_req = spi_end && !BUSY && bit_count == 0 &&
                       opcode == CMD_CLR_CNT && byte_count == 1;

    always @(posedge CLK or negedge rst_n) begin
        if (!rst_n) begin
            mask_in <= 0; TEACHER_MASK <= 0; LEARN_EN <= 0; ACCUM_MODE <= 0;
            PRESET_GRP <= 0; PULSE_W <= 8'd1; STAGGER_CYC <= 8'd1;
            WIN_CYCLES <= 16'd1024; N_BURSTS <= 5'd16; W_RST <= 0; W_INIT <= 0; preset_left <= 0;
        end else begin
            if (preset_left != 0) begin
                preset_left <= preset_left - 1'b1;
                if (preset_left == 1) begin W_RST <= 0; W_INIT <= 0; end
            end
            if (spi_end && !BUSY && bit_count == 0) begin
                if (opcode == CMD_LOAD_MASK && byte_count == 6'd19)
                    mask_in <= payload;
                else if (opcode == CMD_SET_BURSTS && byte_count == 6'd2 &&
                         payload[7:5] == 0 && payload[4:0] != 0)
                    N_BURSTS <= payload[4:0];
                else if (opcode == CMD_CFG && byte_count == 6'd8 && cfg_valid) begin
                    TEACHER_MASK <= {payload[49:48],payload[47:40]};
                    LEARN_EN <= cfg_ctrl[0];
                    ACCUM_MODE <= cfg_ctrl[5];
                    PRESET_GRP <= cfg_group;
                    PULSE_W <= payload[31:24] == 0 ? 8'd1 : payload[31:24];
                    STAGGER_CYC <= payload[23:16] == 0 ? 8'd1 : payload[23:16];
                    WIN_CYCLES <= payload[15:0];
                    if (cfg_ctrl[3]) begin
                        W_RST <= 3'b001 << (cfg_group-1'b1);
                        preset_left <= 7'd64;
                    end
                    if (cfg_ctrl[4]) begin
                        W_INIT <= 3'b001 << (cfg_group-1'b1);
                        preset_left <= 7'd64;
                    end
                end
            end
        end
    end

    // Always-running two-flop synchronizer and rising-edge detector.
    (* ASYNC_REG = "TRUE" *) reg [9:0] post_meta, post_sync;
    reg [9:0] post_d;
    wire [9:0] post_rise = post_sync & ~post_d;
    always @(posedge CLK or negedge rst_n) begin
        if (!rst_n) begin post_meta <= 0; post_sync <= 0; post_d <= 0; end
        else begin post_meta <= POST_L4_SPIKE; post_sync <= post_meta; post_d <= post_sync; end
    end

    reg [15:0] group_active, group_position;
    reg [7:0] pulse_left, slot_left;
    reg [16:0] window_left;
    reg [4:0] bursts_left;
    reg finalize_pending;
    // Row-major image; 16 nonoverlapping 3x3 patches, row-major patch order.
    genvar p;
    generate for (p=0;p<144;p=p+1) begin : g_pre
        localparam integer PATCH = ((p/12)/3)*4 + ((p%12)/3);
        assign PRE_SPIKE[p] = mask_in[p] & group_active[PATCH];
    end endgenerate

    reg [7:0] max_cnt;
    reg [3:0] max_win;
    reg max_tie;
    integer k;
    always @* begin
        max_cnt = 0; max_win = 0; max_tie = 0;
        for (k=0;k<10;k=k+1) begin
            if (cnt[k] > max_cnt) begin
                max_cnt = cnt[k]; max_win = k; max_tie = 0;
            end else if (cnt[k] == max_cnt && max_cnt != 0)
                max_tie = 1;
        end
    end

    integer i;
    always @(posedge CLK or negedge rst_n) begin
        if (!rst_n) begin
            frame_busy <= 0; DONE <= 0; VALID <= 0; TIE <= 0; WIN <= 0; OVERFLOW <= 0;
            group_active <= 0; group_position <= 0; pulse_left <= 0; slot_left <= 0;
            window_left <= 0; bursts_left <= 0; finalize_pending <= 0;
            for (i=0;i<10;i=i+1) cnt[i] <= 0;
        end else if (clr_cnt_req) begin
            DONE <= 0; VALID <= 0; TIE <= 0; WIN <= 0; OVERFLOW <= 0;
            for (i=0;i<10;i=i+1) cnt[i] <= 0;
        end else if (start_req) begin
            frame_busy <= 1; DONE <= 0; VALID <= 0; TIE <= 0; WIN <= 0;
            finalize_pending <= 0; window_left <= effective_window; bursts_left <= N_BURSTS;
            group_position <= 16'h0001; group_active <= 16'h0001;
            pulse_left <= width_eff; slot_left <= slot_eff;
            if (!ACCUM_MODE) begin
                OVERFLOW <= 0;
                for (i=0;i<10;i=i+1) cnt[i] <= 0;
            end
        end else if (frame_busy) begin
            if (finalize_pending) begin
                // Counters already include events at the final count edge.
                frame_busy <= 0; DONE <= 1; finalize_pending <= 0;
                WIN <= max_win; VALID <= (max_cnt != 0); TIE <= max_tie;
                group_active <= 0;
            end else begin
                for (i=0;i<10;i=i+1) begin
                    if (post_rise[i]) begin
                        if (cnt[i] != 8'hff) cnt[i] <= cnt[i] + 1'b1;
                        if (cnt[i] >= 8'hfe) OVERFLOW <= 1;
                    end
                end
                if (pulse_left != 0) begin
                    pulse_left <= pulse_left - 1'b1;
                    if (pulse_left == 1) group_active <= 0;
                end
                if (slot_left != 0) begin
                    slot_left <= slot_left - 1'b1;
                    if (slot_left == 1) begin
                        if (!group_position[15]) begin
                            group_position <= group_position << 1;
                            group_active <= group_position << 1;
                            pulse_left <= width_eff;
                            slot_left <= slot_eff;
                        end else if (bursts_left > 1) begin
                            bursts_left <= bursts_left - 1'b1;
                            group_position <= 16'h0001;
                            group_active <= 16'h0001;
                            pulse_left <= width_eff;
                            slot_left <= slot_eff;
                        end
                    end
                end
                if (window_left == 17'd1) begin
                    window_left <= 0; finalize_pending <= 1;
                    group_active <= 0;
                end else window_left <= window_left - 1'b1;
            end
        end
    end
endmodule
