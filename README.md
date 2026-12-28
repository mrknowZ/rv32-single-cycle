# Single-cycle RISC-V core

This 32-bit Verilog core implements a subset of RV32I. It supports `ADD`, `SUB`, `AND`, `OR`, `ADDI`, `LW`, `SW` and `BEQ`. The [demo](instructions.mem) adds 5 and 10, stores the result, then reads it back. If the values match, the processor skips a write to x5.

## Run the simulation

Install Python 3.9+ and Icarus Verilog. Check that `iverilog` and `vvp` are on your PATH. From the repository root, run

```sh
python simulate.py          # Run the self-checking testbench
python simulate.py --trace  # Print each instruction and its next PC
python simulate.py --waves  # Save the waveform and browser views in build/
```

The [testbench](tb/core_tb.sv) prints three `PASS` lines on success and stops at the first failed check. The [verification notes](VERIFICATION.md) cover the test cases and the address bug in the [original Vivado project](https://github.com/mrknowZ/rv32-single-cycle/tree/vivado-baseline).

## Branch at PC 0x14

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

## Datapath

The [top module](rtl/RISC_V_TOP.v) connects a 32-register file, a 32-bit ALU and two separate 4 KiB memories. Reads are combinational. The rising clock edge commits register and memory writes.

![Logical 3D view of the single-cycle datapath](docs/datapath-3d.png)

[Download the 3D model](https://github.com/mrknowZ/rv32-single-cycle/raw/refs/heads/main/docs/datapath-3d.html) and open it in a browser. Drag to rotate or scroll to zoom. The model shows logical connections. The next-PC and writeback selectors are part of the top module.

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

<details>
<summary>Compare with a wider RISC-V implementation</summary>

![Single-cycle reference datapath with jump and branch controls](docs/reference/datapath.png)

The [RISC-V Graphical Datapath Simulator](https://github.com/jesse-r-s-hines/RISC-V-Graphical-Datapath-Simulator) includes jump logic and additional branch conditions. This core selects between PC + 4 and the BEQ target. Only the ALU and data RAM feed writeback. [Diagram source and license](docs/reference/README.md)

</details>

## Behavior and limits

- Active-high reset clears the PC asynchronously and blocks writes. Registers start at zero in simulation and retain their values across reset. RAM starts uninitialized.
- Data accesses require word alignment and byte addresses from 0 through 4092. Invalid loads and stores leave registers and RAM unchanged.
- Unsupported instructions and misaligned branch targets advance the PC by four. Out-of-range fetches return a NOP. The core has no exception handler or privileged mode.

The results here come from RTL simulation. FPGA timing and resource use have not been measured.
