`timescale 1ns/1ps

module ALU(
    input [31:0] A, B,
    input [3:0] ALU_Control,
    output reg [31:0] ALU_Result,
    output zero
);
    always @(*) begin
        case(ALU_Control)
            4'b0000: ALU_Result = A & B; // AND
            4'b0001: ALU_Result = A | B; // OR
            4'b0010: ALU_Result = A + B; // ADD
            4'b0110: ALU_Result = A - B; // SUB
            default: ALU_Result = 32'b0;
        endcase
    end
    assign zero = (ALU_Result == 0);
endmodule
