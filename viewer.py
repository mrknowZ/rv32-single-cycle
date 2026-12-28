"""Render portable, offline views of the simulator's rising-edge CSV."""
import csv
from pathlib import Path

STYLE = """
*{box-sizing:border-box}
body{background:#091321;color:#e6eef9;font:17px 'Segoe UI',sans-serif;
     max-width:1500px;min-width:1100px;margin:auto;padding:32px 52px}
header,nav{display:flex;align-items:center;gap:24px}
header{justify-content:space-between;border-bottom:1px solid #324257;padding-bottom:19px}
strong{font:700 18px Consolas,monospace;letter-spacing:2px;color:#62ead2}
a{color:#98abc6;text-decoration:none;padding:7px 14px}
a.on{background:#19344a;color:#88ffeb;border-radius:6px}
h1{font-size:34px;letter-spacing:-1px;margin:22px 0 5px}
p{color:#9fb6ce;margin:0 0 20px}
table{border-collapse:collapse;width:100%;font:18px Consolas,monospace;text-align:left}
td,th{padding:9px 18px;border-bottom:1px solid #23364c}
th{background:#16293e;color:#adc2dc;font:600 16px 'Segoe UI',sans-serif}
td:first-child{color:#a1b9d5}
tr.hit{background:#103039;color:#70f2d6}
tr:hover{background:#203954}
svg{background:#0d1c2f;width:100%;border-radius:8px}
text{fill:#c9dbec;font:18px Consolas,monospace}
"""

def page(folder, key, title, caption, content):
    links = "".join(
        f'<a class="{"on" if k == key else ""}" href="{k}.html">{label}</a>'
        for k, label in [("execution", "Execution"), ("signals", "Signals")]
    )
    html = f"""<!doctype html><meta charset="utf-8"><title>{title}</title>
<style>{STYLE}</style>
<header><strong>RV32 / SINGLE CYCLE</strong><nav>{links}</nav></header>
<h1>{title}</h1><p>{caption}</p>{content}"""
    (folder / f"{key}.html").write_text(html, encoding="utf-8")


def waveform(rows):
    width = 84
    start = 180
    period = 68
    parts = ['<svg viewBox="0 0 1346 598">']
    for i, row in enumerate(rows):
        x = start + i * width
        if row["branch_sel"] == "1":
            parts.append(f'<rect x="{x}" width="{width}" height="598" fill="#143a40"/>')
        parts.append(f'<path d="M{x} 0V598" stroke="#2b4056" stroke-dasharray="4 5"/>')
        parts.append(f'<text x="{x+42}" y="34" text-anchor="middle">{row["ns"]}</text>')
    parts.append('<text x="20" y="34">Time (ns)</text>')
    for j, signal in enumerate(["pc", "next_pc", "alu", "write", "store", "load", "zero", "branch_sel"]):
        y = 83 + period * j
        parts.append(f'<text x="20" y="{y+6}">{signal}</text>')
        last = None
        for i, row in enumerate(rows):
            x = start + i * width
            value = row[signal]
            if j < 3:
                label = value.lstrip("0") or "0"
                if len(label) > 6:
                    label = label[:2] + ".." + label[-2:]
                parts.append(f'<path d="M{x} {y}l6 -20h72l6 20 -6 20h-72Z" fill="#172f4c" stroke="#7bb8ff"/>')
                parts.append(f'<text x="{x+42}" y="{y+6}" text-anchor="middle"><title>{value}</title>{label}</text>')
            else:
                level = y - 18 if value == "1" else y + 18
                if value == "1":
                    parts.append(f'<rect x="{x}" y="{level}" width="84" height="36" fill="#195050"/>')
                parts.append(f'<path d="M{x} {last or level}V{level}h84" stroke="#58ebce" stroke-width="3" fill="none"/>')
                last = level
    return "".join(parts) + "</svg>"


def render(folder: Path):
    with (folder / "trace.csv").open() as source:
        rows = list(csv.DictReader(source))
    table = ["<table><tr>"] + [
        f"<th>{name}</th>" for name in
        ["Time (ns)", "PC", "Instruction", "ALU result", "Register write", "Memory", "Next PC"]
    ] + ["</tr>"]
    for row in rows:
        write = f'x{row["rd"]} = {row["data"]}' if row["write"] == "1" else "-"
        memory = "LW" if row["load"] == "1" else "SW" if row["store"] == "1" else "-"
        fields = [row["ns"], row["pc"], row["word"], row["alu"], write, memory, row["next_pc"]]
        kind = "hit" if row["branch_sel"] == "1" else ""
        table.append(f'<tr class="{kind}">' + "".join(f"<td>{v}</td>" for v in fields) + "</tr>")
    page(folder, "execution", "Instruction trace",
         "Icarus Verilog / Rising-edge samples / Hexadecimal words / Taken branches highlighted",
         "".join(table) + "</table>")
    page(folder, "signals", "Control signals",
         "First 13 rising edges after reset / Hexadecimal buses / Shaded columns mark taken branches",
         waveform(rows[:13]))
