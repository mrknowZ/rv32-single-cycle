# Single-cycle RISC-V processor

A 32-bit Verilog core for studying instruction decode, memory addressing and branch decisions. The core implements **eight RV32I instructions**. A SystemVerilog testbench checks architectural state after each selected clock edge.

[Datapath](rtl/RISC_V_TOP.v) · [Demo program](instructions.mem) · [Self-checking testbench](tb/core_tb.sv) · [Experiment notes](VERIFICATION.md)

## Reproduce the experiment

Install Python 3.9+ and Icarus Verilog with both `iverilog` and `vvp` on your path. Run these commands from the repository root.

```sh
python simulate.py
python simulate.py --trace
```

The first command exits with an error on a failed check. The second prints the PC, instruction, ALU result and zero flag. In the trace, look for the jump from `0x14` to `0x1c`. The load recovered the value stored by the preceding instruction, so the equal comparison skips a write to x5.

## Datapath

```mermaid
flowchart LR
    PC[Program counter] --> ROM[Instruction ROM]
    ROM --> CTRL[Decode]
    ROM --> RF[Register file]
    ROM --> IMM[Immediate]
    RF --> ALU
    RF --> MUX[Operand select]
    IMM --> MUX
    MUX --> ALU
    CTRL -.-> MUX
    ALU --> RAM[Data RAM]
    RF -->|Store data| RAM
    ALU --> WB[Writeback]
    RAM --> WB
    WB --> RF
    ALU -->|Zero| NEXT[Next PC]
    CTRL -.-> NEXT
    IMM --> NEXT
    PC --> NEXT
    NEXT --> PC
```

The datapath completes one instruction per clock in this model. Reads are combinational. The rising edge commits register and RAM writes. Separate instruction and data memories each hold 1,024 words.

| Encoding | Operations | Behavior |
| --- | --- | --- |
| R | ADD, SUB, AND, OR | Two register operands, 32-bit result |
| I | ADDI, LW | Signed 12-bit immediate for arithmetic or addressing |
| S | SW | Write a word at base plus signed offset |
| B | BEQ | Select PC plus signed displacement on equality |

## Scope

The top module exposes `clk` and active-high `reset`. Reset asynchronously clears the PC and inhibits writes. Registers start at zero in simulation and retain their contents across reset. RAM starts unspecified. Register x0 always reads zero.

Only aligned word addresses from 0 to 4092 are valid for data access. Invalid loads and stores leave registers and memory unchanged. Unsupported instructions and misaligned branch targets fall through. Out-of-range instruction fetches return a NOP. These are local design choices. The core lacks traps, privileged execution and the remaining RV32I instructions.

The [original source snapshot](https://github.com/mrknowZ/rv32-single-cycle/tree/vivado-baseline) preserves the imported Vivado design. The main branch contains the reviewed implementation. No FPGA timing, resource utilization or full ISA compliance results are claimed.
