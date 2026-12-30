#!/usr/bin/env python3
"""Generate static GitHub charts from a full benchmark run."""
from html import escape
from pathlib import Path
import sys

from report import BUILDS, LABELS, collect

COLORS = ("#b62d51", "#4462b3", "#007965")


class Plot:
    def __init__(self, title, subtitle, height):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title description">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="description">{escape(subtitle)}</desc>',
            '<rect width="100%" height="100%" rx="14" fill="#f6f8fb"/>',
            '<g font-family="DejaVu Sans, sans-serif" fill="#142b41">',
        ]
        self.text(26, 36, title, 23, bold=True)
        self.text(26, 64, subtitle, 15)
        for i, name in enumerate(LABELS):
            x = 525 + 144*i
            self.rect(x, 25, 16, 16, COLORS[i])
            self.text(x+24, 39, name, 16, bold=True)

    def rect(self, x, y, w, h, color):
        self.parts.append(f'<rect x="{x}" y="{y:.2f}" width="{w:.2f}" height="{h}" '
                          f'rx="2" fill="{color}"/>')

    def text(self, x, y, label, size=16, anchor="start", bold=False):
        self.parts.append(f'<text x="{x}" y="{y:.2f}" text-anchor="{anchor}" '
                          f'font-size="{size}" font-weight="{700 if bold else 400}">'
                          f'{escape(str(label))}</text>')

    def save(self, path):
        path.write_text("\n".join(self.parts + ["</g>", "</svg>", ""]))


def bars(path, title, units, rows, digits=2):
    plot = Plot(title, units + "  ·  Higher is faster", 92 + 82*len(rows))
    maximum = max(max(row) for row in rows.values())
    for i, (label, values) in enumerate(rows.items()):
        y = 86 + i*82
        plot.rect(26, y-9, 906, 1, "#d6dfe8")
        plot.text(26, y+37, label, 16, bold=True)
        for j, value in enumerate(values):
            width = 621*value/maximum
            plot.rect(222, y+22*j, width, 15, COLORS[j])
            plot.text(round(232+width), y+22*j+13, f"{value:.{digits}f}", 15)
    plot.save(path)


def timeline(path, case):
    times = case["times"]
    count = len(times[BUILDS[0]])
    if count < 2:
        return
    limit = int(max(max(series.values()) for series in times.values()) / 1e9) + 1
    plot = Plot("One billion ALU iterations", "Elapsed seconds per round  ·  Lower is faster", 350)
    for i in range(5):
        plot.rect(75, 90+53*i, 838, 1, "#d6dfe8")
        plot.text(62, 96+53*i, f"{limit*(4-i)/4:g}", anchor="end")
    xs = [round(76+836*i/(count-1)) for i in range(count)]
    for i, x in enumerate(xs):
        if count <= 18 or i in (0, count-1):
            plot.text(x, 328, f"R{i+1}", 15, "middle")
    for build, color in zip(BUILDS, COLORS):
        pts = [(x, 302-212*times[build][r]/1e9/limit) for r,x in enumerate(xs,1)]
        points = " ".join(f"{x},{y:.2f}" for x,y in pts)
        plot.parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>')
        for x,y in pts:
            plot.parts.append(f'<circle cx="{x}" cy="{y:.2f}" r="4.5" fill="{color}" stroke="white"/>')
    plot.save(path)


def main(folder):
    info, cases = collect(folder)
    if info["quick"]:
        raise SystemExit("Use a full run for the README charts.")
    dest = folder / "charts"
    dest.mkdir(exist_ok=True)

    def rates(key):
        return [s["rate"] for s in cases[key]["stats"]]

    bars(dest/"cpu.svg", "CPU arithmetic", "Million updates per second", {
        "Chain · 100M": rates("ALU chained 100,000,000"),
        "Chain · 1B": rates("ALU chained 1,000,000,000"),
        "4 lanes · 400M": rates("ALU 4 lanes 100,000,000"),
        "Division · 30M": rates("u64 division 30,000,000"),
        "FP64 · 100M": rates("FP64 chained 100,000,000"),
    }, digits=1)
    timeline(dest/"billion.svg", cases["ALU chained 1,000,000,000"])
    bars(dest/"memory.svg", "Effective bandwidth", "GB/s of logical traffic, including cache hits", {
        "Scan · 16 KiB": rates("Scan 16 KiB"),
        "Scan · 2 MiB": rates("Scan 2048 KiB"),
        "Scan · 64 MiB": rates("Scan 65536 KiB"),
        "FP64 triad": rates("FP64 triad"),
    })
    bars(dest/"matrix.svg", "FP64 matrix multiplication", "GFLOP/s for square matrices", {
        f"{n} × {n} · {order}": rates(f"Matrix {n} {order}")
        for n in (256, 512) for order in ("IJK", "IKJ", "Tile32")
    })
    base = cases["Parallel x1"]["medians"]
    bars(dest/"scaling.svg", "Parallel speedup", "Multiple of each build’s one-worker throughput", {
        key.removeprefix("Parallel x") + (" worker" if key == "Parallel x1" else " workers"):
        [a/b for a, b in zip(base, case["medians"])]
        for key,case in cases.items() if key.startswith("Parallel x")
    })


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results"))
