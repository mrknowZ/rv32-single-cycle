`timescale 1ns/1ps
`default_nettype none

// VARIANT selects 0: single cycle, 1: interlocked pipeline,
// 2: MEM and WB forwarding to EX, 3: MEM-only forwarding to EX.
// Harvard memory ports are byte addressed. Both read the containing 32-bit word
// combinationally. Writes use little-endian byte enables on the rising edge.
module rv32_core #(
    parameter integer VARIANT = 0
) (
    input  wire        clk, reset,
    input  wire [31:0] imem_rdata, dmem_rdata,
    output wire [31:0] imem_addr, dmem_addr, dmem_wdata,
    output wire [3:0]  dmem_wstrb,
    output wire        retire_valid,
    output wire [31:0] retire_pc, retire_insn,
    output wire [4:0]  retire_rd,
    output wire [31:0] retire_data,
    output wire        trap,
    output wire [3:0]  trap_cause
);
    localparam PIPE = (VARIANT != 0);
    localparam FWD = (VARIANT == 2);
    localparam SELECTIVE = (VARIANT == 3);
    localparam [6:0] OP_REG = 7'h33, OP_IMM = 7'h13, LOAD = 7'h03,
                     STORE = 7'h23, BRANCH = 7'h63, JALR = 7'h67;

    reg [31:0] regs [0:31];
    reg [31:0] pc;
    reg halted;
    assign imem_addr = pc;

    // IF/ID, ID/EX, EX/MEM and MEM/WB state. In the single-cycle
    // configuration the data paths below bypass these registers.
    reg id_valid, ex_valid, mem_valid, wb_valid;
    reg [31:0] id_pc, ex_pc, mem_pc, wb_pc;
    reg [31:0] id_insn, ex_insn, mem_insn, wb_insn;
    reg [31:0] ex_a, ex_b;
    reg [31:0] mem_result, mem_store, wb_result;
    reg [4:0] mem_rd, wb_rd;
    reg mem_fault, wb_fault;
    reg [3:0] mem_cause, wb_cause;

    wire [31:0] decode = PIPE ? id_insn : imem_rdata;
    wire [6:0] id_op = decode[6:0];
    wire [4:0] rs1 = decode[19:15];
    wire [4:0] rs2 = decode[24:20];
    wire uses_b = id_op == OP_REG || id_op == STORE || id_op == BRANCH;
    wire uses_a = uses_b || id_op == OP_IMM || id_op == LOAD || id_op == JALR;

    // All pipelines expose a same-cycle WB write to the decode read ports.
    wire wb_writes = PIPE && wb_valid && !wb_fault && wb_rd != 0;
    wire [31:0] read_a = wb_writes && rs1 == wb_rd ? wb_result : regs[rs1];
    wire [31:0] read_b = wb_writes && rs2 == wb_rd ? wb_result : regs[rs2];

    wire [31:0] x_pc = PIPE ? ex_pc : pc;
    wire [31:0] x_insn = PIPE ? ex_insn : imem_rdata;
    wire x_valid = PIPE ? ex_valid : !halted;
    wire [4:0] x_rs1 = x_insn[19:15];
    wire [4:0] x_rs2 = x_insn[24:20];
    wire mem_writes = PIPE && mem_valid && !mem_fault && mem_rd != 0;
    wire can_forward = mem_writes && mem_insn[6:0] != LOAD;

    // A newer producer in MEM takes precedence over a matching WB write.
    wire [31:0] a = !PIPE ? read_a :
                    (FWD || SELECTIVE) && can_forward && x_rs1 == mem_rd ? mem_result :
                    FWD && wb_writes && x_rs1 == wb_rd ? wb_result : ex_a;
    wire [31:0] b = !PIPE ? read_b :
                    (FWD || SELECTIVE) && can_forward && x_rs2 == mem_rd ? mem_result :
                    FWD && wb_writes && x_rs2 == wb_rd ? wb_result : ex_b;

    wire [31:0] x_result, target;
    wire [4:0] x_rd;
    wire [3:0] x_cause;
    wire x_fault, redirect;
    rv32_execute execute (
        .pc(x_pc), .insn(x_insn), .a(a), .b(b),
        .result(x_result), .rd(x_rd), .take(redirect), .target(target),
        .fault(x_fault), .cause(x_cause)
    );

    wire dep_ex = ex_valid && x_rd != 0 &&
                  ((uses_a && rs1 == x_rd) || (uses_b && rs2 == x_rd));
    wire dep_mem = mem_writes &&
                   ((uses_a && rs1 == mem_rd) || (uses_b && rs2 == mem_rd));
    // With no WB-to-EX bypass, a producer now in MEM must reach WB
    // before decode can issue. Ignore an older MEM write superseded by
    // EX on the same register. An EX load always holds its consumer.
    wire load_use = dep_ex && ex_insn[6:0] == LOAD;
    wire wait_mem = dep_mem && !(ex_valid && x_rd == mem_rd);
    wire stall = id_valid && (FWD ? load_use :
                              SELECTIVE ? (load_use || wait_mem) :
                              (dep_ex || dep_mem));

    // MEM handles byte lanes. A load's value reaches the forwarding network
    // from WB, never through the combinational memory-to-EX path.
    wire [31:0] m_insn = PIPE ? mem_insn : x_insn;
    wire [31:0] m_result = PIPE ? mem_result : x_result;
    wire [31:0] store_data = PIPE ? mem_store : b;
    wire m_fault = PIPE ? mem_fault : x_fault;
    wire m_valid = PIPE ? mem_valid : x_valid;
    wire [2:0] size = m_insn[14:12];
    wire [4:0] shift = {m_result[1:0], 3'b000};
    wire [31:0] lane = dmem_rdata >> shift;
    reg [31:0] load_data;
    always @* begin
        case (size)
            3'b000: load_data = {{24{lane[7]}}, lane[7:0]};
            3'b001: load_data = {{16{lane[15]}}, lane[15:0]};
            3'b100: load_data = {24'b0, lane[7:0]};
            3'b101: load_data = {16'b0, lane[15:0]};
            default: load_data = dmem_rdata;
        endcase
    end
    wire [31:0] m_data = m_insn[6:0] == LOAD ? load_data : m_result;
    wire [3:0] lanes = size == 0 ? 4'b0001 : size == 1 ? 4'b0011 : 4'b1111;
    assign dmem_addr = m_result;
    assign dmem_wdata = store_data << shift;
    assign dmem_wstrb = !reset && m_valid && !m_fault && m_insn[6:0] == STORE
                       ? lanes << m_result[1:0] : 4'b0000;

    wire commit = !reset && !halted && (PIPE ? wb_valid : x_valid);
    wire fault = PIPE ? wb_fault : x_fault;
    assign retire_valid = commit && !fault;
    assign retire_pc = PIPE ? wb_pc : pc;
    assign retire_insn = PIPE ? wb_insn : x_insn;
    assign retire_rd = retire_valid ? (PIPE ? wb_rd : x_rd) : 0;
    assign retire_data = retire_rd == 0 ? 0 : (PIPE ? wb_result : m_data);
    assign trap = commit && fault;
    assign trap_cause = trap ? (PIPE ? wb_cause : x_cause) : 0;

    integer i;
    always @(posedge clk) begin
        if (reset) begin
            pc <= 0;
            halted <= 0;
            id_valid <= 0;
            ex_valid <= 0;
            mem_valid <= 0;
            wb_valid <= 0;
            for (i = 0; i < 32; i = i + 1)
                regs[i] <= 0;
        end else if (!halted) begin
            if (retire_rd != 0)
                regs[retire_rd] <= retire_data;
            if (trap)
                halted <= 1;
            if (!PIPE) begin
                if (!x_fault)
                    pc <= redirect ? target : pc + 4;
            end else begin
                wb_valid <= mem_valid;
                wb_pc <= mem_pc;
                wb_insn <= mem_insn;
                wb_rd <= mem_rd;
                wb_result <= m_data;
                wb_fault <= mem_fault;
                wb_cause <= mem_cause;

                mem_valid <= ex_valid;
                mem_pc <= ex_pc;
                mem_insn <= ex_insn;
                mem_rd <= x_rd;
                mem_result <= x_result;
                mem_store <= b;
                mem_fault <= x_fault;
                mem_cause <= x_cause;

                // Flush younger instructions on redirect. A fault drains older
                // instructions and suppresses fetch until the trap reaches WB.
                if ((ex_valid && x_fault) || (mem_valid && mem_fault) || trap) begin
                    id_valid <= 0;
                    ex_valid <= 0;
                end else if (ex_valid && redirect) begin
                    pc <= target;
                    id_valid <= 0;
                    ex_valid <= 0;
                end else if (stall) begin
                    ex_valid <= 0;
                end else begin
                    ex_valid <= id_valid;
                    ex_pc <= id_pc;
                    ex_insn <= id_insn;
                    ex_a <= read_a;
                    ex_b <= read_b;
                    id_valid <= 1;
                    id_pc <= pc;
                    id_insn <= imem_rdata;
                    pc <= pc + 4;
                end
            end
        end
    end
endmodule

// Shared combinational RV32I decoder. Faulting instructions transfer control
// to the host via trap, without modifying architectural state.
module rv32_execute (
    input wire [31:0] pc, insn, a, b,
    output reg [31:0] result,
    output reg [4:0] rd,
    output reg take,
    output reg [31:0] target,
    output reg fault,
    output reg [3:0] cause
);
    localparam [6:0] OP_REG = 7'h33, OP_IMM = 7'h13, LOAD = 7'h03,
                     STORE = 7'h23, BRANCH = 7'h63, JALR = 7'h67,
                     JAL = 7'h6f, LUI = 7'h37, AUIPC = 7'h17,
                     MISC_MEM = 7'h0f, SYSTEM = 7'h73;
    wire [6:0] op = insn[6:0];
    wire [2:0] f3 = insn[14:12];
    wire [6:0] f7 = insn[31:25];
    wire [31:0] imm_i = {{20{insn[31]}}, insn[31:20]};
    wire [31:0] imm_s = {{20{insn[31]}}, insn[31:25], insn[11:7]};
    wire [31:0] imm_b = {{19{insn[31]}}, insn[31], insn[7], insn[30:25], insn[11:8], 1'b0};
    wire [31:0] imm_j = {{11{insn[31]}}, insn[31], insn[19:12], insn[20], insn[30:21], 1'b0};
    wire [31:0] imm_u = {insn[31:12], 12'b0};
    wire [31:0] rhs = op == OP_IMM ? imm_i : b;
    wire signed [31:0] signed_a = a;
    wire signed [31:0] signed_rhs = rhs;
    wire [31:0] address = a + (op == STORE ? imm_s : imm_i);
    wire bad_alignment = (f3[1:0] == 2 && |address[1:0]) ||
                         (f3[1:0] == 1 && address[0]);

    always @* begin
        result = 0;
        rd = insn[11:7];
        take = 0;
        target = pc + imm_b;
        cause = 2;  // Illegal instruction unless a more specific cause applies.
        fault = 0;
        case (op)
            LUI: result = imm_u;
            AUIPC: result = pc + imm_u;
            JAL: begin
                result = pc + 4;
                take = 1;
                target = pc + imm_j;
            end
            JALR: begin
                result = pc + 4;
                take = 1;
                target = {address[31:1], 1'b0};
                fault = f3 != 0;
            end
            BRANCH: begin
                rd = 0;
                case (f3)
                    3'b000: take = a == b;
                    3'b001: take = a != b;
                    3'b100: take = signed_a < signed_rhs;
                    3'b101: take = signed_a >= signed_rhs;
                    3'b110: take = a < b;
                    3'b111: take = a >= b;
                    default: fault = 1;
                endcase
            end
            LOAD, STORE: begin
                result = address;
                if (op == STORE)
                    rd = 0;
                if (f3 > 2 && !(op == LOAD && (f3 == 4 || f3 == 5))) begin
                    fault = 1;
                end else if (bad_alignment) begin
                    fault = 1;
                    cause = op == LOAD ? 4 : 6;
                end
            end
            OP_REG, OP_IMM: begin
                case (f3)
                    3'b000: result = op == OP_REG && insn[30] ? a - rhs : a + rhs;
                    3'b001: result = a << rhs[4:0];
                    3'b010: result = {31'b0, signed_a < signed_rhs};
                    3'b011: result = {31'b0, a < rhs};
                    3'b100: result = a ^ rhs;
                    3'b101: begin
                        if (insn[30])
                            result = signed_a >>> rhs[4:0];
                        else
                            result = a >> rhs[4:0];
                    end
                    3'b110: result = a | rhs;
                    3'b111: result = a & rhs;
                endcase
                if (op == OP_REG)
                    fault = f7 != 0 && !(f7 == 7'h20 && (f3 == 0 || f3 == 5));
                else if (f3 == 1)
                    fault = f7 != 0;
                else if (f3 == 5)
                    fault = f7 != 0 && f7 != 7'h20;
            end
            MISC_MEM: begin
                // FENCE is ordered by construction, with no outstanding accesses.
                rd = 0;
                fault = f3 != 0;
            end
            SYSTEM: begin
                fault = 1;
                case (insn)
                    32'h00000073: cause = 11; // ECALL in machine mode
                    32'h00100073: cause = 3;  // EBREAK
                    default: cause = 2;
                endcase
            end
            default: fault = 1;
        endcase
        // Untaken branches need no target alignment check.
        if (!fault && take && |target[1:0]) begin
            fault = 1;
            cause = 0;
        end
        if (fault)
            rd = 0;
    end
endmodule

`default_nettype wire
