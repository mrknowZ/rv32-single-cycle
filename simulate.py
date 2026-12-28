"""Run from any working directory with Python 3.9+ and Icarus Verilog."""
import argparse
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--trace", action="store_true", help="print the demo waveform as text")
parser.add_argument("--waves", action="store_true", help="save VCD, CSV and HTML traces in build/")
args = parser.parse_args()
if args.waves:
    (root / "build").mkdir(exist_ok=True)
    args.trace = True
top, bench = ("trace_tb", "trace_tb.v") if args.trace else ("core_tb", "core_tb.sv")
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "simulation.vvp"
    subprocess.run(
        ["iverilog", "-g2012", "-Wall", "-s", top, "-o", out,
         *sorted(root.glob("rtl/*.v")), root / "tb" / bench],
        cwd=root, check=True,
    )
    subprocess.run(["vvp", out] + (["+waves"] if args.waves else []), cwd=root, check=True)

if args.waves:
    from viewer import render
    render(root / "build")
