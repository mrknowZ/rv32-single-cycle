`timescale 1ns/1ps
module smoke #(parameter VARIANT=0);
reg clk=0, reset=1;
always #5 clk=!clk;
wire [31:0] imem_addr, dmem_addr, dmem_wdata, retire_pc, retire_insn, retire_data;
wire [4:0] retire_rd;
wire [3:0] dmem_wstrb, trap_cause;
wire trap, retire_valid;
wire [31:0] dmem_rdata=0;
reg [31:0] program_word[0:15];
wire [31:0] imem_rdata=program_word[imem_addr[5:2]];
rv32_core #(.VARIANT(VARIANT)) dut (.*);
integer i, n;
reg [31:0] illegal [0:10];
task tick;
    begin @(posedge clk); #1; end
endtask
task restart;
    begin
        reset=1; #1;
        if ({retire_valid,trap,dmem_wstrb} !== 6'b0) $fatal(1,"reset gating");
        tick();
        if(imem_addr !== 0) $fatal(1,"PC reset");
        for(n=0;n<32;n=n+1)
            if(dut.regs[n] !== 0) $fatal(1,"reg reset");
        reset=0; #1;
    end
endtask
initial begin
    #30000; $fatal(1,"timeout");
end
initial begin
    for(i=0;i<16;i=i+1)program_word[i]=32'h00102023;
    illegal[0]=32'h0010100f;  // FENCE.I
    illegal[1]=32'h00001073;  // CSRRW
    illegal[2]=32'h00001067;  // bad JALR funct3
    illegal[3]=32'h00003003;  // LD
    illegal[4]=32'h00006003;  // LWU
    illegal[5]=32'h00003023;  // SD
    illegal[6]=32'h00004023;  // bad store
    illegal[7]=32'h40006033;  // unsupported f7
    illegal[8]=32'h02005013;  // right shift shamt=32
    illegal[9]=32'h001000f3;  // invalid EBREAK rd
    illegal[10]=32'h00000000; // zero
    program_word[0]=32'h00100093; // addi x1,x0,1
    restart();
    wait(dmem_wstrb===4'hf);
    #1; restart();
    for(i=0;i<11;i=i+1) begin
        program_word[0]=32'h00108093;  // addi x1,x1,1
        program_word[1]=32'hfff0000f;  // conservative fence
        program_word[2]=illegal[i];
        program_word[3]=32'h00102023;
        restart();
        while(!trap) begin
            if (dmem_wstrb !== 0) $fatal(1,"store leaked");
            tick();
        end
        if (trap_cause !== 2 || retire_pc !== 8 || dut.regs[1] !== 1 || retire_valid !== 0)
            $fatal(1,"illegal %d: cause %d pc %h reg1 %h",i,trap_cause,retire_pc,dut.regs[1]);
        repeat(8) begin
            tick();
            if ({retire_valid,trap,dmem_wstrb} !== 6'b0) $fatal(1,"not halted");
        end
    end
    $display("PASS variant %0d reset, illegal, halt", VARIANT);
    $finish;
end
endmodule
