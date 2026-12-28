# RV32I core interface

[rv32_core.sv](rv32_core.sv) contains the top module and a shared combinational execution unit. Set the integer parameter `VARIANT` at elaboration. The four supported values use the same ports, instruction encodings and memory protocol.

| VARIANT | Organization | First retirement after reset release |
| --- | --- | --- |
| 0 | Single cycle | Edge 1 |
| 1 | Five stages, register interlocks | Edge 5 |
| 2 | Five stages, MEM and WB forwarding to EX | Edge 5 |
| 3 | Five stages, selective MEM forwarding to EX | Edge 5 |

The first edge is the first rising edge with `reset=0`. This assumes the first instruction completes normally.

## Clock and memory

Assert active-high `reset` across a rising edge to clear the PC, registers, valid bits and halt state. Reset gates write strobes and retirement. External memory contents survive unless the wrapper clears them. Register x0 stays zero.

| Port | Direction | Meaning |
| --- | --- | --- |
| `imem_addr` | Out | 32-bit byte address of the fetched instruction. Speculative fetches can be discarded. |
| `imem_rdata` | In | Instruction at that address, available in the same cycle. |
| `dmem_addr` | Out | 32-bit effective byte address, including the low two bits. |
| `dmem_rdata` | In | Entire aligned 32-bit word containing the addressed byte. |
| `dmem_wdata`, `dmem_wstrb` | Out | At the rising edge, strobe bit *i* writes data bits *8i+7* through *8i* to byte lane *i*. |

Both reads are combinational. The core expects little-endian memory and has no ready signal, read enable or external fault input. The data address can change even on non-memory instructions. Use side-effect-free reads. The wrapper defines memory capacity and address mapping. A synchronous block RAM or variable-latency bus needs additional control logic.

For example, `SH` at address 6 selects word 1 and asserts `dmem_wstrb=1100`. A following `LH` at the same address sign-extends bits 31 through 16 of the returned word. A halfword address with bit 0 set traps instead.

## Pipeline dependencies

The five stages are fetch (IF), decode and register read (ID), execute (EX), memory (MEM), and writeback (WB). All three pipelines let ID read a value written in WB on the same edge. The table gives extra cycles for isolated dependencies and control transfers. A distance of two means one independent instruction separates the producer and consumer.

| Situation | Interlocked (1) | Full (2) | Selective (3) |
| --- | ---: | ---: | ---: |
| ALU result used by the next instruction | 2 | 0 | 0 |
| Load result used by the next instruction | 2 | 1 | 2 |
| ALU or load result used at distance two | 1 | 0 | 1 |
| Taken branch or jump with operands ready | 2 | 2 | 2 |
| Untaken branch with operands ready | 0 | 0 | 0 |

A data stall holds the fetch PC and IF/ID register, then inserts a bubble into EX. Only actual source operands participate. Writes to x0 never create a dependency. Variants 2 and 3 forward non-load MEM results to either EX operand, including branch comparisons, JALR bases and store data. Variant 2 also forwards WB results to EX. A matching MEM result takes priority over WB. A load first becomes available in WB.

Variant 3 removes both WB-to-EX paths. If a source depends on an instruction currently in MEM, decode waits for WB unless a younger instruction in EX overwrites the same register. This priority lets consecutive increments of the same register run without bubbles. A load in EX always stalls its immediate consumer until decode can read the result in WB.

Dependencies on different registers can interact. For example, in `addi x1,x0,1`, `addi x2,x0,2`, `add x3,x1,x2`, variant 3 stalls once for x1. During that stall the producer of x2 advances to MEM. Decode must wait one more cycle for x2, giving two stalls in total.

EX resolves a taken branch or jump and discards both younger instructions. FENCE requires no additional delay because the memory interface completes every access in order with no outstanding requests.

## Retirement and traps

Sample outputs at the rising edge before nonblocking assignments update the pipeline. On `retire_valid`, `retire_pc` and `retire_insn` identify the completed instruction. A nonzero `retire_rd` identifies the register receiving `retire_data`. Stores update memory in MEM, one cycle before retirement in the pipelines. Observe store strobes separately from the retirement stream.

On `trap`, `retire_pc` and `retire_insn` identify the faulting instruction and `retire_valid` is low. Older instructions complete. Younger instructions are flushed. The trap lasts one cycle and the core then halts until reset.

| Cause | Condition |
| ---: | --- |
| 0 | Taken control transfer to a non-word-aligned target, after clearing JALR bit 0 |
| 2 | Unsupported or invalid instruction encoding |
| 3 | EBREAK |
| 4 | Misaligned load |
| 6 | Misaligned store |
| 11 | ECALL, using the machine-mode cause value |

The host handles traps. The core has no CSR file, privilege transitions, interrupts or trap return path. FENCE.I and CSR instructions belong to separate extensions and trigger cause 2 here.
