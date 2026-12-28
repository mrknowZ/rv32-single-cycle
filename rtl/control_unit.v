module control_unit(
    input [6:0] opcode,
    output reg RegWrite, ALUSrc, MemRead, MemWrite, MemToReg, Branch,
    output reg [1:0] ALUOp
);
    always @(*) begin
        {RegWrite, ALUSrc, MemRead, MemWrite, MemToReg, Branch, ALUOp} = 8'b0;
        case(opcode)
            7'h33: {RegWrite, ALUOp} = 3'b1_10; // R-type [cite: 19]
            7'h13: {RegWrite, ALUSrc, ALUOp} = 4'b1_1_00; // I-type [cite: 25]
            7'h03: {RegWrite, ALUSrc, MemRead, MemToReg} = 4'b1_1_1_1; // LW [cite: 29]
            7'h23: {ALUSrc, MemWrite} = 2'b1_1; // SW [cite: 30]
            7'h63: {Branch, ALUOp} = 3'b1_01; // BEQ [cite: 32]
        endcase
    end
endmodule