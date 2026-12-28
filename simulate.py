"""Run from any working directory with Python 3.9+ and Icarus Verilog."""
import argparse
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--trace", action="store_true", help="print the demo waveform as text")
args = parser.parse_args()
top, bench = ("trace_tb", "trace_tb.v") if args.trace else ("core_tb", "core_tb.sv")
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "simulation.vvp"
    subprocess.run(
        ["iverilog", "-g2012", "-Wall", "-s", top, "-o", out,
         *sorted(root.glob("rtl/*.v")), root / "tb" / bench],
        cwd=root, check=True,
    )
    subprocess.run(["vvp", out], cwd=root, check=True)
