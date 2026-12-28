`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 02/15/2026 04:00:49 PM
// Design Name: 
// Module Name: RSIC_V_TOP_TB
// Project Name: 
// Target Devices: 
// Tool Versions: 
// Description: 
// 
// Dependencies: 
// 
// Revision:
// Revision 0.01 - File Created
// Additional Comments:
// 
//////////////////////////////////////////////////////////////////////////////////



module RISC_V_TOP_TB();

    // Inputs to the Top Module
    reg clk;
    reg reset;

    // Instantiate the Unit Under Test (UUT)
    RISC_V_TOP uut (
        .clk(clk), 
        .reset(reset)
    );

    // 1. Clock Generation: 100MHz (10ns period) [cite: 36]
    always #5 clk = ~clk;

    initial begin
        // 2. Initialize Inputs
        clk = 0;
        reset = 1;

        // 3. Apply Reset [cite: 38]
        // Hold reset for 2 clock cycles to ensure PC starts at 0
        #20;
        reset = 0;

        // 4. Run Simulation
        // 200ns is enough to see a small program execute in a single-cycle design [cite: 36]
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
