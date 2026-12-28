module ALU(
    input [31:0] A, B,
    input [3:0] ALU_Control,
    output reg [31:0] ALU_Result,
    output zero
);
    always @(*) begin
        case(ALU_Control)
            4'b0000: ALU_Result = A & B; // AND [cite: 60]
            4'b0001: ALU_Result = A | B; // OR [cite: 61]
            4'b0010: ALU_Result = A + B; // ADD [cite: 58]
            4'b0110: ALU_Result = A - B; // SUB [cite: 59]
            default: ALU_Result = 32'b0;
        endcase
    end
    assign zero = (ALU_Result == 0); 
endmodule