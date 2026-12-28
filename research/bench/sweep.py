"""Reorder the same 128 increments. Count adjacent dependencies exactly."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from run import VARIANTS, compile_core, write_images, run
from workloads import Workload, imm, store

HERE = Path(__file__).resolve().parent
# Every pattern updates four counters twice. Nonadjacent reuse distance >= 3.
PATTERNS = ["ABCDABCD", "AABCDBCD", "AABCDDBC", "AABBDCCD", "AABBCCDD"]


def case(k, spread):
    schedule = []
    for g in range(16):
        pairs = ((g+1)*k//16 - g*k//16 if spread else min(4, max(0, k-4*g)))
        schedule.extend(1 + 4*(g%2) + ord(ch)-65 for ch in PATTERNS[pairs])
    assert sum(a == b for a,b in zip(schedule,schedule[1:])) == k
    assert all(a != b for a,b in zip(schedule,schedule[2:]))
    assert [schedule.count(i) for i in range(1,9)] == [16]*8
    code = [imm(i,0,0) for i in range(1,9)]
    code += [imm(i,i,1) for i in schedule]
    code += [store(i,0,4*(i-1)) for i in range(1,9)]
    return Workload(f"pairs{k}",code,bytes(32),(16).to_bytes(4,"little")*8,144,128)


if __name__ == "__main__":
    rows = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        binaries = [compile_core(path,i) for i in range(len(VARIANTS))]
        for k in range(65):
            for spread in (False, True):
                program = case(k, spread)
                write_images(path,program)
                baseline = None
                for binary in binaries:
                    trace, cycles, stalls, redirects, sig = run(path,binary,program,None)
                    if baseline is None:
                        baseline = trace
                    assert trace == baseline and redirects == 0
                    assert stalls == (2*k if binary.stem == "stall" else 0)
                    rows.append([k,"spread" if spread else "packed",binary.stem,cycles,stalls])
    with (HERE/"sweep.csv").open("w",newline="") as out:
        writer = csv.writer(out,lineterminator="\n")
        writer.writerow(["adjacent_pairs","order","variant","cycles","stall_cycles"])
        writer.writerows(rows)
    print(len(rows), "simulations passed")
