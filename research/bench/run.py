"""Rebuild all four cores, check their runs, and write results.csv."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from workloads import workloads

HERE = Path(__file__).resolve().parent
VARIANTS = ("single", "stall", "forward", "selective")
EBREAK = 0x00100073


def compile_core(tmp, index):
    target = tmp / (VARIANTS[index] + ".vvp")
    rtl = HERE.parent / "rtl"
    subprocess.run(["iverilog", "-g2012", "-s", "bench_tb",
                    f"-Pbench_tb.VARIANT={index}", "-o", target, "-I", rtl,
                    *sorted(rtl.glob("*.sv")), HERE.parent / "fpga" / "system.sv",
                    HERE / "bench_tb.sv"],
                   cwd=tmp, check=True)
    return target


def write_images(tmp, case):
    program = case.code + [EBREAK] * (256 - len(case.code))
    (tmp / "program.hex").write_text("".join(f"{v:08x}\n" for v in program))
    data = case.initial.ljust(1024, b"\0")
    (tmp / "input.hex").write_text("".join(
        data[i:i+4][::-1].hex() + "\n" for i in range(0, 1024, 4)))


def run(tmp, binary, case, activity):
    trace = []
    end_pc = None
    cycles = 0
    proc = subprocess.run(["vvp", binary] + (["+activity"] if activity else []), cwd=tmp, stdout=subprocess.PIPE,
                          timeout=30, text=True)
    if proc.returncode:
        raise RuntimeError(proc.stdout)
    for line in proc.stdout.splitlines():
        fields = line.split()
        if line.startswith("R "):
            cycles = int(fields[1])
            pc, word, rd, value = (int(x, 16) for x in fields[2:])
            if pc % 4 or pc >= len(case.code)*4 or case.code[pc//4] != word:
                raise ValueError(f"Unexpected retirement at PC {pc:#x}")
            trace.append((pc, word, rd, value))
        elif line.startswith("END "):
            end_pc = int(fields[1], 16)
            stalls, redirects = map(int, fields[3:])
            fill = 0 if binary.stem == "single" else 4
            if cycles != len(trace) + fill + stalls + 2 * redirects:
                raise ValueError(f"Unaccounted cycles in {binary.stem}/{case.name}")
            if int(fields[2]) != cycles + 1:
                raise ValueError(f"EBREAK did not follow the last retirement at {cycles}")
    if end_pc != len(case.code)*4 or len(trace) != case.retired:
        raise ValueError(f"{binary.stem}/{case.name}: stopped at {end_pc}, "
                         f"retired {len(trace)}, expected {case.retired}")
    words = (tmp / "output.hex").read_text().splitlines()
    result = b"".join(bytes.fromhex(w)[::-1] for w in words if not w.startswith("//"))
    expected = case.expected.ljust(1024, b"\0")
    if len(result) != len(expected):
        raise ValueError(f"Unexpected RAM size {len(result)}")
    if result != expected:
        offset = next(i for i in range(1024) if result[i] != expected[i])
        raise ValueError(f"{binary.stem}/{case.name}: byte {offset} has "
                         f"{result[offset]}, expected {expected[offset]}")
    if activity:
        activity.mkdir(parents=True, exist_ok=True)
        (activity / f"{case.name}-{binary.stem}.vcd").write_bytes((tmp / "active.vcd").read_bytes())
    return trace, cycles, stalls, redirects, sha256(result).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, metavar="DIR",
                        help="export program.hex and input.hex per workload and exit")
    parser.add_argument("--activity", type=Path, metavar="DIR",
                        help="capture one active-window VCD per run")
    args = parser.parse_args()
    if args.images:
        for case in workloads():
            folder = args.images / case.name
            folder.mkdir(parents=True, exist_ok=True)
            write_images(folder, case)
        return

    rows = []
    with TemporaryDirectory() as path:
        tmp = Path(path)
        cores = [compile_core(tmp, i) for i in range(len(VARIANTS))]
        for case in workloads():
            write_images(tmp, case)
            reference = None
            for binary in cores:
                trace, cycles, stalls, redirects, signature = run(tmp, binary, case, args.activity)
                if reference is None:
                    reference = trace
                if trace != reference:
                    i = next(j for j, pair in enumerate(zip(trace, reference))
                             if pair[0] != pair[1])
                    raise ValueError(f"{binary.stem}/{case.name}, retirement {i}: "
                                     f"{trace[i]} != single {reference[i]}")
                rows.append((case.name, binary.stem, len(trace), cycles, stalls, redirects,
                             f"{len(trace)/cycles:.6f}", case.items,
                             f"{1000*case.items/cycles:.6f}", signature))
                print(f"{case.name:12} {binary.stem:8} {len(trace):4} retired "
                      f"{cycles:5} cycles  {len(trace)/cycles:.4f} IPC")
    with (HERE / "results.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["workload", "variant", "retired", "cycles", "stall_cycles", "pipeline_redirects", "ipc",
                         "items", "items_per_1000_cycles", "signature"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
