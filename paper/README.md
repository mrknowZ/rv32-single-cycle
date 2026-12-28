# When Does Operand Forwarding Pay Off in a Five-Stage RV32I Core?

Ali Sher Haidari, University of Engineering and Technology Taxila, Pakistan

[Read the five-page author preprint](main.pdf) | [IEEEtran source](main.tex) | [Original vector figures](figures) | [Prior work and limitations](novelty.md)

This manuscript has not been peer reviewed. The results describe this implementation and these schedules. No board measurements are reported.

## Check the findings

* [390 RTL runs](../research/bench/sweep.csv) cover 65 counts of adjacent dependent pairs, two schedules and three cores. The single-cycle core takes 144 cycles, the interlocked pipeline takes 148 + 2k and the forwarding pipeline takes 148.
* [Nine ECP5 routes](../research/fpga/routes.csv) give median clocks of 62.810127 MHz for interlocking and 53.873505 MHz for forwarding. The first integer above 74 * (62.810127 / 53.873505 - 1) is 13. Using all three clocks from each pipeline yields first wins from 10 to 15. At a common 40 MHz, any positive k favors forwarding.
* [80 gate simulations](../research/power/sweep.csv) cover both pipelines at k = 0 through 16, 32, 48 and 64. At two pairs the estimated saving is below 1%. These are pre-layout Nangate45 estimates at 10 MHz. Multiplying this power by ECP5 execution time would mix two technologies.
* Tables III and IV use the four [benchmark counts and signatures](../research/bench/results.csv), [projected throughput](../research/fpga/throughput.csv) and [power estimates](../research/power/results.csv). For Table IV, divide interlocked cycles by forwarding cycles and multiply by the forwarding-to-interlocked clock ratio for each of the nine pairings.

## Reproduce the experiments

From the repository root use Python 3.12 with assertions enabled and Icarus Verilog 13.0. The [RTL and original experiments](https://github.com/mrknowZ/rv32-single-cycle/tree/2f95440d1df7d0750ff3f95379e9c2bc5b979bf3) precede the schedule sweep. Run the commands below in this checkout, which includes both.

```sh
python research/tests/run.py
python research/bench/run.py
python research/bench/sweep.py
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
