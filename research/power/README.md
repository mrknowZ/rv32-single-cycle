# Core power estimation

The question here is how the three implementations of [rv32_core](../rtl/rv32_core.sv) compare when mapped to the same standard cells and run at the same clock. The [ECP5 study](../fpga/README.md) uses a different target and includes a memory wrapper. Its frequencies cannot be combined with these power estimates.

## Reproduce the analysis

Use Python 3.12, Icarus Verilog 13.0, [Yosys 0.72](https://github.com/YosysHQ/yosys) and [OpenSTA 2.6.2](https://github.com/The-OpenROAD-Project/OpenSTA/tree/687dcb174683c1ceead365a31f3ae3f30dde8687) with CUDD 3.0.0. Place `iverilog`, `vvp` and `sta` on PATH. In a Python virtual environment, run from the repository root

```sh
python -m pip install yowasp-yosys==0.72.0.0.post1310
python research/bench/run.py
python research/power/run.py
```

The runner prefers `yowasp-yosys` and falls back to `yosys`. Set the `STA` environment variable to override the OpenSTA command. For example, on Windows with OpenSTA on Ubuntu's PATH, use `$env:STA = "wsl.exe -d Ubuntu-22.04 -- sta"` in PowerShell. The flow needs internet access on first use to fetch the [pinned Nangate45 Liberty library](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/blob/c5889f0f87da601430c87398f5d718815942ba60/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib). The script checks its SHA-256 before mapping. The downloaded library, generated netlists, logs and traces remain under `build/power/`.

## Inputs and validation

1. Map each variant of the core to Nangate45 with Yosys and ABC. Use the typical process corner at 1.10 V and 25 °C. Keep the integer register file in the core. The instruction and data banks sit in the testbench.
2. Generate functional cell models from the same Liberty file. Initialize the two internal simulation variables of DFF_X1 to zero before reset. This makes the startup state of otherwise uninitialized pipeline payloads deterministic. The mapped hardware has no added reset circuitry.
3. Run the [gate testbench](power_tb.sv) with a 100 ns period. Exclude four reset cycles and stop after the last retired instruction, before the terminal EBREAK trap is sampled. Compare cycles, retirement count and the entire final data RAM signature to [RTL results](../bench/results.csv). The testbench rejects an early trap or unknown control.
4. Shift the first VCD timestamp to zero and verify the interval equals cycles × 100,000 ps. Analyze every cell instance with [OpenSTA](power.tcl) at 10 MHz. The reports must have zero unannotated pins. Pin counts are 30,265 for single-cycle, 35,975 for interlocked and 36,692 for forwarding. Coverage counts describe annotation, not whether every signal toggled.
5. Read the internal, switching, leakage and total columns in watts. Multiply by 1,000 for mW. Compute **nJ per item = total mW × cycles ÷ 10 ÷ items**. The two addition workloads each perform 128 increments. Frame differences process 64 pixel pairs. The filter produces 64 samples.

The [CSV](results.csv) records all 12 runs. The summary gives each workload equal weight, regardless of execution time. The chart uses the same data. To refresh just the figure, run `python research/power/chart.py`.

![Power in mW and energy per item in nJ for four workloads](comparison.svg)

## Limits

These are pre-layout estimates with a 50 ps input transition, zero external output load and an ideal clock. Timing-free simulation captures functional switching. It cannot account for routed wire capacitance, delay-dependent glitches, clock-tree buffers, pads, external memories, the FPGA fabric or board losses. Cell clock-pin activity is included. Leakage depends on the selected library corner and dominates these low-frequency runs. Small differences between variants may change with implementation and operating conditions.

For actual ECP5 consumption use the [device-specific power protocol](../fpga/README.md#power-measurement). No board wattage or battery-life claim follows from this experiment.
