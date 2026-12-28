`timescale 1ns/1ps
module core_tb;
    reg clk = 0;
    reg reset = 0;
    RISC_V_TOP dut(.clk(clk), .reset(reset));
    always #5 clk = ~clk;

    task automatic check(input logic [31:0] actual, expected, input string label);
        if (actual !== expected)
            $fatal(1, "%s: expected %h, got %h", label, expected, actual);
    endtask

    task automatic step(input logic [31:0] next_pc);
        @(negedge clk);
        check(dut.pc_out, next_pc, "PC");
    endtask

    initial begin
        #1 reset = 1;
        step(0);
        check(dut.reg_f.registers[2], 0, "reset inhibits register writes");
        reset = 0;
        step(4);
        check(dut.reg_f.registers[2], 5, "ADDI");
        step(8);
        step(12);
        check(dut.reg_f.registers[1], 15, "ADD");
        step(16);
        check(dut.d_mem.d_mem[1], 15, "SW");
        step(20);
        check(dut.reg_f.registers[4], 15, "LW");
        step(28);
        step(32);
        check(dut.reg_f.registers[5], 0, "skipped write");
        check(dut.reg_f.registers[6], 5, "SUB");
        step(36);
        check(dut.reg_f.registers[7], 0, "AND");
        step(40);
        check(dut.reg_f.registers[8], 15, "OR");
        step(44);
        check(dut.reg_f.registers[9], 32'hffffffff, "negative ADDI");
        step(48);
        step(52);
        check(dut.reg_f.registers[0], 0, "x0");
        step(52);
        $display("PASS: program, writeback and branch paths");

        // Replace the ROM while reset is held. RAM and registers persist.
        reset = 1;
        dut.inst_mem.mem[0] = 32'h00002223; // sw x0,4(x0)
        step(0);
        check(dut.d_mem.d_mem[1], 15, "reset inhibits stores");
        dut.inst_mem.mem[0] = 32'h000022a3; // misaligned sw x0,5(x0)
        dut.inst_mem.mem[1] = 32'h00502103; // misaligned lw x2,5(x0)
        dut.inst_mem.mem[2] = 32'hfe04aea3; // sw x0,-3(x9) -> 0xfffffffc
        dut.d_mem.d_mem[1023] = 42;
        dut.inst_mem.mem[3] = 32'h00314133; // unsupported XOR
        dut.inst_mem.mem[4] = 32'h02310133; // unsupported MUL
        dut.inst_mem.mem[5] = 32'h00000223; // unsupported SB
        dut.inst_mem.mem[6] = 32'h00001463; // unsupported BNE
        dut.inst_mem.mem[7] = 32'hfe000ee3; // beq x0,x0,-4
        reset = 0;
        step(4);
        check(dut.d_mem.d_mem[1], 15, "misaligned store");
        step(8);
        check(dut.reg_f.registers[2], 5, "misaligned load");
        step(12);
        check(dut.d_mem.d_mem[1023], 42, "out-of-range store");
        step(16);
        check(dut.reg_f.registers[2], 5, "XOR suppressed");
        step(20);
        check(dut.reg_f.registers[2], 5, "MUL suppressed");
        step(24);
        check(dut.d_mem.d_mem[1], 15, "SB suppressed");
        step(28);
        step(24);
        $display("PASS: reset, invalid accesses, unsupported encodings and backward branch");
        $finish;
    end
endmodule
