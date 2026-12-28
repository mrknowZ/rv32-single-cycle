# Configurable RV32I processor

The [SystemVerilog core](research/rtl/rv32_core.sv) runs the same program in three configurations. Set `VARIANT` to 0 for single-cycle execution, 1 for a five-stage pipeline that stalls on dependencies, or 2 for a five-stage pipeline with forwarding.

[Performance study](research/README.md) | [Core interface](research/rtl/README.md) | [ISA tests](research/tests/README.md) | [FPGA setup](research/fpga/README.md)

## Reproduce the comparison

With Python 3.12 and Icarus Verilog on PATH, run these commands from the repository root.

```sh
python research/tests/run.py
python research/bench/run.py
```

The first command checks all 40 base instructions against a Python model. The second runs four workloads on each core, checks the results and writes [cycle counts](research/bench/results.csv).

| Workload | Single-cycle | Pipeline | Pipeline with forwarding |
| --- | ---: | ---: | ---: |
| 128 dependent additions | 144 | 404 | 148 |
| 128 interleaved additions | 144 | 148 | 148 |
| Absolute differences over two 8 × 8 blocks | 482 | 1,124 | 744 |
| Three-tap filter, 64 outputs | 706 | 1,733 | 900 |

Each entry counts cycles through the last retired instruction. The [FPGA comparison](research/README.md) accounts for the different clock frequencies. For the filter, forwarding removes 833 stall cycles. With independent additions it saves none.

## Original eight-instruction core

The remaining examples, diagrams and waveform use the original [Verilog design](rtl/RISC_V_TOP.v). Its reset, memory size and handling of unsupported instructions differ from the [configurable core](research/rtl/README.md).

The original core supports `ADD`, `SUB`, `AND`, `OR`, `ADDI`, `LW`, `SW` and `BEQ`. The [demo](instructions.mem) adds 5 and 10, stores the result, then reads it back. If the values match, the processor skips a write to x5.

### Run the simulation

Install Python 3.9+ and Icarus Verilog. Check that `iverilog` and `vvp` are on your PATH. From the repository root, run

```sh
python simulate.py          # Run the self-checking testbench
python simulate.py --trace  # Print each instruction and its next PC
python simulate.py --waves  # Save the waveform and browser views in build/
```

The [testbench](tb/core_tb.sv) prints three `PASS` lines on success and stops at the first failed check. The [verification notes](VERIFICATION.md) cover the test cases and the address bug in the [original Vivado project](https://github.com/mrknowZ/rv32-single-cycle/tree/vivado-baseline).

### Branch at PC 0x14

At the cursor (70 ns), x4 and x1 both hold 15. The ALU subtracts them and asserts `zero`. On the next rising edge (75 ns), the PC advances to `0x1c`, skipping `0x18`. Register x5 stays zero.

![Surfer waveform showing the equal operands and branch target at 70 ns](docs/surfer.png)

<details>
<summary>Reproduce the waveform and inspect the trace</summary>

Run `python simulate.py --waves` and open `build/core.vcd` in [Surfer](https://surfer-project.org/). Enter these [commands](https://docs.surfer-project.org/book/commands/) one at a time. The VCD time unit is 1 ps.

```text
module_add trace_tb.uut
zoom_to 0 155000
cursor_set 70000
```

Open `build/execution.html` for all 20 rising-edge samples. The **Signals** tab shows the first 13. Both views use `build/trace.csv`, which samples each instruction just before the clocked updates.

![Control signals sampled at rising edges](docs/signals.png)

![Instruction trace and register writes](docs/execution.png)

</details>

### Datapath

The [top module](rtl/RISC_V_TOP.v) connects a 32-register file, a 32-bit ALU and two separate 4 KiB memories. Reads are combinational. The rising clock edge commits register and memory writes.

The schematic below comes from the [RISC-V Graphical Datapath Simulator](https://jesse-r-s-hines.github.io/RISC-V-Graphical-Datapath-Simulator/). It includes jump logic and additional branch conditions. In this core, only `BEQ` can redirect the PC, and writeback selects either the ALU result or the word read from RAM.

[![Reference schematic of a single-cycle RISC-V datapath, including the register file, ALU, memories and next-PC logic](docs/reference/datapath.png)](docs/reference/datapath.png)

[Original schematic](https://github.com/jesse-r-s-hines/RISC-V-Graphical-Datapath-Simulator/blob/24e35781faed9cbb13390e4c3da24b6db3153085/assets/datapath.svg) | [Source and license](docs/reference/README.md)

<details>
<summary>Signal connections in this core</summary>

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

</details>

### Behavior and limits

- Active-high reset clears the PC asynchronously and blocks writes. Registers start at zero in simulation and retain their values across reset. RAM starts uninitialized.
- Data accesses require word alignment and byte addresses from 0 through 4092. Invalid loads and stores leave registers and RAM unchanged.
- Unsupported instructions and misaligned branch targets advance the PC by four. Out-of-range fetches return a NOP. The core has no exception handler or privileged mode.

The eight-instruction demo has only been simulated. The [FPGA results](research/README.md) apply to the configurable designs.
