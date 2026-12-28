# FPGA comparison

Each run uses the same [system wrapper](system.sv), 1 KiB instruction bank and 1 KiB data bank. Only the `VARIANT` parameter changes. The top-level ports let a testbench load both memories at runtime. Synthesis cannot specialize the design for one benchmark.

## Repeat the runs

From the repository root, with Icarus Verilog on PATH, run the commands below in a Python 3.12 virtual environment.

```sh
python -m pip install -r research/fpga/requirements.txt
python research/bench/run.py
python research/fpga/route.py --jobs 3
python research/fpga/summarize.py
```

Use `--jobs 1` to lower peak memory use. Yosys 0.72 synthesizes one netlist per variant. nextpnr-ecp5 0.11.1 places and routes each with seeds 1, 2 and 3 on an LFE5U-25F, CABGA381, speed grade 6. The target is 40 MHz. The script permits negative slack so a missed target still yields a report. Avoid `--reuse-netlist` after any RTL change.

The raw logs and timing reports go to `build/ecp5/<variant>/`. The summary uses the final routed frequency from each JSON report, not the preliminary placement estimate. The clocks refer to internal register paths. I/O pins are unconstrained. These runs establish neither board timing nor a safe operating clock for a particular PCB.

## Interpreting the tables

- [critical.csv](critical.csv) gives the final internal path endpoints, logic and routing delays for each placement. Delays are rounded to 0.01 ns in nextpnr logs.
- [routes.csv](routes.csv) records all twelve placements. LUT4 is nextpnr's total before packing, including carry and distributed RAM. The packed combinational cell count is a separate metric. FF and block RAM counts use the final utilization report.
- [throughput.csv](throughput.csv) combines the median clock estimate with [RTL cycle counts](../bench/results.csv). Estimated microseconds equal cycles divided by MHz. Estimated millions of items per second equal items times MHz divided by cycles. The two addition kernels count increments, frame SAD counts pixel pairs and the filter counts output samples.
- A run starts after loading both banks and ends at the last retirement. The 512 loader edges and the final EBREAK trap are excluded. Each design runs at its own estimated clock for the projections. At a common clock, compare the raw cycle counts instead.

The address inputs select words with bits 9 through 2. Larger addresses wrap. The benchmarks stay within one KiB per bank. Hold reset high and assert load to program a word on each rising edge. Use data_bank=0 for code and 1 for data. Release reset with load low. The wrapper latches the last write to a register other than x0 in `result`. It sets `done` and captures `cause` on a trap.

## Power measurement

No board or calibrated device power model was used. For a repeatable hardware comparison, assign pins for one target board and run all designs at the same verified clock and supply settings. Capture each FPGA rail with synchronized voltage and current samples. Record the idle baseline separately. Trigger the active window at reset release and stop one clock before the rising edge that asserts `done` for the supplied workloads. Report the average sum of rail powers and the integrated energy divided by the item count. Include the instrument resolution and repeated runs. Report loader costs separately if they matter to the application.

The [benchmark runner](../bench/README.md) can save switching traces. For a model-based estimate, document the clock, operating conditions, mapping and activity coverage in the [Lattice power flow](https://www.latticesemi.com/api/document/download?id=50482). Keep such estimates separate from measurements.
