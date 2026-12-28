# Verification record

## Address aliasing in the original program

The original program writes 15 to byte address 5 and reads from byte address 4. The archived memory discards both low address bits, so both operations select word 1. Checking only the loaded value would miss the problem.

The original BEQ at PC 0x14 has a displacement of +4. Taken and untaken branches both reach 0x18, so the trace cannot distinguish them. The demo now uses +8 and checks that x5 stays zero.

| Observation | vivado-baseline | Current demo |
| --- | --- | --- |
| Store and load addresses | 5 and 4 | 4 and 4 |
| Next PC after 0x14 | 0x18 regardless of equality | 0x1c on equality |
| End of program | Undefined fetch at 0x18 | Self-branch at 0x34 |

## Method and results

Local simulation used Icarus Verilog 13.0 on Windows with Python 3.12.10. The testbench samples on falling edges after rising-edge writes. Four-state comparisons treat unknown results as failures. The testbench drives a 10 ns clock.

| Directed check | Expected outcome | Result |
| --- | --- | --- |
| ADDI, ADD, SW, LW | x1, RAM word 1 and x4 all equal 15 | Pass |
| SUB, AND, OR, negative immediate | x6 = 5, x7 = 0, x8 = 15, x9 = 0xffffffff | Pass |
| Forward, untaken, stationary and backward BEQ | 0x14 to 0x1c, 0x2c to 0x30, 0x34 to itself, 0x1c to 0x18 in phase two | Pass |
| Reset and x0 | Writes inhibited during reset, x0 stays zero | Pass |
| Invalid data addresses | Misaligned accesses and an out-of-range store preserve state | Pass |
| Unsupported XOR, MUL, SB and BNE | No unintended register, memory or control-flow change | Pass |
| Signed immediate extremes and wraparound | -2048 and 2047 sign-extend correctly, adding one to 0xffffffff gives zero | Pass |
| RAM boundary | Store and load at 4092 succeed, a load at 4096 preserves x13 | Pass |
| Misaligned BEQ and bitwise AND | A +2 target falls through, AND with all ones preserves 0xfffff800 | Pass |

The phases share state. Phase two replaces ROM words under reset and reads the register and RAM values from phase one. Phase three uses x9 = -1 from the demo to check wraparound. Run all three phases together.

## Reproduce the baseline

From the main checkout, use a separate worktree. The following commands use a POSIX shell.

```sh
git worktree add --detach ../rv32-baseline vivado-baseline
cd ../rv32-baseline
iverilog -g2012 -s RISC_V_TOP_TB -o baseline.vvp rtl/*.v tb/*.v
vvp baseline.vvp
```

The short memory image warning and undefined instructions after the sixth word are expected in this run.

## Provenance

The baseline contains eight Verilog modules, the testbench and the hex image from the Vivado source directories. Generated simulation databases, vendor caches and unrelated reading material are excluded.

Source archive SHA-256

```text
0589462016e1a1d2972215ea45f3f9169c498ba524278c2419e475efca160d8e
```
