"""Hold the number of distance-two reads fixed and vary their overlap."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from run import VARIANTS, compile_core, write_images, run
from workloads import Workload, imm, store


def case(groups, pattern):
    regs = []
    for g in range(16):
        order = pattern if g < groups else "ABCDABCD"
        regs.extend(1 + 4 * (g % 2) + ord(ch) - ord("A") for ch in order)
    assert not any(a == b for a, b in zip(regs, regs[1:]))
    assert sum(a == b for a, b in zip(regs, regs[2:])) == 2 * groups
    assert [regs.count(i) for i in range(1, 9)] == [16] * 8
    code = [imm(i, 0, 0) for i in range(1, 9)]
    code += [imm(i, i, 1) for i in regs]
    code += [store(i, 0, 4 * (i - 1)) for i in range(1, 9)]
    return Workload(f"gap{groups}", code, bytes(32), (16).to_bytes(4, "little") * 8, 144, 128)


if __name__ == "__main__":
    rows = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        cores = [compile_core(path, i) for i in range(len(VARIANTS))]
        for g in range(17):
            for order, pattern, cost in [("overlap", "ABCDCDAB", 1), ("separate", "ABACBDCD", 2)]:
                program = case(g, pattern)
                write_images(path, program)
                baseline = None
                for core in cores:
                    trace, cycles, stalls, redirects, _ = run(path, core, program, None)
                    if baseline is None:
                        baseline = trace
                    assert trace == baseline and not redirects
                    assert stalls == (cost * g if core.stem in ("selective", "stall") else 0)
                    assert cycles == (144 if core.stem == "single" else 148 + stalls)
                    rows.append([2 * g, order, core.stem, cycles, stalls])
    with Path(__file__).with_name("distance.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["distance_two_pairs", "order", "variant", "cycles", "stall_cycles"])
        writer.writerows(rows)
    print(len(rows), "distance-two simulations passed")
