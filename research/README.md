# Design and performance evaluation of a configurable RV32I processor for resource-constrained edge computing

## When does forwarding pay off?

The three designs share [one execution unit](rtl/rv32_core.sv). The two pipelines resolve branches in execute and allow decode to see writes from writeback on the same clock edge. The forwarding design also sends results from the memory and writeback stages to the ALU inputs. A dependent instruction immediately after a load still stalls for one cycle.

The experiment holds instruction streams, input bytes and memory capacity constant. Two addition workloads isolate register dependencies. Two small image kernels test byte loads, branches and stores. All data is synthetic.

## Estimated core power at 10 MHz

These estimates use [OpenSTA and Nangate45 standard cells](power/README.md) at 1.10 V and 25 °C. They include the core and register file. External memories, routed wires, clock distribution and board power are excluded. The ECP5 results below use a different implementation.

| Workload at 10 MHz | Single-cycle | Interlocked | Forwarding |
| --- | ---: | ---: | ---: |
| Dependent additions | 0.352 mW | 0.437 mW | 0.444 mW |
| Interleaved additions | 0.361 mW | 0.483 mW | 0.491 mW |
| Frame differences | 0.387 mW | 0.485 mW | 0.529 mW |
| Three-tap filter | 0.375 mW | 0.466 mW | 0.505 mW |
| Equal-weight mean | 0.369 mW | 0.468 mW | 0.493 mW |

On the three-tap filter, forwarding raises average core power from **0.466 to 0.505 mW** compared with the interlocked pipeline. It also cuts execution from 1,733 to 900 cycles. The resulting energy per output falls **44%**, from 1.261 to 0.711 nJ. The single-cycle core uses the least energy on all four workloads at this clock.

![Core power and energy per item for all three designs and four workloads](power/comparison.svg)

<details>
<summary>All 12 power estimates, with internal, switching and leakage components</summary>

Power columns are in mW. An item is one increment, pixel pair or filter output. Totals use unrounded values. [Download CSV](power/results.csv)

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

## FPGA results

| Metric | Single-cycle | Interlocked pipeline | Forwarding pipeline |
| --- | ---: | ---: | ---: |
| Median routed Fmax (MHz) | 28.90 | 62.81 | 53.87 |
| Range across seeds (MHz) | 28.57 to 30.06 | 61.76 to 64.06 | 53.27 to 54.96 |
| LUT4 count before packing | 5,627 | 3,453 | 3,535 |
| Flip-flops | 1,127 | 1,420 | 1,420 |
| 18 kbit RAM blocks | 1 | 2 | 2 |
| FPGA power | Unmeasured | Unmeasured | Unmeasured |

Clock estimates come from the median of three routed placements per variant on an ECP5-25F, speed grade 6. All use a 40 MHz constraint. The single-cycle configuration misses this target. The two pipelines meet it. I/O pins are unconstrained, so these estimates cover internal clocked paths. No board was programmed.

The LUT count includes memory and loader logic. Yosys mapped both pipeline memories to block RAM. In the single-cycle design, Yosys mapped instruction storage to block RAM and data storage to distributed RAM. That choice accounts for part of the LUT difference. The measurements describe the complete wrapper on this target, not the cost of the ALU alone.

## Where the cycles go

| Workload | Retired | Pipeline stalls | Forwarding stalls | Redirects per pipeline | Single cycles | Pipeline cycles | Forwarding cycles |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dependent additions | 144 | 256 | 0 | 0 | 144 | 404 | 148 |
| Interleaved additions | 144 | 0 | 0 | 0 | 144 | 148 | 148 |
| Frame differences | 482 | 444 | 64 | 97 | 482 | 1,124 | 744 |
| Three-tap filter | 706 | 897 | 64 | 63 | 706 | 1,733 | 900 |

The filter takes 900 cycles with forwarding. Of these, 706 retire instructions, four fill the pipeline, 64 wait for loads and 126 come from 63 taken branches. The same branch penalty applies to both pipelines. The testbench checks this accounting on every run.

## Projected throughput

| Kernel and unit | Single-cycle | Interlocked pipeline | Forwarding pipeline |
| --- | ---: | ---: | ---: |
| Dependent additions (M increments/s) | 25.69 | 19.90 | 46.59 |
| Interleaved additions (M increments/s) | 25.69 | 54.32 | 46.59 |
| Frame differences (M pixel pairs/s) | 3.84 | 3.58 | 4.63 |
| Three-tap filter (M outputs/s) | 2.62 | 2.32 | 3.83 |

The projection divides useful items by the simulated cycle count and multiplies by each variant's median routed frequency. It excludes loading the program and input data, the terminating breakpoint, any external memory latency and host overhead. At the same clock rate the single-cycle design finishes each of these programs in fewer cycles.

With interleaved additions the pipelines take the same number of cycles, so the higher clock estimate favors the design without forwarding. The dependency chain reverses that result. In the filter, forwarding removes 833 stalls and improves throughput despite a longer clock period.

## Verification and limits

The [ISA test suite](tests/README.md) exercises all 40 instructions in [RV32I version 2.1](https://docs.riscv.org/reference/isa/v20240411/unpriv/rv32.html). Each configuration matched a Python model on 16 programs covering 637 retirements, 230 store bytes and 16 terminal traps. The suite includes a deterministic 500-instruction mixed sequence. The [benchmarks](bench/README.md) check all 1,024 data bytes and compare the complete retirement sequences across variants. They also run the FPGA wrapper and bare core side by side.

This is a simulation and place-and-route study. The tests do not establish ISA certification. The core assumes zero-wait-state reads and stops on traps. It has no operating system, caches, interrupts or privileged execution. Three placement seeds describe routing variability for this configuration. Four short kernels cannot establish performance on arbitrary applications.

## Reproduction

Run these commands from the repository root with Python 3.12, Icarus Verilog 13 and an activated virtual environment.

```sh
python research/tests/run.py
python research/bench/run.py --activity build/activity
python -m pip install -r research/fpga/requirements.txt
python research/fpga/route.py --jobs 3
python research/fpga/summarize.py
```

See the [memory interface and hazard rules](rtl/README.md), [benchmark inputs and cycle counts](bench/results.csv), [routing setup and power protocol](fpga/README.md), [per-seed route results](fpga/routes.csv) and [throughput calculations](fpga/throughput.csv). The switching traces stay in the ignored build directory. For the separate standard-cell power experiment, follow the [OpenSTA setup](power/README.md).
