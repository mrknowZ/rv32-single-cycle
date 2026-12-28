`default_nettype none
// A common timing harness. Load both banks while reset is asserted.
// The bench uses the low 1 KiB of each address space. Higher addresses alias.
module system_top #(parameter integer VARIANT = 0) (
    input wire clk, reset, load, data_bank,
    input wire [7:0] word_addr,
    input wire [31:0] word_in,
    output reg [31:0] result,
    output reg done,
    output reg [3:0] cause
);
    reg [31:0] code [0:255];
    reg [31:0] data [0:255];
    wire [31:0] pc, addr, wd, wb;
    wire [3:0] we, fault;
    wire valid, trap;
    wire [4:0] rd;
    wire [7:0] index = reset ? word_addr : addr[9:2];
    wire [31:0] value = reset ? word_in : wd;
    wire [3:0] mask = reset ? {4{load && data_bank}} : we;

    rv32_core #(.VARIANT(VARIANT)) core (
        .clk(clk), .reset(reset),
        .imem_addr(pc), .imem_rdata(code[pc[9:2]]),
        .dmem_addr(addr), .dmem_rdata(data[addr[9:2]]),
        .dmem_wdata(wd), .dmem_wstrb(we),
        .retire_valid(valid), .retire_rd(rd), .retire_data(wb),
        .retire_pc(), .retire_insn(), .trap(trap), .trap_cause(fault)
    );

    integer lane;
    always @(posedge clk) begin
        if (reset && load && !data_bank)
            code[word_addr] <= word_in;
        for (lane = 0; lane < 4; lane = lane + 1)
            if (mask[lane]) data[index][8*lane +: 8] <= value[8*lane +: 8];
        if (reset) begin
            result <= 0;
            done <= 0;
            cause <= 0;
        end else if (trap) begin
            done <= 1;
            cause <= fault;
        end else if (valid && rd != 0)
            result <= wb;
    end
endmodule
`default_nettype wire
