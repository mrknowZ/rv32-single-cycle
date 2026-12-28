"""Compare gate energy on the three pipelines after running the baseline power flow."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import importlib.util
import os
import re
import shlex
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent / "bench"
sys.path.insert(0, str(BENCH))
from sweep import case
from run import write_images

spec = importlib.util.spec_from_file_location("gate", HERE / "run.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def estimate(row):
    k, order, name, cycles, _ = row.values()
    job = gate.BUILD / f"pairs-{k}-{order}-{name}"
    job.mkdir(exist_ok=True)
    program = case(int(k), order == "spread")
    write_images(job, program)
    log = gate.run(["vvp", gate.BUILD / f"{name}.vvp", "+cycles=" + cycles],
                   job / "simulation.log", job)
    assert f"COMPLETE {cycles} 144\n" in log
    ram = b"".join(bytes.fromhex(w)[::-1] for w in
                   (job/"output.hex").read_text().splitlines() if not w.startswith("//"))
    assert ram == program.expected.ljust(1024, b"\0")
    gate.normalize(job, int(cycles))
    (job/"run.tcl").write_text(f"set ::env(CORE) {name}\nsource ../../../research/power/power.tcl\n")
    sta = shlex.split(os.environ.get("STA", "sta"))
    report = gate.run([*sta, "-no_init", "-exit", "run.tcl"], job/"power.log", job)
    if "Warning:" in report or "Error:" in report or not re.search(r"^unannotated\s+0\s*$", report, re.M):
        raise ValueError(report[-1200:])
    fields = re.search(r"^Total\s+(.+)", report, re.M)[1].split()[:4]
    mw = [1000*float(x) for x in fields]
    assert abs(sum(mw[:3])-mw[3]) < 1e-5
    return [k, order, name, cycles, *[f"{x:.7f}" for x in mw], f"{mw[3]*int(cycles)/10/128:.8f}"]


if __name__ == "__main__":
    with (BENCH/"sweep.csv").open() as src:
        rows = [r for r in csv.DictReader(src) if r["variant"] != "single"
                and (int(r["adjacent_pairs"]) <= 16 or int(r["adjacent_pairs"]) % 16 == 0)]
    expected = {(str(k), order, name) for k in [*range(17), 32, 48, 64]
                for order in ("packed", "spread") for name in gate.NAMES[1:]}
    if (len(rows) != len(expected) or
            {(r["adjacent_pairs"], r["order"], r["variant"]) for r in rows} != expected):
        raise ValueError("Run research/bench/sweep.py to refresh all four variants")
    with ThreadPoolExecutor(4) as pool:
        values = list(pool.map(estimate, rows))
    with (HERE/"sweep.csv").open("w", newline="") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        writer.writerow(["pairs","order","variant","cycles","internal_mw","switching_mw",
                         "leakage_mw","total_mw","nj_per_increment"])
        writer.writerows(values)
    print("Verified", len(values), "mapped pipeline runs")
