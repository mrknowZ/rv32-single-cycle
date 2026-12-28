`timescale 1ns/1ps

module instruction_memory(
    input [31:0] read_address,
    output [31:0] instruction_out
);
    reg [31:0] mem [0:1023];

    integer i;
    initial begin
        for (i=0; i<1024; i=i+1) mem[i] = 32'h00000013;
        $readmemh("instructions.mem", mem);
    end

    // Fetch a NOP outside the aligned 4 KiB instruction region.
    assign instruction_out = (read_address[31:12] == 0 && read_address[1:0] == 0)
                           ? mem[read_address[11:2]] : 32'h00000013;
endmodule
