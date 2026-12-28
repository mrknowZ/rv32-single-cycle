# Configurable RV32I processor

The [SystemVerilog core](research/rtl/rv32_core.sv) runs the same program in three configurations. Set `VARIANT` to 0 for single-cycle execution, 1 for a five-stage pipeline that stalls on dependencies, or 2 for a five-stage pipeline with forwarding.

[Performance study](research/README.md) | [Core interface](research/rtl/README.md) | [ISA tests](research/tests/README.md) | [Power method](research/power/README.md) | [FPGA setup](research/fpga/README.md)

[**Read the IEEE-format preprint**](paper/main.pdf) · [Reproduce the experiments](paper/README.md) · [Prior work](paper/novelty.md)

In a controlled sequence of 128 increments, forwarding first reduces projected runtime at 13 adjacent dependent pairs using median ECP5 clock estimates. The threshold ranges from 10 to 15 across the observed clock combinations. At a shared 40 MHz, one pair is enough.

## Estimated core power at 10 MHz

These estimates use [OpenSTA and Nangate45 standard cells](research/power/README.md) at 1.10 V and 25 °C. They include the core and register file. External memories, routed wires, clock distribution and board power are excluded. The ECP5 results below use a different implementation.

| Workload at 10 MHz | Single-cycle | Interlocked | Forwarding |
| --- | ---: | ---: | ---: |
| Dependent additions | 0.352 mW | 0.437 mW | 0.444 mW |
| Interleaved additions | 0.361 mW | 0.483 mW | 0.491 mW |
| Frame differences | 0.387 mW | 0.485 mW | 0.529 mW |
| Three-tap filter | 0.375 mW | 0.466 mW | 0.505 mW |
| Equal-weight mean | 0.369 mW | 0.468 mW | 0.493 mW |

On the three-tap filter, forwarding raises average core power from **0.466 to 0.505 mW** compared with the interlocked pipeline. It also cuts execution from 1,733 to 900 cycles. The resulting energy per output falls **44%**, from 1.261 to 0.711 nJ. The single-cycle core uses the least energy on all four workloads at this clock.

![Core power and energy per item for all three designs and four workloads](research/power/comparison.svg)

<details>
<summary>All 12 power estimates, with internal, switching and leakage components</summary>

Power columns are in mW. An item is one increment, pixel pair or filter output. Totals use unrounded values. [Download CSV](research/power/results.csv)

| Workload | Core | Internal | Switching | Leakage | Total | nJ/item |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Dependent adds | Single-cycle | 0.0764 | 0.0037 | 0.2716 | 0.3517 | 0.0396 |
| Dependent adds | Interlocked | 0.1069 | 0.0064 | 0.3236 | 0.4368 | 0.1379 |
| Dependent adds | Forwarding | 0.1096 | 0.0048 | 0.3300 | 0.4443 | 0.0514 |
| Interleaved adds | Single-cycle | 0.0818 | 0.0075 | 0.2720 | 0.3613 | 0.0406 |
| Interleaved adds | Interlocked | 0.1452 | 0.0156 | 0.3223 | 0.4832 | 0.0559 |
| Interleaved adds | Forwarding | 0.1445 | 0.0159 | 0.3308 | 0.4911 | 0.0568 |
| Frame differences | Single-cycle | 0.0929 | 0.0215 | 0.2729 | 0.3874 | 0.2917 |
| Frame differences | Interlocked | 0.1425 | 0.0201 | 0.3224 | 0.4849 | 0.8517 |
| Frame differences | Forwarding | 0.1708 | 0.0293 | 0.3293 | 0.5294 | 0.6154 |
| Three-tap filter | Single-cycle | 0.0855 | 0.0157 | 0.2740 | 0.3752 | 0.4139 |
| Three-tap filter | Interlocked | 0.1277 | 0.0145 | 0.3235 | 0.4656 | 1.2609 |
| Three-tap filter | Forwarding | 0.1515 | 0.0235 | 0.3302 | 0.5053 | 0.7105 |

</details>

## ECP5 timing and resources

The figures cover the core, loader and two 1 KiB memory banks on an ECP5-25F. The clock values are post-route estimates across three placement seeds. Both pipelines met the 40 MHz target. The single-cycle design missed it and used distributed RAM for data storage. [Per-seed reports](research/fpga/routes.csv)

| Metric | Single-cycle | Interlocked pipeline | Forwarding pipeline |
| --- | ---: | ---: | ---: |
| Median routed Fmax (MHz) | 28.90 | 62.81 | 53.87 |
| Range across seeds (MHz) | 28.57 to 30.06 | 61.76 to 64.06 | 53.27 to 54.96 |
| LUT4 count before packing | 5,627 | 3,453 | 3,535 |
| Flip-flops | 1,127 | 1,420 | 1,420 |
| 18 kbit RAM blocks | 1 | 2 | 2 |
| FPGA power | Unmeasured | Unmeasured | Unmeasured |

## Workload results

The interlocked pipeline has the highest estimated clock. It leads on interleaved additions, where both pipelines take 148 cycles. Forwarding leads on the other three workloads. On frame differences, it cuts stalls from 444 to 64.

| Workload | Core | Retired | Cycles | Stalls | IPC | Est. µs | Est. M items/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dependent adds | Single-cycle | 144 | 144 | 0 | 1.000 | 4.98 | 25.69 |
| Dependent adds | Interlocked | 144 | 404 | 256 | 0.356 | 6.43 | 19.90 |
| Dependent adds | Forwarding | 144 | 148 | 0 | 0.973 | 2.75 | 46.59 |
| Interleaved adds | Single-cycle | 144 | 144 | 0 | 1.000 | 4.98 | 25.69 |
| Interleaved adds | Interlocked | 144 | 148 | 0 | 0.973 | 2.36 | 54.32 |
| Interleaved adds | Forwarding | 144 | 148 | 0 | 0.973 | 2.75 | 46.59 |
| Frame differences | Single-cycle | 482 | 482 | 0 | 1.000 | 16.68 | 3.84 |
| Frame differences | Interlocked | 482 | 1124 | 444 | 0.429 | 17.90 | 3.58 |
| Frame differences | Forwarding | 482 | 744 | 64 | 0.648 | 13.81 | 4.63 |
| Three-tap filter | Single-cycle | 706 | 706 | 0 | 1.000 | 24.43 | 2.62 |
| Three-tap filter | Interlocked | 706 | 1733 | 897 | 0.407 | 27.59 | 2.32 |
| Three-tap filter | Forwarding | 706 | 900 | 64 | 0.784 | 16.71 | 3.83 |

The testbench counts cycles from reset release to the last retirement. Estimated time and throughput use each design’s median ECP5 clock. The [cycle counts and memory signatures](research/bench/results.csv) and [throughput calculations](research/fpga/throughput.csv) include all four workloads. Compare throughput within each workload.

## Verification and reproduction

All three variants passed 16 programs each, covering 40 RV32I instructions, 637 retirements, 230 store bytes and 16 traps per variant. The gate simulations also matched the [RTL benchmarks](research/bench/README.md) on cycles, retirement count and final memory for all 12 runs. These tests do not certify ISA compliance.

With Python 3.12 and Icarus Verilog on PATH, run the following from the repository root.

```sh
python research/tests/run.py
python research/bench/run.py
```

The [power experiment](research/power/README.md) requires Yosys, Icarus and OpenSTA. The [ECP5 study](research/fpga/README.md) uses Yosys and nextpnr. Run the two flows separately.

```sh
python research/power/run.py
python research/fpga/route.py --jobs 3
python research/fpga/summarize.py
```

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
