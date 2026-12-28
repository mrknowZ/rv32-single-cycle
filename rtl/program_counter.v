`timescale 1ns/1ps

module program_counter (
    input clk,
    input reset,
    input [31:0] PC_In,
    output reg [31:0] PC_Out
);
    always @(posedge clk or posedge reset) begin
        if (reset)
            PC_Out <= 32'b0;
        else
            PC_Out <= PC_In;
    end
endmodule
