`timescale 1ns/1ps

module control_unit(
    input [6:0] opcode,
    input [2:0] funct3,
    input [6:0] funct7,
    output reg RegWrite, ALUSrc, MemRead, MemWrite, MemToReg, Branch,
    output reg [1:0] ALUOp
);
    always @(*) begin
        {RegWrite, ALUSrc, MemRead, MemWrite, MemToReg, Branch, ALUOp} = 8'b0;
        case(opcode)
            7'h33: if ((funct7 == 0 && (funct3 == 0 || funct3 == 6 || funct3 == 7)) ||
                       (funct7 == 7'h20 && funct3 == 0))
                {RegWrite, ALUOp} = 3'b1_10; // R-type
            7'h13: if (funct3 == 0)
                {RegWrite, ALUSrc, ALUOp} = 4'b1_1_00; // I-type
            7'h03: if (funct3 == 2)
                {RegWrite, ALUSrc, MemRead, MemToReg} = 4'b1_1_1_1; // LW
            7'h23: if (funct3 == 2)
                {ALUSrc, MemWrite} = 2'b1_1; // SW
            7'h63: if (funct3 == 0)
                {Branch, ALUOp} = 3'b1_01; // BEQ
        endcase
    end
endmodule
