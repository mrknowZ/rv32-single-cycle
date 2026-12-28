# Four RV32I configurations on ECP5 and Nangate45

[Paper](../paper/main.pdf) · [Method and reproduction commands](../paper/README.md) · [RTL interface](rtl/README.md)

## Which paths are present?

All three pipelines read writeback in decode. The extra paths below feed the execute stage. Stores and branches use the same forwarded operands as arithmetic instructions.

| Configuration | MEM non-load | WB | Adjacent ALU stalls | Distance-two ALU stalls | Adjacent load stalls |
| --- | --- | --- | ---: | ---: | ---: |
| Interlocked | No | No | 2 | 1 | 2 |
| Full | Yes | Yes | 0 | 0 | 1 |
| Selective | Yes | No | 0 | 1 | 2 |

These are isolated producer-consumer cases. Two waits can overlap. Conversely, when a consumer needs both of the preceding results, waiting for the older one can move the newer one beyond the selective bypass. The [timing probes](tests/README.md) check these cases against the RTL.

## Placement sensitivity

| Core | Seed 1 (MHz) | Seed 2 (MHz) | Seed 3 (MHz) | First win over interlocking at median clocks | Range across clock pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single-cycle | 30.55 | 29.59 | 29.24 | Outside pipeline comparison | |
| Interlocked | 59.99 | 57.86 | 59.16 | Reference | |
| Full | 54.24 | 58.37 | 55.26 | 6 adjacent pairs | 1 to 8 |
| Selective | 49.19 | 50.22 | 52.76 | 14 adjacent pairs | 8 to 17 |

[Route records](fpga/routes.csv) · [Critical paths](fpga/critical.csv) · [FPGA method](fpga/README.md)

The median selective path takes 6.50 ns in logic and 13.41 ns in routing. It runs from the MEM destination register to the clock enable on execute operand A. The selective pipeline would need more than 59.25 MHz to beat the median full-forwarding result on the filter. Its best placement reached 52.76 MHz.

## Four workloads

![Cycles, projected ECP5 time and estimated Nangate45 core energy for four designs](../paper/figures/workloads.png)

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

[RTL counts](bench/results.csv) · [Projected throughput](fpga/throughput.csv) · [Internal, switching and leakage power](power/results.csv)

## Cycle accounting

Each pipeline adds four fill cycles, one cycle per data stall and two cycles per redirect to the retirement count. For the selective filter run this gives 706 + 4 + 129 + 2 × 63 = 965 cycles. The single-cycle design retires each nontrapping instruction in one cycle.

The [benchmark guide](bench/README.md) describes the four kernels, the [520 adjacent runs](bench/sweep.csv) and the [136 distance-two runs](bench/distance.csv). The [power guide](power/README.md) explains the separate 10 MHz netlist simulations. The [previous revision](https://github.com/mrknowZ/rv32-single-cycle/tree/af751d13dc577167b5f7b96859fba0563307e0b9) records the original three-configuration builds.
