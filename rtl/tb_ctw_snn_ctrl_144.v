`timescale 1ns/1ps
// Run: iverilog -g2001 -Wall -s tb_ctw_snn_ctrl_144 -o simv \
//      ctw_snn_ctrl_144.v tb_ctw_snn_ctrl_144.v
//      vvp simv
module tb_ctw_snn_ctrl_144;
    reg CLK=0, RST_N=0, SCLK=0, SDI=0, CS_N=1;
    reg [9:0] POST_L4_SPIKE=0;
    wire SDO, LEARN_EN, BUSY, DONE, VALID, TIE, OVERFLOW, ACCUM_MODE;
    wire [143:0] PRE_SPIKE;
    wire [9:0] TEACHER_MASK;
    wire [1:0] PRESET_GRP;
    wire [2:0] W_RST,W_INIT;
    wire [7:0] PULSE_W, STAGGER_CYC;
    wire [15:0] WIN_CYCLES;
    wire [4:0] N_BURSTS;
    wire [3:0] WIN;
    wire [79:0] CNT_FLAT;
    ctw_snn_ctrl_144 dut(
        .CLK(CLK),.RST_N(RST_N),.SCLK(SCLK),.SDI(SDI),.CS_N(CS_N),.SDO(SDO),
        .PRE_SPIKE(PRE_SPIKE),.POST_L4_SPIKE(POST_L4_SPIKE),
        .TEACHER_MASK(TEACHER_MASK),.LEARN_EN(LEARN_EN),.PRESET_GRP(PRESET_GRP),
        .W_RST(W_RST),.W_INIT(W_INIT),.PULSE_W(PULSE_W),.STAGGER_CYC(STAGGER_CYC),
        .WIN_CYCLES(WIN_CYCLES),.N_BURSTS(N_BURSTS),.BUSY(BUSY),.DONE(DONE),.WIN(WIN),
        .VALID(VALID),.TIE(TIE),.OVERFLOW(OVERFLOW),.CNT_FLAT(CNT_FLAT),
        .ACCUM_MODE(ACCUM_MODE)
    );
    always #10 CLK=~CLK;

    localparam [7:0] CMD_LOAD_MASK=8'h01, CMD_CFG=8'h02,
                     CMD_START_FRAME=8'h03, CMD_READ_RESULT=8'h04, CMD_SET_BURSTS=8'h05,
                     CMD_CLR_CNT=8'h06;
    integer errors=0, passed=0, baseline, max_parallel=0;
    integer reset_strobes=0, init_strobes=0;
    reg [2:0] last_reset=0,last_init=0;
    reg [7:0] ignored, status_rx;
    reg [7:0] counts_rx[0:9];
    reg [7:0] expected[0:9];
    integer i;
    reg [143:0] sparse_mask;
    // A 100 ns half period = 5 MHz SCLK. Deliberately off-phase from CLK.
    task spi_begin;
        begin
            SCLK=0; CS_N=1; #107; CS_N=0; #103;
        end
    endtask
    task spi_byte;
        input [7:0] data;
        output [7:0] received;
        integer b;
        begin
            received=0;
            for(b=7;b>=0;b=b-1) begin
                SDI=data[b]; #100; received[b]=SDO; SCLK=1;
                #99; check(SDO===received[b],"SDO changed during Mode-0 high phase");
                #1; SCLK=0;
            end
        end
    endtask
    task spi_end;
        begin #107; CS_N=1; SDI=0; #103; end
    endtask
    task load_mask;
        input [143:0] data;
        integer b;
        begin
            spi_begin; spi_byte(CMD_LOAD_MASK,ignored);
            for(b=17;b>=0;b=b-1) spi_byte(data[b*8+:8],ignored);
            spi_end;
        end
    endtask
    task cfg;
        input [9:0] teacher;
        input [7:0] ctrl;
        input [7:0] width,stagger;
        input [15:0] win_cycles;
        begin
            spi_begin; spi_byte(CMD_CFG,ignored);
            spi_byte({6'b0,teacher[9:8]},ignored); spi_byte(teacher[7:0],ignored);
            spi_byte(ctrl,ignored); spi_byte(width,ignored);
            spi_byte(stagger,ignored); spi_byte(win_cycles[15:8],ignored);
            spi_byte(win_cycles[7:0],ignored); spi_end;
        end
    endtask
    task set_bursts;
        input [7:0] value;
        begin spi_begin; spi_byte(CMD_SET_BURSTS,ignored);
              spi_byte(value,ignored); spi_end; end
    endtask
    task start_frame;
        begin
            spi_begin; spi_byte(CMD_START_FRAME,ignored); spi_end;
            check(BUSY===1'b1 && DONE===1'b0,"START must assert BUSY and clear DONE");
        end
    endtask
    task clear_counters;
        begin
            spi_begin; spi_byte(CMD_CLR_CNT,ignored); spi_end;
        end
    endtask
    task read_result;
        integer b;
        begin
            spi_begin; spi_byte(CMD_READ_RESULT,ignored);
            spi_byte(8'h00,status_rx);
            for(b=0;b<10;b=b+1) spi_byte(8'h00,counts_rx[b]);
            spi_end;
        end
    endtask
    task check;
        input condition;
        input [8*120-1:0] message;
        begin
            if (condition !== 1'b1) begin
                errors=errors+1; $display("  ERROR @%0t: %0s",$time,message);
            end
        end
    endtask
    task report;
        input integer id;
        input [8*100-1:0] name;
        begin
            if(errors==baseline) begin passed=passed+1; $display("PASS (%0d) %0s",id,name); end
            else $display("FAIL (%0d) %0s (%0d errors)",id,name,errors-baseline);
        end
    endtask
    task wait_done;
        integer clocks;
        begin
            clocks=0;
            while(DONE!==1'b1 && clocks<130000) begin @(negedge CLK); clocks=clocks+1; end
            check(DONE===1'b1 && BUSY===1'b0,"DONE timeout or BUSY stuck");
        end
    endtask
    task pulse;
        input [9:0] channels;
        begin
            // Asynchronous relative to CLK. Width 100 ns, low gap 67 ns.
            #7; POST_L4_SPIKE=channels; #100; POST_L4_SPIKE=0; #60;
        end
    endtask
    task clear_expected;
        integer b;
        begin for(b=0;b<10;b=b+1) expected[b]=0; end
    endtask
    task check_result;
        input [7:0] want;
        integer b;
        begin
            wait_done; read_result;
            if(status_rx!==want) $display("  status actual=%h expected=%h",status_rx,want);
            check(status_rx===want,"SPI result status mismatch");
            check({VALID,TIE,OVERFLOW,1'b0,WIN}===want,"Parallel result status mismatch");
            for(b=0;b<10;b=b+1) begin
                if(counts_rx[b]!==expected[b])
                    $display("  count[%0d] actual=%0d expected=%0d",b,counts_rx[b],expected[b]);
                check(counts_rx[b]===expected[b],"SPI count mismatch");
                check(CNT_FLAT[b*8+:8]===expected[b],"Parallel count mismatch");
            end
        end
    endtask

    function integer popcount;
        input [143:0] data;
        integer b;
        begin popcount=0; for(b=0;b<144;b=b+1) if(data[b]===1'b1) popcount=popcount+1; end
    endfunction

    // Independent global invariant checked at every settled PRE transition,
    // and also once per core clock. X/Z is prohibited after reset.
    integer instant_count;
    always @(PRE_SPIKE) begin
        #0.001;
        if(RST_N) begin
            instant_count=popcount(PRE_SPIKE);
            if(instant_count>max_parallel) max_parallel=instant_count;
            check((^PRE_SPIKE)!==1'bx && instant_count<=9,"PRE transition violates <=9 / known bits");
        end
    end
    always @(negedge CLK) if(RST_N) begin
        check((^PRE_SPIKE)!==1'bx && popcount(PRE_SPIKE)<=9,"PRE clock sample violates <=9 / known bits");
        if(W_RST!=0) begin reset_strobes=reset_strobes+1; last_reset=W_RST; end
        if(W_INIT!=0) begin init_strobes=init_strobes+1; last_init=W_INIT; end
        check(!(W_RST!=0 && W_INIT!=0),"Reset and init simultaneously active");
        if(W_RST!=0 || W_INIT!=0) check(BUSY && PRE_SPIKE==0,"Preset must hold BUSY and suppress PRE");
    end

    // Check exact patch membership, width, spacing, gaps and all 144 bits
    // independent of DUT scheduler. Track every core cycle after BUSY rises.
    reg watch_pre=0, seen_start=0;
    reg [143:0] watch_mask=0;
    integer watch_width=1,watch_slot=1,watch_bursts=1, tick=0, group_id, pixel, patch_id;
    integer slot_starts=0;
    reg [143:0] want_pre;
    always @(negedge CLK) begin
        if(!watch_pre) begin seen_start=0; tick=0; end
        else if(BUSY) begin
            if(!seen_start) begin seen_start=1; tick=0; end
            want_pre=0;
            group_id=(tick/watch_slot)%16;
            if(tick/watch_slot<16*watch_bursts && tick%watch_slot==0) slot_starts=slot_starts+1;
            if(tick/watch_slot<16*watch_bursts && tick%watch_slot<watch_width)
                for(pixel=0;pixel<144;pixel=pixel+1) begin
                    patch_id=((pixel/12)/3)*4+((pixel%12)/3);
                    if(patch_id==group_id) want_pre[pixel]=watch_mask[pixel];
                end
            check(PRE_SPIKE===want_pre,"Incorrect patch order/mask/width/spacing");
            tick=tick+1;
        end else if(seen_start) check(PRE_SPIKE===144'b0,"PRE not idle after frame");
    end

    initial begin
        #97; RST_N=1; #123;
        check(PULSE_W==1 && STAGGER_CYC==1 && WIN_CYCLES==1024 && N_BURSTS==16,"Reset defaults");
        check(!BUSY && !DONE && ACCUM_MODE===1'b0,"Reset status and ACCUM_MODE");

        // (1) ALL-144, default 1-clock slots, then 3-clock pulses with
        // requested stagger=1 (must stretch slot to 3), plus sparse mask.
        baseline=errors;
        set_bursts(1); check(N_BURSTS==1,"Legacy single burst mode");
        load_mask({144{1'b1}});
        watch_pre=1; watch_mask={144{1'b1}}; watch_width=1; watch_slot=1;
        start_frame; wait_done; watch_pre=0; #40;
        check(max_parallel==9 && tick==0,"All-1 peak or monitor reset failed");
        cfg(0,0,3,1,128);
        watch_pre=1; watch_width=3; watch_slot=3;
        start_frame; wait_done; watch_pre=0; #40;
        // Deliberately asymmetric bits verify byte order and row-major patches.
        sparse_mask=144'b0;
        sparse_mask[0]=1; sparse_mask[11]=1; sparse_mask[36]=1;
        sparse_mask[78]=1; sparse_mask[143]=1;
        load_mask(sparse_mask);
        // Partial LOAD must not change the active mask.
        spi_begin; spi_byte(CMD_LOAD_MASK,ignored); spi_byte(8'hff,ignored); spi_end;
        cfg(0,0,2,4,0); // zero window must be clamped to fit all patches
        watch_pre=1; watch_mask=sparse_mask; watch_width=2; watch_slot=4;
        start_frame; wait_done; watch_pre=0; #40;
        check(max_parallel==9,"Peak PRE active count should be exactly 9");
        $display("  peak PRE concurrency=%0d (all-144, 1/3-clock widths, sparse mask)",max_parallel);
        report(1,"Stagger, patch mapping, strict <=9 and atomic mask");

        // (2) Every analog channel has one 100 ns pulse, channel 7 gets
        // four more. All five-clock pulses count once.
        baseline=errors; clear_expected; cfg(0,0,1,1,1024);
        start_frame;
        pulse(10'h3ff);
        for(i=0;i<4;i=i+1) pulse(10'b0010000000);
        for(i=0;i<10;i=i+1) expected[i]=1;
        expected[7]=5;
        // Schedule a rising edge which reaches the edge detector on the
        // last count cycle. Hierarchical timing hook is TB-only.
        wait(dut.window_left==16'd3 && BUSY);
        @(negedge CLK); POST_L4_SPIKE=10'b1000000000;
        #100; POST_L4_SPIKE=0; #60;
        expected[9]=2;
        check_result(8'h87); report(2,"Wide analog spike edge counting and winner 7");

        // (3) Two equal maxima, tie resolved toward lowest index.
        baseline=errors; clear_expected; start_frame;
        repeat(3) pulse(10'b0001000100); // channel 6 and channel 2
        pulse(10'b0000000001); expected[2]=3; expected[6]=3; expected[0]=1;
        check_result(8'hc2); report(3,"Tie, valid, lowest-index winner 2");

        // (4) No events. Also inspect readback during a running long frame.
        baseline=errors; clear_expected; cfg(0,0,1,1,4096); start_frame;
        read_result; check(status_rx===8'h00,"BUSY read status must be invalid");
        for(i=0;i<10;i=i+1) check(counts_rx[i]===0,"BUSY read counts must be zero");
        // Both full transactions end during BUSY and must be ignored.
        cfg(10'h3ff,8'h07,2,3,256);
        check(BUSY && WIN_CYCLES==4096 && TEACHER_MASK==0 && !LEARN_EN,
              "CFG during BUSY changed active settings");
        load_mask(144'b0);
        check(BUSY && dut.mask_in===sparse_mask,"LOAD during BUSY changed mask");
        check_result(8'h00); report(4,"No spikes, no valid/tie; read during BUSY");

        // (5) Configure teacher, learning, preset bank and verify strobes.
        // Group 2 init, then group 3 reset, then group 3 configured for run.
        baseline=errors; clear_expected;
        cfg(10'h281,8'h15,1,1,4096); // init, grp=2, learn=1
        check(TEACHER_MASK===10'h281 && LEARN_EN && PRESET_GRP==2,"CFG init outputs");
        check(BUSY && W_INIT==3'b010,"Layer-2 init active after CFG");
        wait(!BUSY); @(negedge CLK); #1;
        check(init_strobes==64 && last_init==3'b010 && W_INIT==0,
              "W_INIT exactly 64 cycles");
        cfg(10'h281,8'h0f,1,1,4096); // reset, grp=3, learn=1
        check(BUSY && W_RST==3'b100,"Layer-3 reset active after CFG");
        wait(!BUSY); @(negedge CLK); #1;
        check(reset_strobes==64 && last_reset==3'b100 && W_RST==0,
              "W_RST exactly 64 cycles");
        check(TEACHER_MASK===10'h281 && LEARN_EN && PRESET_GRP==3,"CFG reset outputs");
        cfg(0,8'h1f,1,1,128); // invalid: simultaneous init/reset; no commit
        check(TEACHER_MASK===10'h281 && LEARN_EN && PRESET_GRP==3 &&
              WIN_CYCLES==4096 && reset_strobes==64 && init_strobes==64,"Invalid CFG atomic rejection");
        start_frame;
        repeat(254) pulse(10'b0000001000);
        #100;
        check(CNT_FLAT[3*8+:8]===8'd254 && !OVERFLOW,"Pre-saturation 254");
        pulse(10'b0000001000); #100;
        check(CNT_FLAT[3*8+:8]===8'd255 && OVERFLOW,"Overflow asserted at 255");
        repeat(5) pulse(10'b0000001000);
        expected[3]=255;
        check_result(8'ha3);
        check(TEACHER_MASK===10'h281 && LEARN_EN && PRESET_GRP==3,"CFG retained through frame");
        $display("  preset widths: W_INIT=%0d CLK, W_RST=%0d CLK",init_strobes,reset_strobes);
        report(5,"255 saturation, overflow, teacher/learn/preset 64 CLK");

        // (6) 16 bursts, 256 exact row-major slots, 768 active CLK ticks.
        baseline=errors; clear_expected;
        set_bursts(16); check(N_BURSTS==16,"N_BURSTS programmed");
        set_bursts(0); check(N_BURSTS==16,"reject zero");
        set_bursts(32); check(N_BURSTS==16,"reject reserved bits");
        load_mask({144{1'b1}}); cfg(0,0,3,3,1024);
        watch_mask={144{1'b1}}; watch_width=3; watch_slot=3;
        watch_bursts=16; slot_starts=0; watch_pre=1;
        start_frame;
        // Once per burst, avoid boundary and synchronizer latency.
        // A relative 960ns period aligns with 16 * 3 * 20ns.
        for(i=0;i<16;i=i+1) begin
            pulse(10'b0000100000); #793;
            check(CNT_FLAT[5*8+:8]===i+1,"counter must accumulate across bursts");
        end
        wait_done; check(slot_starts==256,"expected exactly 256 slot starts");
        watch_pre=0; #40;
        expected[5]=16; check_result(8'h85);
        $display("  multi-burst slots=%0d, peak PRE=%0d, CNT5=%0d",slot_starts,max_parallel,counts_rx[5]);
        // Check arithmetic at maximum without running 2.53 ms of waveform.
        set_bursts(31); cfg(0,0,255,255,0);
        check(dut.effective_window==17'd126483,"17-bit minimum window overflow");
        set_bursts(16);
        report(6,"16 bursts / 256 slots, accumulated counts, config bounds");
        // (7) Retain saturation and counts across two successive sub-frames.
        baseline=errors; clear_expected;
        cfg(0,8'h20,3,3,4096);
        check(ACCUM_MODE===1'b1,"CFG enables ACCUM_MODE");
        cfg(0,8'h40,1,1,128);
        check(ACCUM_MODE===1'b1 && WIN_CYCLES==4096,"Reserved CFG bit rejected");
        clear_counters;
        start_frame;
        repeat(255) pulse(10'h004);
        pulse(10'h040);
        expected[2]=255; expected[6]=1;
        check_result(8'ha2);
        load_mask(sparse_mask);
        start_frame;
        check(CNT_FLAT[2*8+:8]===8'd255 && OVERFLOW,
              "Accumulating START retains saturated count and overflow");
        clear_counters;
        check(BUSY && CNT_FLAT[2*8+:8]===8'd255 && OVERFLOW,
              "CLR_CNT while BUSY must be ignored");
        repeat(2) pulse(10'h040);
        check(CNT_FLAT[6*8+:8]===8'd3,"Counts add across sub-frames");
        repeat(252) pulse(10'h040);
        expected[6]=255;
        check_result(8'he2);
        spi_begin; spi_byte(CMD_CLR_CNT,ignored); spi_byte(8'h00,ignored); spi_end;
        check(DONE && TIE && OVERFLOW && CNT_FLAT[6*8+:8]===8'd255,
              "CLR_CNT rejects payload");
        clear_counters;
        check(ACCUM_MODE && !BUSY && CNT_FLAT===80'b0 &&
              {DONE,VALID,TIE,WIN,OVERFLOW}===8'b0,
              "Idle CLR_CNT clears counters and every result flag");
        read_result;
        check(status_rx===8'b0,"CLR_CNT invalidates SPI status");
        for(i=0;i<10;i=i+1) check(counts_rx[i]===8'b0,"CLR_CNT clears SPI counts");
        report(7,"ACCUM_MODE, overflow retention and idle-only CLR_CNT");

        // (8) Turning accumulation off makes START reset the counts again.
        baseline=errors; clear_expected;
        start_frame;
        repeat(255) pulse(10'h008);
        expected[3]=255;
        check_result(8'ha3);
        cfg(0,8'h00,3,3,1024);
        check(ACCUM_MODE===1'b0,"CFG disables ACCUM_MODE");
        start_frame;
        check(CNT_FLAT===80'b0 && OVERFLOW===1'b0,
              "Legacy START clears counts and overflow");
        clear_expected;
        pulse(10'h002); expected[1]=1;
        check_result(8'h81);
        report(8,"ACCUM_MODE=0 preserves V0.3 clear-on-START");

        $display("SUMMARY: %0d/8 PASS, %0d errors",passed,errors);
        if(errors==0 && passed==8) $display("ALL TESTS PASS");
        else $display("REGRESSION FAIL");
`ifdef __ICARUS__
        if(errors!=0 || passed!=8) $finish_and_return(1);
        else $finish_and_return(0);
`else
        $finish;
`endif
    end
    // Optional waveform: vvp simv +vcd
    initial if ($test$plusargs("vcd")) begin
        $dumpfile("ctw_snn_ctrl_144.vcd");
        $dumpvars(0,tb_ctw_snn_ctrl_144);
    end
    initial begin
        #6000000;
        $display("FAIL: global watchdog timeout");
`ifdef __ICARUS__
        $finish_and_return(1);
`else
        $finish;
`endif
    end
endmodule
