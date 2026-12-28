# Cycle benchmarks

From the repository root, run `python research/bench/run.py` with Python 3,
`iverilog` and `vvp` on PATH. The runner rebuilds all three variants and writes
[results.csv](results.csv) only after all 12 runs pass. No assembler is required.
[workloads.py](workloads.py) generates the instruction words, input bytes and
expected memory contents.

## Inputs and checks

| Kernel | Work per invocation | Expected output |
| --- | --- | --- |
| `chain` | Increment one accumulator 128 times | Eight words starting at address 0, first word 128 and the rest zero |
| `independent` | Distribute 128 increments across eight accumulators | Eight words equal to 16 |
| `frame_sad` | Sum absolute differences of two synthetic 8 x 8 grayscale blocks at byte offsets 0 and 64 | Word 5312 at byte offset 128 |
| `smooth3` | Filter 66 synthetic input bytes using `(a + 2*b + c + 2) >> 2` on consecutive triples | 64 output bytes starting at byte offset 128 |

Both addition tests issue eight initializations, 128 increments and eight stores.
Their dependency patterns differ while the instruction counts match. The frame
kernel branches on the sign of each difference. The filter combines byte loads,
arithmetic dependencies and a byte store on each iteration.

The runner checks the expected instruction count and the PC of the terminating
`EBREAK`. For each retirement, the PC must select the reported instruction
word. The two pipelines must match the single-cycle core's sequence of PCs,
instructions, destination registers and writeback values. Values for x0 are
ignored. The runner compares every byte of data RAM with a Python reference
and records the SHA-256 of the final 1024 bytes in ascending address order.

## Counting cycles

Each variant runs with separate 256-word instruction and data memories.
Reads are combinational and stores commit on rising clock edges. The first
rising edge after reset is cycle 1. The count includes pipeline fill, stalls
and redirects through the last retired instruction. The harness checks that
`EBREAK` signals a breakpoint on the next edge, which is excluded from the CSV.

- `ipc` is the number of retired instructions divided by cycles.
- `items_per_1000_cycles` is `1000 * items / cycles`. An item is one increment,
  one pixel pair or one output sample, depending on the kernel.
- Compare item rates within a kernel. To estimate items per second, multiply
  items per cycle by the clock frequency in Hz for that variant.

The 100 ns testbench period sets the order of simulation events. These cycle
measurements alone cannot determine achievable frequency or power.

For these workloads the runner verifies this cycle identity on every simulation.

```text
cycles = retired + pipeline fill + stall_cycles + 2 * pipeline_redirects
```

Pipeline fill costs four cycles in both five-stage designs. A redirect takes priority
over an apparent dependency on the discarded path. The single-cycle core pays
none of these penalties. These counters live in the testbench, outside the circuit
used for timing and utilization.

## FPGA wrapper check

[bench_tb.sv](bench_tb.sv) simulates [system_top](../fpga/system.sv) beside
the bare core. On every run, it writes 256 code words and 256 data words
through the wrapper's loader while reset is high. The 512 loader cycles are
excluded. The testbench checks both banks before execution, compares fetch
PC, retirement, register writeback, store strobes and trap timing cycle by
cycle, then checks final RAM, `result`, `done` and breakpoint cause 3.

To export identical inputs without running the simulator, use

```sh
python research/bench/run.py --images build/images
```

Each kernel directory contains `program.hex` and `input.hex` with one 32-bit
hex word per line. Load the first line into word address zero. The lowest
byte address corresponds to the least significant byte of each word.

## Switching activity

Run `python research/bench/run.py --activity build/activity` to capture the
wrapper from reset release through the terminal trap. The 10 MHz testbench
clock is common to all variants. These RTL VCDs omit the 512 loader edges,
internal RAM arrays and physical routing glitches. They show switching events
and cannot establish watts or joules.
