"""Synthesize and route four configurations on the same ECP5."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build" / "ecp5"
NAMES = ["single", "stall", "forward", "selective"]


def run(tool, args, log):
    exe = shutil.which("yowasp-" + tool) or shutil.which(tool)
    if not exe:
        raise SystemExit(f"Missing {tool}. See research/fpga/README.md")
    with log.open("w") as out:
        result = subprocess.run([exe, *args], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(log.read_text(errors="replace")[-1800:])


def implement(variant):
    name = NAMES[variant]
    folder = BUILD / name
    folder.mkdir(parents=True, exist_ok=True)
    prefix = folder.relative_to(ROOT).as_posix()
    script = ("read_verilog -sv research/rtl/rv32_core.sv research/fpga/system.sv; "
              f"chparam -set VARIANT {variant} system_top; "
              f"synth_ecp5 -top system_top -json {prefix}/net.json; check -assert")
    if not args.reuse_netlist:
        print("Synthesizing", name, flush=True)
        run("yosys", ["-p", script], folder / "synth.log")
    for seed in args.seeds:
        print("Routing", name, seed, flush=True)
        run("nextpnr-ecp5", ["--25k", "--package", "CABGA381", "--speed", "6",
            "--seed", str(seed), "--freq", "40", "--timing-allow-fail",
            "--lpf-allow-unconstrained", "--json", f"{prefix}/net.json",
            "--report", f"{prefix}/report-{seed}.json"],
            folder / f"route-{seed}.log")
        report = json.loads((folder / f"report-{seed}.json").read_text())
        print(name, seed, report["fmax"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--reuse-netlist", action="store_true", help="reuse an existing netlist for new seeds only")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--variants", type=int, nargs="+", default=[0, 1, 2, 3])
    args = parser.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(implement, args.variants))
