#!/usr/bin/env python3
"""Refresh the GitHub tables and static charts from the published report.json."""
import argparse
import json
import re
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "research" / "results"
MARKER = "<!-- BEGIN GENERATED BENCHMARKS -->"
END = "<!-- END GENERATED BENCHMARKS -->"
ORDER = (
    "CPU", "Stress", "Matrix", "Math", "Optimization", "SIMD", "Memory",
    "Containers", "Algorithms", "Strings", "Applications", "File I/O",
    "Networking", "Async", "Concurrency", "Scalability", "Build", "Startup",
    "Binary size",
)
CONTEXT = {
    "CPU": "Inputs count iterations for arithmetic and items for conditionals. Four lanes update four independent values per iteration.",
    "Stress": "The long chains depend on the previous result. The image test thresholds a 64 MiB buffer.",
    "Matrix": "Input is the side length of each square FP64 matrix. Tile32 uses 32 × 32 blocks. Each order must return the same matrix.",
    "Math": "Inputs count integer pairs or FP64 elements. The stencil uses three neighboring elements.",
    "Optimization": "These scalar-source loops allow compiler vectorization. Compare each result with the matching explicit vector loop in the SIMD section.",
    "SIMD": "Each explicit vector contains four FP64 lanes. The triad computes A + 3B.",
    "Memory": "Each sequential sum processes 32 MiB of logical traffic. Working set size varies. Dependent loads follow a permutation. Gather inputs count elements.",
    "Containers": "Inputs count items. Growing vector includes dynamic allocation. The other tests use preallocated storage.",
    "Algorithms": "Input is the number of items or the sieve upper bound. Heapsort covers three input distributions.",
    "Strings": "Inputs are byte lengths. UTF-8 counting uses valid text. Literal search counts occurrences of the lowercase string get.",
    "Applications": "These kernels process deterministic text, records and byte images. Parsing covers the specified input formats.",
    "File I/O": "Each input lists total payload and chunk size. Opening, truncation, verification and durable storage flushes are outside timing.",
    "Networking": "Payload bytes × round trips over an established local connection. A single request measures round-trip latency. A batch measures total elapsed time.",
    "Async": "A single nonblocking pump processes 256-byte Unix datagrams across the specified lanes.",
    "Concurrency": "Each worker performs 400,000 updates. Total work grows with the worker count.",
    "Scalability": "All worker counts share eight chains of 300,000 updates each. This keeps total work fixed.",
    "Build": "New projects use fresh local directories. Warm rebuilds reuse caches. Global toolchain caches remain available.",
    "Startup": "Launch through exit includes process dispatch, loading and capture of the same six bytes of output.",
    "Binary size": "One measurement per stripped ELF executable. The smaller file wins. A sampling interval does not apply.",
}


def slug(name):
    return name.lower().replace("/", "").replace(" ", "-")


def label(row):
    value = re.sub(r"\b(\d{4,})\b", lambda m: f"{int(m[0]):,}", row["size"])
    return value.replace("1 workers", "1 worker").replace("1 lanes", "1 lane")


def workload(row):
    return row["family"].replace("~100%", "≈100%")


def value(row, lang):
    if row["category"] == "Binary size":
        return row[lang]["bytes"]
    return row[lang]["median_ns"] / 1e6


def number(row, lang):
    v = value(row, lang)
    return f"{v:,}" if row["category"] == "Binary size" else f"{v:,.5f}"


def interval(row):
    return " – ".join(f"{x:.3f}" for x in row["ci"]) if row["ci"] else "N/A"


def plot(name, rows):
    unit = "Stripped bytes" if name == "Binary size" else "Median milliseconds"
    height = 106 + 56 * len(rows)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="{height}" '
        f'viewBox="0 0 1024 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(name)} benchmark results</title>',
        f'<desc id="desc">{unit}. Each pair uses its own scale. Shorter is better.</desc>',
        '<rect width="100%" height="100%" fill="#f6f8fb" rx="14"/>',
        '<g font-family="DejaVu Sans, sans-serif" fill="#172f42">',
    ]

    def text(x, y, title, size=16, weight=400, align="start", color="#172f42"):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{align}" fill="{color}" '
                     f'font-size="{size}" font-weight="{weight}">{escape(title)}</text>')

    colors = {"blood": "#b22b50", "zig": "#007667"}
    text(24, 36, name, 24, 700)
    text(24, 65, unit + " · Shorter is better · Compare bars within each row", 16)
    for x, lang, title in ((732, "blood", "Blood O3"), (871, "zig", "Zig Fast")):
        parts.append(f'<rect x="{x}" y="23" width="16" height="16" fill="{colors[lang]}" rx="3"/>')
        text(x+24, 37, title, 17, 700)
    for index, row in enumerate(rows):
        y = 83 + index*56
        parts.append(f'<path d="M24 {y} H1000" stroke="#d9e3eb"/>')
        text(25, y+33, str(row["id"]), 15, 700, color="#537086")
        text(76, y+23, workload(row), 16, 700)
        text(76, y+43, label(row), 15, color="#405e71")
        peak = max(value(row, lang) for lang in colors)
        for j, (lang, color) in enumerate(colors.items()):
            length = 518 * value(row, lang) / peak
            parts.append(f'<rect x="340" y="{y+10+j*21}" width="{length:.3f}" '
                         f'height="15" rx="2" fill="{color}"/>')
            text(996, y+23+j*21, number(row, lang), 16, 700, "end", color)
    return "\n".join(parts + ["</g>", "</svg>", ""])


def pages(data):
    cats = {r["category"]: r for r in data["categories"]}
    cases = sorted(data["cases"], key=lambda c: c["id"])
    if set(cats) != set(ORDER) or [r["id"] for r in cases] != list(range(1, 186)):
        raise ValueError("Unexpected case catalog. Review the overview before publishing.")
    output = [
        "## Category results", "",
        "Select a category to jump to every test in that group. The last three columns count individual cases.", "",
        "| Category | Cases | Z/B | 95% interval | Category lead | Blood | Zig | Mixed |",
        "|---|---:|---:|---:|---|---:|---:|---:|",
    ]
    for name in ORDER:
        cat = cats[name]
        group = [r for r in cases if r["category"] == name]
        wins = Counter(r["winner"] for r in group)
        if len(group) != cat["count"] or wins != cat["wins"]:
            raise ValueError(name)
        output.append(f"| [{name}](#{slug(name)}) | {len(group)} | {cat['ratio']:.3f} | "
                      f"{interval(cat)} | {cat['winner']} | {wins['Blood']} | {wins['Zig']} | {wins['Mixed']} |")
    output.extend(["", "## All 185 results", "",
                   "Each ID matches the [case selector](#run-a-test) and the [summary CSV](research/results/summary.csv). "
                   "Each chart scales bars within a row. Use the numbers to compare different rows."])
    for name in ORDER:
        rows = [r for r in cases if r["category"] == name]
        rows.sort(key=lambda r: (r["family"], r["id"]))
        unit = "bytes" if name == "Binary size" else "ms"
        path = DATA / "charts" / (slug(name) + ".svg")
        yield path, plot(name, rows)
        image = f"![{name} paired results in {unit} for {len(rows)} {'case' if len(rows)==1 else 'cases'}]({path.relative_to(ROOT).as_posix()})"
        output.extend(["", f"### {name}", "", CONTEXT[name], ""])
        if name in ("Stress", "Matrix", "Scalability"):
            output.append(image)
        else:
            output.extend(["<details>", f"<summary>View {name} chart</summary>", "", image, "", "</details>"])
        output.extend(["", f"| ID | Workload | Input | Blood {unit} | Zig {unit} | Z/B | 95% interval | Lead |",
                       "|---:|---|---|---:|---:|---:|---:|---|"])
        for row in rows:
            output.append(f"| {row['id']} | {workload(row)} | {label(row)} | "
                          f"{number(row,'blood')} | {number(row,'zig')} | "
                          f"{row['ratio']:.3f} | {interval(row)} | {row['winner']} |")
        output.extend(["", "[Categories](#category-results) · [Run a test](#run-a-test)"])
    readme = ROOT / "README.md"
    prefix, marker, tail = readme.read_text().partition(MARKER)
    if not marker or (tail.strip() and END not in tail):
        raise ValueError("Missing README generation markers")
    suffix = tail.partition(END)[2] if END in tail else "\n"
    yield readme, prefix + MARKER + "\n\n" + "\n".join(output) + "\n\n" + END + suffix


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Fail if any rendered file differs")
    args = cli.parse_args()
    report = json.loads((DATA / "report.json").read_text())
    for file, content in pages(report):
        if args.check:
            if file.read_text() != content:
                raise ValueError(f"Stale file: {file}")
        else:
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_text(content)
    print("README and 19 category charts match the 185-case report.")
