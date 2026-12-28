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

    // 6. Monitor key signals in the Tcl Console for debugging
    initial begin
        $monitor("Time=%0t | PC=%h | Inst=%h | ALU_Res=%h | Zero=%b",
                 $time, uut.pc_out, uut.instruction, uut.alu_result, uut.zero);
    end

endmodule
