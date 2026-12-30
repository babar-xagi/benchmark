#!/usr/bin/env python3
"""Run selected native cases with the reference case IDs and output checks."""
import argparse
import csv
from pathlib import Path
from statistics import median
import subprocess
import tempfile

from cases import cpu, memory, structures, text, numeric, systems, stress
from execute import B, BUILDS, FIELDS, run_case, topology

# The ranges are the native case positions in the reference catalog. Skipping
# unrelated generators keeps small tests independent of the stress cases.
GROUPS = [(1, cpu), (19, memory), (31, structures), (76, text),
          (103, numeric), (139, systems), (179, stress)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", type=int, help="Native case IDs 1–181 (default 1)")
    parser.add_argument("--list", action="store_true", help="List cases without building")
    parser.add_argument("--rounds", type=int, default=4, help="Measured pairs per case, up to 30")
    parser.add_argument("--skip-build", action="store_true", help="Reuse existing native libraries")
    args = parser.parse_args()
    with Path("results/summary.csv").open() as f:
        catalog = {int(r["id"]): r for r in csv.DictReader(f)}
    native = {i for i, r in catalog.items() if r["fn"] != "process"}
    if args.list:
        for i in sorted(catalog):
            r = catalog[i]
            note = "" if i in native else " (full suite only)"
            print(f"{i:3}  {r['category']:14}  {r['family']} · {r['size']}{note}")
        return
    wanted = set(args.ids or [1])
    if not wanted <= native:
        parser.error("Select IDs 1–181. Use bash run.sh for build, startup and binary size.")
    if not 1 <= args.rounds <= 30:
        parser.error("--rounds must be between 1 and 30")
    cpus = topology()[:8]
    if not args.skip_build:
        subprocess.run(["bash", "build.sh"], check=True)
    elif not all((B / file).is_file() for file in ("runner", "blood.so", "zig.so")):
        parser.error("Build first with bash build.sh or omit --skip-build")
    samples = []
    with tempfile.TemporaryDirectory(dir=B) as tmp:
        for (first, generate), end in zip(GROUPS, [x[0] for x in GROUPS[1:]] + [182]):
            pending = wanted.intersection(range(first, end))
            if not pending:
                continue
            for i, d in enumerate(generate(), first):
                if i not in pending:
                    continue
                ref = catalog[i]
                if any(str(d[field]) != ref[field] for field in ("family", "size", "fn", "work", "unit")):
                    raise ValueError(f"Reference catalog mismatch at {i}")
                needed = d["op"] if d["fn"] == "parallel" else 2 if d["fn"] in ("tcp", "unixsock") else 1
                if len(cpus) < needed:
                    parser.error(f"Case {i} needs {needed} available logical CPUs")
                d["id"] = i
                rows = run_case(d, cpus, args.rounds, Path(tmp))
                samples.extend(rows)
                records = [dict(zip(FIELDS, r)) for r in rows]
                print(f"{i}  {d['family']} · {d['size']}  |  {args.rounds} verified pairs")
                for lang in BUILDS:
                    times = [r["ns"] for r in records if r["build"] == lang]
                    print(f"  {lang:5}  median {median(times) / 1e6:.6f} ms")
                pending.remove(i)
                wanted.remove(i)
                if not pending:
                    break
    if wanted:
        raise RuntimeError(f"Missing case IDs {sorted(wanted)}")
    with (B / "selected.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(samples)
    print("Raw measurements saved to .bench/selected.csv")


if __name__ == "__main__":
    main()
