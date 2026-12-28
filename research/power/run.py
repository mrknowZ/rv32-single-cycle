"""Map the four cores, simulate the mapped gates and run OpenSTA."""
from pathlib import Path
import csv
from hashlib import sha256
import os
import re
import shlex
import shutil
import subprocess
import sys
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = ROOT / "build" / "power"
LIB = BUILD / "cells.lib"
URL = "https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD-flow-scripts/c5889f0f87da601430c87398f5d718815942ba60/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib"
SHA = "8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1"
NAMES = ["single", "stall", "forward", "selective"]


def run(cmd, log, cwd=ROOT):
    with log.open("w") as output:
        proc = subprocess.run(cmd, cwd=cwd, stdout=output, stderr=subprocess.STDOUT, timeout=600)
    text = log.read_text(errors="replace")
    if proc.returncode:
        raise RuntimeError(f"{log}: {text[-1200:]}")
    return text


def prepare():
    BUILD.mkdir(parents=True, exist_ok=True)
    if not LIB.exists():
        urllib.request.urlretrieve(URL, LIB)
    if sha256(LIB.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected Liberty checksum")
    subprocess.run([sys.executable, "research/bench/run.py", "--images", "build/power/images"],
                   cwd=ROOT, check=True)
    yosys = shutil.which("yowasp-yosys") or "yosys"
    run([yosys, "-p", "read_liberty -ignore_miss_func -ignore_miss_dir "
         "-ignore_miss_data_latch build/power/cells.lib; "
         "write_verilog -noattr build/power/cells.v"], BUILD / "models.log")
    for variant, name in enumerate(NAMES):
        script = ("read_verilog -sv research/rtl/rv32_core.sv; "
                  f"chparam -set VARIANT {variant} rv32_core; "
                  "synth -top rv32_core -flatten -noabc; "
                  "dfflibmap -liberty build/power/cells.lib; "
                  "abc -liberty build/power/cells.lib; "
                  "clean; splitnets; clean; "
                  f"write_verilog -noattr -noexpr -nodec build/power/{name}.v")
        print("Mapping", name, flush=True)
        run([yosys, "-p", script], BUILD / f"{name}.log")


def simulate():
    # Set non-reset pipeline payload flops to a reproducible binary state.
    # This only affects the functional simulation model, not the mapped netlist.
    models = (BUILD / "cells.v").read_text()
    start = models.index("module DFF_X1(")
    end = models.index("endmodule", start)
    (BUILD / "simcells.v").write_text(models[:end] +
        "  initial begin IQ = 0; _0_ = 0; end\n" + models[end:])
    for name in NAMES:
        run(["iverilog", "-g2012", "-s", "power_tb", "-o", BUILD / f"{name}.vvp",
             BUILD / "simcells.v", BUILD / f"{name}.v", HERE / "power_tb.sv"],
            BUILD / f"compile-{name}.log")
    for row in benchmarks():
        name = row["variant"]
        case = row["workload"]
        folder = BUILD / f"{case}-{name}"
        folder.mkdir(exist_ok=True)
        for file in ("program.hex", "input.hex"):
            shutil.copyfile(BUILD / "images" / case / file, folder / file)
        log = run(["vvp", BUILD / f"{name}.vvp", "+cycles=" + row["cycles"]],
                  folder / "simulation.log", folder)
        if f"COMPLETE {row['cycles']} {row['retired']}\n" not in log:
            raise ValueError(f"Retirement mismatch in {folder}")
        memory = b"".join(bytes.fromhex(line)[::-1] for line in
                          (folder / "output.hex").read_text().splitlines()
                          if not line.startswith("//"))
        if sha256(memory).hexdigest() != row["signature"]:
            raise ValueError(f"Memory mismatch in {folder}")
        print("Verified", case, name, flush=True)


def benchmarks():
    with (HERE.parent / "bench" / "results.csv").open() as f:
        rows = list(csv.DictReader(f))
    expected = {(case, name) for case in ("chain", "independent", "frame_sad", "smooth3")
                for name in NAMES}
    if len(rows) != len(expected) or {(r["workload"], r["variant"]) for r in rows} != expected:
        raise ValueError("Run research/bench/run.py to refresh all four variants")
    return rows


def normalize(folder, cycles):
    # The VCD reader uses the last absolute timestamp as its denominator.
    start = None
    with (folder / "active.vcd").open() as src, (folder / "window.vcd").open("w", newline="\n") as out:
        for line in src:
            if line.startswith("#"):
                end = int(line[1:])
                if start is None:
                    start = end
                line = f"#{end-start}\n"
            out.write(line)
    if start != 400000 or end - start != cycles * 100000:
        raise ValueError(f"Wrong active interval in {folder}")


def analyze():
    rows = []
    for row in benchmarks():
        name, case = row["variant"], row["workload"]
        folder = BUILD / f"{case}-{name}"
        cycles, items = int(row["cycles"]), int(row["items"])
        normalize(folder, cycles)
        (folder / "run.tcl").write_text(f"set ::env(CORE) {name}\nsource ../../../research/power/power.tcl\n")
        sta = shlex.split(os.environ.get("STA", "sta"))
        text = run([*sta, "-no_init", "-exit", "run.tcl"], folder / "power.log", folder)
        if "Error:" in text or "Warning:" in text or not re.search(r"^unannotated\s+0\s*$", text, re.M):
            raise ValueError(text[-1600:])
        pins = int(re.search(r"^vcd\s+(\d+)", text, re.M)[1])
        if pins < 10000:
            raise ValueError("Incomplete annotation")
        values = re.search(r"^Total\s+(.+)", text, re.M)[1].split()[:4]
        internal, switching, leakage, total = [float(x)*1000 for x in values]
        if abs(internal+switching+leakage-total) > 1e-5 or total <= 0:
            raise ValueError(values)
        rows.append(dict(workload=case, variant=name, cycles=cycles, items=items,
                         pins=pins, internal_mw=f"{internal:.7f}", switching_mw=f"{switching:.7f}",
                         leakage_mw=f"{leakage:.7f}", total_mw=f"{total:.7f}",
                         nj_per_item=f"{total*cycles/10/items:.6f}"))
        print(case, name, f"{total:.5f} mW", flush=True)
    with (HERE / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    prepare()
    simulate()
    analyze()
    subprocess.run([sys.executable, HERE / "chart.py"], check=True)
