`timescale 1ns/1ps

module data_memory(
    input clk,
    input MemWrite,
    input MemRead,
    input [31:0] address,
    input [31:0] write_data,
    output [31:0] read_data
);
    reg [31:0] d_mem [0:1023];

    always @(posedge clk) begin
        if (MemWrite)
            d_mem[address[11:2]] <= write_data;
    end

    assign read_data = (MemRead) ? d_mem[address[11:2]] : 32'b0;
endmodule
