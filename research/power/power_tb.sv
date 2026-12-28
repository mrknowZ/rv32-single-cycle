`timescale 1ns/1ps
module power_tb;
    reg clk = 0, reset = 1;
    always #50 clk = ~clk;
    reg [31:0] code [0:255], data [0:255];
    wire [31:0] imem_addr, dmem_addr, dmem_wdata;
    wire [31:0] imem_rdata = code[imem_addr[9:2]];
    wire [31:0] dmem_rdata = data[dmem_addr[9:2]];
    wire [3:0] dmem_wstrb, trap_cause;
    wire [31:0] retire_pc, retire_insn, retire_data;
    wire [4:0] retire_rd;
    wire retire_valid, trap;
    rv32_core dut (.*);

    integer lane, cycles = 0, retired = 0, expected;
    initial begin
        $readmemh("program.hex", code);
        $readmemh("input.hex", data);
        if (!$value$plusargs("cycles=%d", expected)) $fatal(1, "Missing length");
        repeat (4) @(negedge clk);
        reset = 0;
        $dumpfile("active.vcd");
        $dumpvars(0, dut);
        repeat (expected) @(negedge clk);
        $dumpflush;
        // At this point the breakpoint is at the retirement port.
        if (trap !== 1 || trap_cause !== 3 || cycles != expected || !retired)
            $fatal(1, "Unexpected end of program");
        $writememh("output.hex", data);
        $display("COMPLETE %0d %0d", cycles, retired);
        $finish;
    end

    always @(posedge clk) if (!reset) begin
        if ((^{trap, retire_valid, dmem_wstrb}) === 1'bx || trap)
            $fatal(1, "Unexpected control trap=%b valid=%b strobes=%b pc=%h",trap,retire_valid,dmem_wstrb,imem_addr);
        cycles = cycles + 1;
        if (retire_valid) retired = retired + 1;
        for (lane = 0; lane < 4; lane = lane + 1)
            if (dmem_wstrb[lane])
                data[dmem_addr[9:2]][lane*8 +: 8] <= dmem_wdata[lane*8 +: 8];
    end
endmodule
