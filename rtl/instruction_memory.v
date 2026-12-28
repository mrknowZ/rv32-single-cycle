`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 02/15/2026 02:57:14 PM
// Design Name: 
// Module Name: instruction_memory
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

module instruction_memory(
    input [31:0] read_address,
    output [31:0] instruction_out
);
    reg [31:0] mem [0:1023]; 

    initial begin
        $readmemh("instructions.mem", mem); 
    end

    // Use bits [31:2] to convert byte address to word index [cite: 38]
    assign instruction_out = mem[read_address[31:2]]; 
endmodule