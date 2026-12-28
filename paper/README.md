# Selective Operand Forwarding in a Five-Stage RV32I Processor

Ali Sher Haidari, University of Engineering and Technology Taxila, Pakistan

[Five-page author preprint](main.pdf) · [IEEEtran source](main.tex) · [Original figures](figures) · [Prior work](novelty.md)

This manuscript has not been peer reviewed. No board measurements are reported.

## Reproduce the comparisons

The [four-core study](../research/README.md) includes all four kernel tables and the [path delays](../research/fpga/critical.csv) used in the timing discussion. The original [three-core revision](https://github.com/mrknowZ/rv32-single-cycle/tree/af751d13dc577167b5f7b96859fba0563307e0b9) used a different synthesis input. Its first full-forwarding win at 13 pairs moved to six after remapping. Both estimates depend on placement and the chosen clocks.

* [520 adjacent runs](../research/bench/sweep.csv) use 65 pair counts, two orders and four configurations. For either forwarding design, the first winning count is the smallest nonnegative integer strictly above 74 × (interlocked MHz / forwarding MHz − 1).
* [136 distance-two runs](../research/bench/distance.csv) check 17 group counts, two spacings and four configurations. The selective design needs one stall per overlapping group and two per separated group.
* [120 mapped schedule runs](../research/power/sweep.csv) cover three pipelines, both orders and 20 pair counts. Figure 3b uses the packed schedules at counts 0 through 16. The percentage saved is 100 × (1 − candidate energy / interlocked energy).
* [16 mapped kernel runs](../research/power/results.csv) cover four workloads on all four processors. Compare energy per item within each workload. Power comes from a different technology than the FPGA clocks.

## Reproduce the experiments

From the repository root use Python 3.12 with assertions enabled and Icarus Verilog 13.0. Run the scripts from this checkout.

```sh
python research/tests/run.py
python research/bench/run.py
python research/bench/sweep.py
python research/bench/distance.py
```

For a fresh FPGA run, follow the [tool setup](../research/fpga/README.md).

```sh
python -m pip install -r research/fpga/requirements.txt
python research/fpga/route.py --jobs 3
python research/fpga/summarize.py
```

Install [OpenSTA with CUDD and the mapping tools](../research/power/README.md). The first command builds the mapped simulation executables used by the second. Keep the build directory between runs.

```sh
python research/power/run.py
python research/power/pairs.py
```

## Rebuild just the figures and paper

The repository includes the input CSV files. Figures 1 and 2 are diagrams of the RTL paths and cycle schedule. Figures 3 and 4 plot the experimental data. Use Tectonic with Times New Roman installed. The first build needs network access for IEEEtran and the TeX packages.

```sh
python -m pip install matplotlib==3.11.2
python paper/figures.py
cd paper
tectonic main.tex
```

The tables are typeset in the LaTeX source. If you change the experiments, update the tables and numerical discussion as well as regenerating the plots.
