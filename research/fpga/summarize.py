"""Combine nextpnr reports and measured workload cycles. No third-party modules."""
import csv
import json
import re
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = ("single", "stall", "forward", "selective")


def collect():
    rows = []
    for name in NAMES:
        folder = ROOT / "build" / "ecp5" / name
        for seed in (1, 2, 3):
            data = json.loads((folder / f"report-{seed}.json").read_text())
            log = (folder / f"route-{seed}.log").read_text(errors="replace")
            if "Program finished normally" not in log:
                raise ValueError(f"Incomplete run for {name} seed {seed}")
            (fmax,) = data["fmax"].values()
            count = data["utilization"]
            lut4 = re.search(r"Total LUT4s:\s+(\d+)/\s*(\d+)", log)
            rows.append(dict(variant=name, seed=seed, target_mhz=fmax["constraint"],
                             fmax_mhz=round(fmax["achieved"], 6),
                             lut4=int(lut4[1]), available=int(lut4[2]),
                             packed_comb=count["TRELLIS_COMB"]["used"],
                             ff=count["TRELLIS_FF"]["used"], bram=count["DP16KD"]["used"]))
    return rows


def save(file, rows):
    with (HERE / file).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def critical_paths():
    """Extract final synchronous path endpoints and delays, excluding I/O paths."""
    rows = []
    for name in NAMES:
        for seed in (1, 2, 3):
            log = (ROOT / "build" / "ecp5" / name / f"route-{seed}.log").read_text(errors="replace")
            path = log.rsplit("Critical path report for clock", 1)[1].split("Critical path report for cross-domain", 1)[0]
            start = re.search(r"clk-to-q\s+[\d.]+\s+[\d.]+ Source (\S+)", path)[1]
            end = re.search(r"setup\s+[\d.]+\s+[\d.]+ Source (\S+)", path)[1]
            logic, routing = re.search(r"([\d.]+) ns logic, ([\d.]+) ns routing", path).groups()
            rows.append(dict(variant=name, seed=seed, start=start, end=end,
                             logic_ns=logic, routing_ns=routing))
    return rows


def combine(rows):
    out = []
    with (HERE.parent / "bench" / "results.csv").open() as f:
        for record in csv.DictReader(f):
            name = record["variant"]
            clocks = [r["fmax_mhz"] for r in rows if r["variant"] == name]
            mhz = median(clocks)
            cycles = int(record["cycles"])
            items = int(record["items"])
            out.append(dict(workload=record["workload"], variant=name, cycles=cycles,
                            items=items, median_mhz=mhz, est_us=round(cycles/mhz, 4),
                            est_mitems_s=round(items*mhz/cycles, 4),
                            est_mips=round(int(record["retired"])*mhz/cycles, 4)))
    return out


if __name__ == "__main__":
    routes = collect()
    save("routes.csv", routes)
    save("critical.csv", critical_paths())
    save("throughput.csv", combine(routes))
