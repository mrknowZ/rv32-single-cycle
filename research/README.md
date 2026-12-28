# Design and performance evaluation of a configurable RV32I processor for resource-constrained edge computing

## When does forwarding pay off?

The three designs share [one execution unit](rtl/rv32_core.sv). The two pipelines resolve branches in execute and allow decode to see writes from writeback on the same clock edge. The forwarding design also sends results from the memory and writeback stages to the ALU inputs. A dependent instruction immediately after a load still stalls for one cycle.

The experiment holds instruction streams, input bytes and memory capacity constant. Two addition workloads isolate register dependencies. Two small image kernels test byte loads, branches and stores. All data is synthetic.

## FPGA results

| Metric | Single-cycle | Interlocked pipeline | Forwarding pipeline |
| --- | ---: | ---: | ---: |
| Median routed Fmax (MHz) | 28.90 | 62.81 | 53.87 |
| Range across seeds (MHz) | 28.57 to 30.06 | 61.76 to 64.06 | 53.27 to 54.96 |
| LUT4 count before packing | 5,627 | 3,453 | 3,535 |
| Flip-flops | 1,127 | 1,420 | 1,420 |
| 18 kbit RAM blocks | 1 | 2 | 2 |
| Power (W) | Unmeasured | Unmeasured | Unmeasured |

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

See the [memory interface and hazard rules](rtl/README.md), [benchmark inputs and cycle counts](bench/results.csv), [routing setup and power protocol](fpga/README.md), [per-seed route results](fpga/routes.csv) and [throughput calculations](fpga/throughput.csv). The switching traces stay in the ignored build directory. A calibrated power model or rail measurements are still required for a power comparison.
