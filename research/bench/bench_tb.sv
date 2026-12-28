`timescale 1ns/1ps
module bench_tb #(parameter VARIANT = 0);
    reg clk = 0;
    reg reset = 1;
    // A common 10 MHz stimulus for optional switching-activity captures.
    always #50 clk = ~clk;

    reg [31:0] imem [0:255];
    reg [31:0] dmem [0:255];
    wire [31:0] imem_addr, dmem_addr, dmem_wdata;
    wire [3:0] dmem_wstrb;
    wire [31:0] imem_rdata = imem[imem_addr[9:2]];
    wire [31:0] dmem_rdata = dmem[dmem_addr[9:2]];
    wire retire_valid, trap;
    wire [31:0] retire_pc, retire_insn, retire_data;
    wire [4:0] retire_rd;
    wire [3:0] trap_cause;

    rv32_core #(.VARIANT(VARIANT)) dut (.*);

    // Run the FPGA wrapper in lockstep. Initialize through its loader
    // pins rather than writing its internal arrays from the testbench.
    reg load = 1, data_bank = 0;
    reg [7:0] word_addr = 0;
    wire [31:0] word_in = data_bank ? dmem[word_addr] : imem[word_addr];
    wire [31:0] result;
    wire done;
    wire [3:0] cause;
    system_top #(.VARIANT(VARIANT)) harness (.*);
    reg [31:0] last_result = 0;
    integer index;
    initial begin
        $readmemh("program.hex", imem);
        $readmemh("input.hex", dmem);
        for (index=0; index<512; index=index+1) begin
            data_bank = index[8];
            word_addr = index[7:0];
            @(negedge clk);
        end
        for (index=0; index<256; index=index+1)
            if (harness.data[index] !== dmem[index] || harness.code[index] !== imem[index])
                $fatal(1, "loader mismatch at word %d", index);
        if ($test$plusargs("activity")) begin
            $dumpfile("active.vcd");
            $dumpvars(0, harness);
        end
        load = 0;
        reset = 0;
    end

    integer cycle = 0;
    integer lane;
    integer stalls = 0, redirects = 0;
    // Count the rising edge that commits each instruction. An EBREAK
    // stops the run but does not contribute a retired instruction.
    always @(posedge clk) if (!reset) begin
        cycle = cycle + 1;
        // A redirect squashes ID, even if the wrong-path operand would stall.
        if (VARIANT != 0 && dut.ex_valid && dut.redirect && !dut.x_fault)
            redirects = redirects + 1;
        else if (VARIANT != 0 && dut.stall && !dut.x_fault)
            stalls = stalls + 1;
        if (cycle > 20000) $fatal(1, "timeout");
        if (imem_addr[31:10] != 0 || imem_addr[1:0] != 0)
            $fatal(1, "bad instruction fetch %h", imem_addr);
        if ((^dmem_wstrb === 1'bx) || (^retire_valid === 1'bx) || (^trap === 1'bx))
            $fatal(1, "unknown control output on cycle %d", cycle);
        if (done !== 0 || result !== last_result || harness.valid !== retire_valid ||
            harness.trap !== trap || harness.pc !== imem_addr || harness.we !== dmem_wstrb)
            $fatal(1, "wrapper timing mismatch on cycle %d", cycle);
        if (retire_valid && (harness.rd !== retire_rd ||
                            (retire_rd != 0 && harness.wb !== retire_data)))
            $fatal(1, "wrapper writeback mismatch on cycle %d", cycle);
        if (retire_valid && retire_rd != 0) last_result = retire_data;
        if (dmem_wstrb != 0) begin
            if (dmem_addr[31:10] !== 0) $fatal(1, "out-of-range store");
            for (lane=0; lane<4; lane=lane+1)
                if (dmem_wstrb[lane])
                    dmem[dmem_addr[9:2]][8*lane +: 8] <= dmem_wdata[8*lane +: 8];
        end
        if (retire_valid)
            $display("R %0d %08h %08h %02h %08h", cycle, retire_pc, retire_insn,
                     retire_rd, retire_rd == 0 ? 32'b0 : retire_data);
        if (trap) begin
            if (retire_valid || trap_cause !== 4'd3 || dmem_wstrb != 0)
                $fatal(1, "unexpected trap behavior at PC %h cause %h", retire_pc, trap_cause);
            #1; // Wait for registered wrapper outputs.
            if (done !== 1 || cause !== 3 || result !== last_result)
                $fatal(1, "wrong terminal outputs");
            for (index=0; index<256; index=index+1)
                if (harness.data[index] !== dmem[index])
                    $fatal(1, "wrapper RAM mismatch at word %d", index);
            $display("END %08h %0d %0d %0d", retire_pc, cycle, stalls, redirects);
            $writememh("output.hex", dmem);
            $finish;
        end
    end
endmodule
