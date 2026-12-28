module RISC_V_TOP(
    input clk,
    input reset
);
    // Internal Wires for Interconnection [cite: 35]
    wire [31:0] pc_out, pc_next, pc_plus4, pc_branch, instruction, imm_ext;
    wire [31:0] reg_data1, reg_data2, write_back_data, alu_result, alu_operand2, mem_read_data;
    wire reg_write, alu_src, mem_to_reg, mem_read, mem_write, branch, zero, branch_sel;
    wire [1:0] alu_op;
    reg [3:0] alu_control_signal;

    // --- 1. Instruction Fetch (IF) --- [cite: 42, 43]
    // Instantiating your program_counter module to fix hierarchy issue
    program_counter pc_inst (
        .clk(clk),
        .reset(reset),
        .PC_In(pc_next),
        .PC_Out(pc_out)
    );

    assign pc_plus4 = pc_out + 4; // PC increments by 4 [cite: 38]

    // Updating port names to match your instruction_memory.v
    instruction_memory inst_mem (
        .read_address(pc_out), 
        .instruction_out(instruction)
    );

    // --- 2. Instruction Decode (ID) --- [cite: 44, 45, 47]
    control_unit ctrl (
        .opcode(instruction[6:0]), 
        .RegWrite(reg_write), 
        .ALUSrc(alu_src), 
        .MemRead(mem_read), 
        .MemWrite(mem_write), 
        .MemToReg(mem_to_reg), 
        .Branch(branch), 
        .ALUOp(alu_op)
    );

    register_file reg_f (
        .clk(clk), 
        .reg_write(reg_write), 
        .rs1(instruction[19:15]), 
        .rs2(instruction[24:20]), 
        .rd(instruction[11:7]), 
        .write_data(write_back_data), 
        .read_data1(reg_data1), 
        .read_data2(reg_data2)
    );

    imm_gen ig (
        .inst(instruction), 
        .imm(imm_ext)
    );

    // --- 3. Execute (EX) --- [cite: 46, 56-62]
    // ALU Control Logic
    always @(*) begin
        case(alu_op)
            2'b00: alu_control_signal = 4'b0010; // Load/Store/ADDI (Add)
            2'b01: alu_control_signal = 4'b0110; // BEQ (Sub)
            2'b10: begin // R-type
                case(instruction[14:12]) // funct3
                    3'b000: alu_control_signal = (instruction[30]) ? 4'b0110 : 4'b0010; // SUB/ADD
                    3'b111: alu_control_signal = 4'b0000; // AND
                    3'b110: alu_control_signal = 4'b0001; // OR
                    default: alu_control_signal = 4'b0010;
                endcase
            end
            default: alu_control_signal = 4'b0010;
        endcase
    end

    assign alu_operand2 = (alu_src) ? imm_ext : reg_data2;
    
    ALU alu_unit (
        .A(reg_data1), 
        .B(alu_operand2), 
        .ALU_Control(alu_control_signal), 
        .ALU_Result(alu_result), 
        .zero(zero)
    );

    // Branch Decision [cite: 31, 39]
    assign branch_sel = branch & zero;
    assign pc_branch = pc_out + imm_ext;
    assign pc_next = (branch_sel) ? pc_branch : pc_plus4;

    // --- 4. Memory & Write Back --- [cite: 48, 63-65]
    data_memory d_mem (
        .clk(clk), 
        .MemWrite(mem_write), 
        .MemRead(mem_read), 
        .address(alu_result), 
        .write_data(reg_data2), 
        .read_data(mem_read_data)
    );

    assign write_back_data = (mem_to_reg) ? mem_read_data : alu_result;

endmodule