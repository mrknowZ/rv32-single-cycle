# Novelty assessment

**The experiment measures the cost of removing WB-to-EX forwarding while keeping MEM-to-EX forwarding.** The architecture and the performance inequality are established ideas. This targeted review does not establish priority for the experimental method.

## Closest comparisons

| Prior work | What was already demonstrated | Consequence for this paper |
| --- | --- | --- |
| [Yiannacouras, Steffan and Rose, 2007](https://doi.org/10.1109/TCAD.2006.887921) | SPREE varied forwarding for neither, one or both source operands and examined benchmark-dependent FPGA performance. | A workload-dependent forwarding benefit alone is insufficient as a novelty claim. |
| [Kavvadias and Nikolaidis, 2009](https://doi.org/10.1016/j.micpro.2009.07.002) | ByoRISC explored scalable bypassing and the tradeoff between cycle count and achievable clock. | The speedup calculation follows directly from standard execution time analysis. |
| [Shrivastava et al., 2006](https://doi.org/10.1109/TVLSI.2006.878468) | Partial bypassing makes hazard penalties depend on the current pipeline state. | The distance-two experiment quantifies shared waits on this particular core. Partial bypassing itself predates this work. |
| [Ripes](https://github.com/mortbopet/Ripes/blob/master/src/processorregistry.cpp) and [VexRiscv](https://github.com/SpinalHDL/VexRiscv#hazardsimpleplugin) | Ripes provides different pipeline and hazard configurations. VexRiscv exposes configurable bypass sources. | Switching between four configurations is useful for teaching and replication. It does not establish a new processor architecture. |
| [Miyazaki et al., 2020](https://doi.org/10.1587/transinf.2020PAP0015) | RVCoreP optimized a five-stage FPGA RISC-V design and evaluated it on hardware. | Board validation and comparison with an independent implementation would strengthen the timing claims. |
| [Darvishi, 2026](https://doi.org/10.1088/2631-8695/ae660b) | A stage-level timing study examined FPGA and ASIC implementations. | A change in clock frequency alone does not identify which physical path caused it. |

## What can be reproduced here

The adjacent sweep holds instructions and outputs fixed. The distance-two sweep also fixes the number of dependencies and varies their overlap. At 32 distance-two dependencies, rearranging the stream removes 16 stalls in both selective and interlocked pipelines. The full forwarding design needs no stalls in either order.

The selective implementation used 95 more LUT4s and reached a lower median frequency than full forwarding. Each of its three critical paths ended at an execute operand register enable. This points to a timing investigation. It does not prove which logic caused the change.

The RTL schedule runs are deterministic checks. Clock pairings reuse individual placements. Gate estimates exclude memories and the physical clock tree. None of these results establishes how another implementation or board would perform.

## Next experiments

1. Compare a WB-only design and a redesigned selective interlock while holding the memory implementation fixed. Report logic and routing delays for several more placement seeds.
2. Predict lost cycles from traces of held-out compiler-generated kernels. Include simultaneous dependencies, loads and control hazards. Report prediction error and any incorrect design choices.
3. Repeat on a second core and measure energy per output on one physical target. Record rail boundaries, idle power, sampling interval and run-to-run variation.
