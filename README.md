# Single-cycle RISC-V processor

A 32-bit Verilog core for studying instruction decode, memory addressing and branch decisions. The core implements **eight RV32I instructions**. A SystemVerilog testbench checks architectural state after each selected clock edge.

[Datapath](rtl/RISC_V_TOP.v) · [Demo program](instructions.mem) · [Self-checking testbench](tb/core_tb.sv) · [Experiment notes](VERIFICATION.md)

## Simulation screenshots

These browser screenshots come from the [offline trace viewer](viewer.py) using an Icarus Verilog run of the [demo program](instructions.mem). Each column in the signal view represents one rising-edge sample. The full VCD records transitions between samples.

At 55 ns the processor stores a word at byte address 4. At 65 ns the load writes `0x0000000f` to x4. At 75 ns the branch compares x4 with x1 and selects `0x1c`, skipping the instruction at `0x18`.

![Rising-edge control signals with the store, load and taken branch on consecutive cycles](docs/signals.png)

The trace shows the same sequence as register writes and PC changes. At 125 ns the second comparison is unequal, so execution advances from `0x2c` to `0x30`.

![Icarus simulation trace with the branch at 75 ns and the loop at 145 ns highlighted](docs/execution.png)

## Reproduce the experiment

Install Python 3.9+ and Icarus Verilog with both `iverilog` and `vvp` on your path. Run these commands from the repository root.

```sh
python simulate.py
python simulate.py --trace
python simulate.py --waves
```

The default command runs three self-checking test phases. Use `--trace` for the PC, instruction, ALU result and next PC. Use `--waves` to regenerate the screenshots' source views locally.

- Open `build/execution.html` in a browser and select **Signals** to switch views. The table includes all 20 samples. The signal view shows the first 13 through the first self-branch.
- Inspect `build/core.vcd` in GTKWave for full event timing or import `build/trace.csv` into a data analysis tool.
- The [simulation workflow](https://github.com/mrknowZ/rv32-single-cycle/actions/workflows/simulation.yml) runs the regression and generates both views on pushes and pull requests.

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
