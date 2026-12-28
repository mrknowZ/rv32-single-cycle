# Novelty assessment

**The strongest claim is a controlled measurement of where forwarding starts to pay for its clock cost in this implementation.** The architecture and the performance inequality are established ideas. This targeted review does not establish priority for the experimental method.

## Closest comparisons

| Prior work | What was already demonstrated | Consequence for this paper |
| --- | --- | --- |
| [Yiannacouras, Steffan and Rose, 2007](https://doi.org/10.1109/TCAD.2006.887921) | SPREE varied forwarding for neither, one or both source operands and examined benchmark-dependent FPGA performance. | A workload-dependent forwarding benefit alone is insufficient as a novelty claim. |
| [Kavvadias and Nikolaidis, 2009](https://doi.org/10.1016/j.micpro.2009.07.002) | ByoRISC explored scalable bypassing and the tradeoff between cycle count and achievable clock. | The speedup calculation follows directly from standard execution time analysis. |
| [Ripes](https://github.com/mortbopet/Ripes/blob/master/src/processorregistry.cpp) and [VexRiscv](https://github.com/SpinalHDL/VexRiscv#hazardsimpleplugin) | Ripes provides different pipeline and hazard configurations. VexRiscv exposes configurable bypass sources. | Switching between three configurations is useful for teaching and replication. It does not establish a new processor architecture. |
| [Miyazaki et al., 2020](https://doi.org/10.1587/transinf.2020PAP0015) | RVCoreP optimized a five-stage FPGA RISC-V design and evaluated it on hardware. | Board validation and comparison with an independent implementation would strengthen the timing claims. |
| [Darvishi, 2026](https://doi.org/10.1088/2631-8695/ae660b) | A stage-level timing study examined FPGA and ASIC implementations. | A change in clock frequency alone does not identify which physical path caused it. |

## What can be reproduced here

The sweep preserves the instructions, destination counts, final stores and output while moving adjacent dependencies. It excludes distance-two reuse. This makes the two-cycle stall penalty predictable. The measured inputs to the crossover are the routed clocks and the checked cycle counts. A different clock constraint changes the answer even with the same RTL.

The two orderings coincide at the endpoints. The nine clock combinations reuse six pipeline routes. The 390 RTL runs therefore test a deterministic model rather than providing 390 independent samples. The energy result depends on modeled leakage and excludes memories. A sub-percent advantage at two pairs is too small to support a physical energy claim.

## Strongest follow-up experiment

1. Add a MEM-only bypass and a WB-only bypass. Keep the wrapper, memory mapping and constraints fixed. Report critical paths and resource changes for each configuration.
2. Estimate lost cycles from a trace before running each new configuration. Test those predictions on held-out compiler-generated kernels with loads, branches and distance-two dependencies. Publish prediction error and any incorrect design choices.
3. Repeat on a second core and more placement seeds. Measure energy per output on one physical target with the same clock and memory system. Record idle power, rail boundaries, sampling interval and run-to-run variation.

A useful next research question is whether selective bypassing can recover most of the cycle benefit while preserving the interlocked clock. The current experiment supplies a baseline for that test.
