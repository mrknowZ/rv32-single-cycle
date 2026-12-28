`timescale 1ns/1ps

module isa_tb #(parameter VARIANT = 0);
    reg clk = 0, reset = 1;
    always #5 clk = !clk;

    reg [31:0] rom [0:1023], ram [0:1023];
    wire [31:0] imem_addr, dmem_addr, dmem_wdata;
    wire [3:0] dmem_wstrb;
    wire [31:0] imem_rdata = rom[imem_addr[11:2]];
    wire [31:0] dmem_rdata = ram[dmem_addr[11:2]];
    wire retire_valid, trap;
    wire [31:0] retire_pc, retire_insn, retire_data;
    wire [4:0] retire_rd;
    wire [3:0] trap_cause;
    rv32_core #(.VARIANT(VARIANT)) dut (.*);

    integer i, lane, cycles;
    initial begin
        for (i = 0; i < 1024; i = i + 1) begin
            rom[i] = 0;
            ram[i] = 0;
        end
        $readmemh("program.mem", rom);
        repeat (2) @(negedge clk);
        reset = 0;
        for (cycles = 0; cycles < 10000; cycles = cycles + 1) begin
            // Sample pre-NBA values. Memory writes may precede retirement by a cycle.
            @(posedge clk);
            if ((^{retire_valid, trap, dmem_wstrb}) === 1'bx)
                $fatal(1, "Unknown control at cycle %0d", cycles);
            if (|dmem_wstrb) begin
                if (dmem_addr >= 4096 || (^dmem_addr) === 1'bx)
                    $fatal(1, "Invalid store address %h", dmem_addr);
                for (lane = 0; lane < 4; lane = lane + 1)
                    if (dmem_wstrb[lane]) begin
                        ram[dmem_addr[11:2]][lane*8 +: 8] <= dmem_wdata[lane*8 +: 8];
                        $display("S %h %h", {dmem_addr[31:2], lane[1:0]}, dmem_wdata[lane*8 +: 8]);
                    end
            end
            if (retire_valid) begin
                $display("C %0d", cycles + 1);
                $display("R %h %h %h %h", retire_pc, retire_insn, retire_rd,
                         retire_rd == 0 ? 32'b0 : retire_data);
            end
            if (trap) begin
                if (retire_valid) $fatal(1, "Trapping instruction retired");
                $display("T %h %h %h", retire_pc, retire_insn, trap_cause);
                $finish;
            end
        end
        $fatal(1, "Timeout at fetch PC %h", imem_addr);
    end
endmodule
