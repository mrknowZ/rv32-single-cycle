"""Draw the two aligned panels from the gate-level power results."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
with (HERE / "results.csv").open() as f:
    rows = {(r["workload"], r["variant"]): r for r in csv.DictReader(f)}

svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 668" '
       'width="1120" height="668" font-family="Arial,sans-serif" fill="#172840">',
       '<title>Estimated core power and energy at 10 MHz in Nangate45</title>',
       '<rect width="1120" height="668" fill="#ffffff"/>']


def text(x, y, value, size=16, weight=400, align="start"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
               f'text-anchor="{align}">{value}</text>')


def bar(x, y, width, color):
    svg.append(f'<rect x="{x}" y="{y}" width="{width:.3f}" height="15" fill="{color}"/>')


variants = [("single", "Single-cycle", "#29589c"),
            ("stall", "Interlocked", "#b35212"),
            ("forward", "Full bypass", "#007666"),
            ("selective", "Selective", "#71469b")]
kernels = [("chain", "Dependent adds", "increment"),
           ("independent", "Interleaved adds", "increment"),
           ("frame_sad", "Frame difference", "pixel pair"),
           ("smooth3", "Three-tap filter", "output sample")]
text(24, 36, "Core estimates at 10 MHz", 25, 700)
text(24, 62, "Nangate45   /   1.10 V   /   25 °C   /   pre-layout", 16)
for i, (_, label, color) in enumerate(variants):
    bar(460 + 163*i, 29, 19, color)
    text(488 + 163*i, 43, label, 17, 600)

for i, (_, name, item) in enumerate(kernels):
    text(24, 201 + 127*i, name, 18, 600)
    text(24, 225 + 127*i, f"Item = {item}", 15)

for x, key, label, limit in [(219, "total_mw", "Average power (mW)", 0.6),
                              (678, "nj_per_item", "Energy per item (nJ)", 1.4)]:
    text(x, 100, label, 20, 700)
    for n in range(5):
        at = x + 90*n
        text(at, 131, f"{limit*n/4:.2f}", 15, 400, "middle")
        svg.append(f'<path d="M{at} 142V644" stroke="#d4dce5"/>')
    for i, (kernel, _, _) in enumerate(kernels):
        for j, (variant, _, color) in enumerate(variants):
            value = float(rows[kernel, variant][key])
            y = 159 + 127*i + 25*j
            width = value*360/limit
            bar(x, y, width, color)
            text(x + width + 8, y + 13, f"{value:.3f}", 16)

svg.append("</svg>")
(HERE / "comparison.svg").write_bytes(("\n".join(svg) + "\n").encode("utf-8"))
