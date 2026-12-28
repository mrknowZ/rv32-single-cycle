# Configurable RV32I processor

[Read the IEEE-format preprint](paper/main.pdf) · [Reproduce the experiments](paper/README.md) · [Prior work](paper/novelty.md) · [Core interface](research/rtl/README.md)

The [SystemVerilog core](research/rtl/rv32_core.sv) runs in four configurations. Set `VARIANT` to 0 for single-cycle, 1 for interlocked, 2 for full forwarding or 3 for selective forwarding. The selective pipeline forwards non-load results from MEM to EX. It keeps writeback visible in decode and removes the writeback-to-execute path.

**Full forwarding led on three workloads.** Interlocking led on interleaved additions. Removing a bypass increased the mapped design by 95 LUT4s and lowered the median clock from 55.26 to 50.22 MHz.

## ECP5 timing and resources

| Metric | Single-cycle | Interlocked | Full | Selective |
| --- | ---: | ---: | ---: | ---: |
| Median clock (MHz) | 29.59 | 59.16 | 55.26 | 50.22 |
| LUT4s | 5483 | 3403 | 3515 | 3610 |
| Flip-flops | 1127 | 1420 | 1420 | 1420 |
| 18 kbit RAM blocks | 1 | 2 | 2 | 2 |

The [twelve placements](research/fpga/routes.csv) used a 40 MHz target, three seeds per design and the same loader and two 1 KiB memory banks. All three pipelines met the target. The single-cycle core missed it and used distributed RAM for data. The [critical paths](research/fpga/critical.csv) of all three selective placements end at a clock enable on the execute operand A register. These internal clock estimates exclude board timing.

## Four workloads

![Cycles, projected ECP5 time and estimated Nangate45 core energy for four designs](paper/figures/workloads.png)

Time and throughput use each design's median routed clock. Power and energy come from a separate Nangate45 core model at 10 MHz, 1.10 V and 25 °C. An item is an increment, pixel pair or filter output. The power model excludes memory, clock distribution and routed wires.

| Workload | Core | Cycles | Stalls | Time (µs) | M items/s | Power (mW) | nJ/item |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dependent adds | Single-cycle | 144 | 0 | 4.87 | 26.30 | 0.3487 | 0.0392 |
| Dependent adds | Interlocked | 404 | 256 | 6.83 | 18.75 | 0.4356 | 0.1375 |
| Dependent adds | Full | 148 | 0 | 2.68 | 47.79 | 0.4449 | 0.0514 |
| Dependent adds | Selective | 148 | 0 | 2.95 | 43.44 | 0.4397 | 0.0508 |
| Interleaved adds | Single-cycle | 144 | 0 | 4.87 | 26.30 | 0.3595 | 0.0404 |
| Interleaved adds | Interlocked | 148 | 0 | 2.50 | 51.17 | 0.4911 | 0.0568 |
| Interleaved adds | Full | 148 | 0 | 2.68 | 47.79 | 0.4922 | 0.0569 |
| Interleaved adds | Selective | 148 | 0 | 2.95 | 43.44 | 0.5000 | 0.0578 |
| Frame differences | Single-cycle | 482 | 0 | 16.29 | 3.93 | 0.3839 | 0.2891 |
| Frame differences | Interlocked | 1124 | 444 | 19.00 | 3.37 | 0.4878 | 0.8566 |
| Frame differences | Full | 744 | 64 | 13.46 | 4.75 | 0.5379 | 0.6253 |
| Frame differences | Selective | 838 | 158 | 16.69 | 3.84 | 0.5165 | 0.6763 |
| Three-tap filter | Single-cycle | 706 | 0 | 23.86 | 2.68 | 0.3712 | 0.4094 |
| Three-tap filter | Interlocked | 1733 | 897 | 29.29 | 2.19 | 0.4667 | 1.2639 |
| Three-tap filter | Full | 900 | 64 | 16.29 | 3.93 | 0.5092 | 0.7161 |
| Three-tap filter | Selective | 965 | 129 | 19.21 | 3.33 | 0.4993 | 0.7528 |

[RTL counts](research/bench/results.csv) · [Projected throughput](research/fpga/throughput.csv) · [Internal, switching and leakage power](research/power/results.csv)

## When does selective forwarding help?

On dependent additions, both forwarding designs remove all 256 stalls. Selective forwarding uses 1.2% less estimated energy per increment. On the filter it removes 768 of the interlocked design's 897 stalls. The remaining 129 stalls include 65 that full forwarding avoids. Selective forwarding draws 2.0% less estimated filter power than full forwarding, yet uses 5.1% more energy per output.

![Power and energy per item for the four designs](research/power/comparison.svg)

## Dependency spacing

The [adjacent sweep](research/bench/sweep.csv) keeps 128 increments and their outputs fixed. The interlocked pipeline takes 148 + 2k cycles for k adjacent dependent pairs. Both forwarding pipelines take 148. At the median clocks, full forwarding first beats interlocking at six pairs and selective forwarding at 14. At a common 40 MHz either wins with one pair.

![Time and energy savings against interlocking and the effect of sharing stalls](paper/figures/crossover.png)

The [distance-two sweep](research/bench/distance.csv) puts another instruction between each producer and consumer. With 32 such dependencies, the selective and interlocked pipelines each take 164 cycles if two consumers can share a wait and 180 if their waits are separate. Full forwarding takes 148 and single-cycle takes 144 in both cases.

## Verification and reproduction

Each variant passed 16 programs covering the 40 base instructions, plus eight directed timing probes. Each of the 16 kernel runs checks retirement and the complete data memory. The two RTL sweeps add 520 and 136 runs. The [power flow](research/power/README.md) checks 16 mapped kernel runs and 120 mapped schedules. These simulations do not establish ISA certification or physical power consumption.

```sh
python research/tests/run.py
python research/bench/run.py
python research/bench/sweep.py
python research/bench/distance.py
```

See the [ISA tests](research/tests/README.md), [workload definitions](research/bench/README.md), [FPGA setup](research/fpga/README.md) and [full reproduction instructions](paper/README.md). All designs were remapped for this revision. Earlier clock and power estimates belong to the [three-core revision](https://github.com/mrknowZ/rv32-single-cycle/tree/af751d13dc577167b5f7b96859fba0563307e0b9).

## Original eight-instruction core

The examples and simulation screenshots below use the original [Verilog design](rtl/RISC_V_TOP.v). Its reset, memory size and handling of unsupported instructions differ from the [configurable core](research/rtl/README.md).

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

### Trace samples

Run `python simulate.py --waves` and open `build/core.vcd` in [Surfer](https://surfer-project.org/). Enter these [commands](https://docs.surfer-project.org/book/commands/) one at a time. The VCD time unit is 1 ps.

```text
module_add trace_tb.uut
zoom_to 0 155000
cursor_set 70000
```

Open `build/execution.html` for all 20 rising-edge samples. The **Signals** tab shows the first 13. Both views use `build/trace.csv`, which samples each instruction just before the clocked updates.

![Control signals sampled at rising edges](docs/signals.png)

![Instruction trace and register writes](docs/execution.png)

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
