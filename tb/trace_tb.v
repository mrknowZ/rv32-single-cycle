`timescale 1ns/1ps

module trace_tb();

    // Inputs to the Top Module
    reg clk;
    reg reset;

    // Instantiate the Unit Under Test (UUT)
    RISC_V_TOP uut (
        .clk(clk),
        .reset(reset)
    );

    // 1. Clock Generation: 100MHz (10ns period)
    always #5 clk = ~clk;

    initial begin
        // 2. Initialize Inputs
        clk = 0;
        reset = 1;

        // 3. Apply Reset
        // Hold reset for 2 clock cycles to ensure PC starts at 0
        #20;
        reset = 0;

        // 4. Run Simulation
        // Observe 20 cycles
        #200;

        // 5. End Simulation
        $finish;
    end

    integer trace_file;
    initial begin
        if ($test$plusargs("waves")) begin
            $dumpfile("build/core.vcd");
            $dumpvars(0, trace_tb);
            trace_file = $fopen("build/trace.csv", "w");
            if (!trace_file) $fatal(1, "Cannot open trace file");
            $fdisplay(trace_file, "ns,pc,word,alu,next_pc,zero,branch_sel,load,store,write,rd,data");
        end
    end

    // Sample the retiring instruction before nonblocking state updates.
    always @(posedge clk) if (!reset) begin
        $display("t=%0d ns | PC=%h | Inst=%h | ALU=%h | Next=%h",
                 $time, uut.pc_out, uut.instruction, uut.alu_result, uut.pc_next);
        if ($test$plusargs("waves"))
            $fdisplay(trace_file, "%0d,%h,%h,%h,%h,%b,%b,%b,%b,%b,%0d,%h",
                      $time, uut.pc_out, uut.instruction, uut.alu_result, uut.pc_next,
                      uut.zero, uut.branch_sel, uut.d_mem.MemRead, uut.d_mem.MemWrite,
                      uut.reg_f.reg_write && (uut.reg_f.rd != 0), uut.reg_f.rd,
                      uut.write_back_data);
    end
endmodule
