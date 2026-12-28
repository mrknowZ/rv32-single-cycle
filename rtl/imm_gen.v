module imm_gen(
    input [31:0] inst,
    output reg [31:0] imm
);
    always @(*) begin
        case(inst[6:0])
            7'h13: imm = {{20{inst[31]}}, inst[31:20]};           // I-type [cite: 26]
            7'h03: imm = {{20{inst[31]}}, inst[31:20]};           // LW [cite: 29]
            7'h23: imm = {{20{inst[31]}}, inst[31:25], inst[11:7]}; // SW [cite: 30]
            7'h63: imm = {{19{inst[31]}}, inst[31], inst[7], inst[30:25], inst[11:8], 1'b0}; // BEQ [cite: 32]
            default: imm = 32'b0;
        endcase
    end
endmodule