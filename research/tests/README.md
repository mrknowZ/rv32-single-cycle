# RV32I regression

From the repository root, run `python research/tests/run.py` with `iverilog` and `vvp` on PATH. Python uses only its standard library. Each run compiles all four variants and launches a fresh simulation per program. The driver creates and removes the temporary ROM images and simulator binaries.

The [RV32I base specification](https://docs.riscv.org/reference/isa/v20240411/unpriv/rv32.html) defines the instructions under test. The Python model executes symbolic operands directly, while the RTL receives independently encoded words. The driver checks each retired PC, instruction word, destination and value. Stores can reach memory before retirement, so it compares the sequence of byte addresses and byte values separately. A trapping instruction must report the expected PC, instruction and cause without retiring.

| Case | Checks |
| --- | --- |
| ALU | All integer arithmetic and logic operations, x0, overflow, repeated writes, FENCE and ECALL |
| Memory | All four byte lanes, halfword lanes, sign extension, negative offsets, load-to-store, load-to-ALU and load-to-branch dependencies |
| Branches | Both outcomes of all six conditions, a negative branch displacement, an untaken misaligned target |
| Links | JAL and JALR link values, clearing target bit 0, using the same register as source and destination, wrong-path stores |
| Eleven fault cases | Misaligned instruction targets and data addresses, unsupported encodings, suppression of younger writes |
| Seed 0x32 | 500 mixed arithmetic, logic and memory operations with a small pool of registers to create dependencies |

The harness uses zeroed 4 KiB RAM, a separate 4 KiB ROM and a 10,000-cycle timeout. It stops at the first trap. Each variant must match 637 retirements, 230 enabled store bytes and 16 traps for these inputs. ECALL and EBREAK count toward mnemonic coverage through their trap events.

## Dependency timing

Eight additional programs per variant check every retirement cycle alongside the architectural results. Each ends in a dependent instruction followed by EBREAK. The producer of a distance-two operand has one intervening instruction before its consumer. The table counts extra cycles beyond instruction count and pipeline fill. The single-cycle case adds zero throughout.

| Consumer or dependency | Interlocked | Full forwarding | MEM-only forwarding |
| --- | ---: | ---: | ---: |
| Adjacent ALU result | 2 | 0 | 0 |
| Distance-two ALU result | 1 | 0 | 1 |
| Adjacent load result | 2 | 1 | 2 |
| Distance-two load result | 1 | 0 | 1 |
| ALU write superseding an older load to the same register | 2 | 0 | 0 |
| Two operands written by the preceding two instructions | 2 | 0 | 2 |
| Store data from the preceding ALU instruction | 2 | 0 | 0 |
| Branch comparison with the preceding ALU result | 2 | 0 | 0 |

For the two-operand case, the MEM-only pipeline waits for the older source. During that wait the newer producer moves to MEM. Its result will be in WB when the consumer reaches EX, so the pipeline must wait a second cycle and read it in decode.

These directed and seeded tests do not certify ISA compliance. They do not check bus timing, concurrent agents, handler execution, or ordering against an external memory system.

The separate [reset test](reset_tb.sv) asserts reset while a store is pending, checks eleven illegal encodings and watches for writes during eight cycles after each trap.
