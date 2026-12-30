#!/usr/bin/env python3
"""Summarise completed runs. No compiler or third party tools required."""
import csv
import html
import json
import sys
from pathlib import Path
from statistics import median, quantiles

BUILDS = ("blood", "ReleaseSafe", "ReleaseFast")
LABELS = ("Blood O3", "Zig Safe", "Zig Fast")


def collect(folder):
    info = json.loads((folder / "machine.json").read_text())
    cases = {}
    with (folder / "samples.csv").open() as f:
        for row in csv.DictReader(f):
            case = cases.setdefault(row["case"], dict(unit=row["unit"], work=int(row["work"]),
                                    result=row["result"], times={k: {} for k in BUILDS}))
            times = case["times"][row["build"]]
            r = int(row["round"])
            if r in times or row["result"] != case["result"] or int(row["ns"]) <= 0:
                raise ValueError(f"Bad sample {row}")
            times[r] = int(row["ns"])
    for case in cases.values():
        case["stats"] = []
        for name in BUILDS:
            runs = case["times"][name]
            if set(runs) != set(range(1, info["rounds"]+1)):
                raise ValueError("Missing measurements")
            ns = list(runs.values())
            mid = median(ns)
            lo, _, hi = quantiles(ns, n=4, method="inclusive") if len(ns)>1 else [mid]*3
            factor = 1000 if case["unit"].startswith("M ") else 1
            case["stats"].append(dict(median_ms=mid/1e6, q1_ms=lo/1e6, q3_ms=hi/1e6,
                                      min_ms=min(ns)/1e6, max_ms=max(ns)/1e6,
                                      rate=case["work"]*factor/mid))
        b, s, f = [v["median_ms"] for v in case["stats"]]
        case["ratios"] = [s/b, f/b]
        case["medians"] = [b, s, f]
        case["pair_wins"] = [sum(t < case["times"][name][r] for r,t in case["times"]["blood"].items())
                             for name in BUILDS[1:]]
    return info, cases


def classify(ratio, wins, rounds, rival):
    if rounds < 3:
        return "Smoke test"
    if ratio >= 1.05 and wins >= rounds*0.75:
        return f"Blood {ratio:.2f}×"
    if 1/ratio >= 1.05 and rounds-wins >= rounds*0.75:
        return f"{rival} {1/ratio:.2f}×"
    return "Close / mixed"


def summary(folder, info, cases):
    rows = []
    with (folder / "summary.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["case", "build", *next(iter(cases.values()))["stats"][0],
                         "unit", "speed_vs_blood", "speed_vs_one_worker"])
        for label, case in cases.items():
            for i, stats in enumerate(case["stats"]):
                scale = ""
                if label.startswith("Parallel"):
                    scale = round(cases["Parallel x1"]["medians"][i] / stats["median_ms"], 4)
                writer.writerow([label, BUILDS[i], *(round(v, 6) for v in stats.values()),
                                 case["unit"], round(case["medians"][0]/stats["median_ms"], 5), scale])
            cells = [label, *(f"{v:.3f}" for v in case["medians"])]
            for ratio, wins, rival in zip(case["ratios"], case["pair_wins"], ["Safe", "Fast"]):
                cells.append(classify(ratio, wins, info["rounds"], rival))
            rows.append("| " + " | ".join(cells) + " |")
    title = "Quick validation" if info["quick"] else "Native CPU benchmarks"
    head = f"""# {title}

{info['cpu']} · {info['started'][:10]} UTC · {info['rounds']} timed rounds after warmup

{info['blood']} · Zig {info['zig']} · {info['system']}

Median elapsed milliseconds. Lower wins. Last two columns compare Blood with each Zig mode.
A lead needs at least 5% higher median throughput and a lower time in at least 75% of rounds.
This descriptive rule is not a significance test. Quick runs are only for validation.

| Workload | Blood O3 | Zig Safe | Zig Fast | vs Safe | vs Fast |
|---|---:|---:|---:|---|---|
"""
    extra = ["", "## Fixed-work scaling", "", "Speedup over one worker in the same build.",
             "", "| Workers | Blood O3 | Zig Safe | Zig Fast |", "|---:|---:|---:|---:|"]
    for label, case in cases.items():
        if label.startswith("Parallel"):
            values = [f"{a/b:.2f}×" for a,b in zip(cases["Parallel x1"]["medians"],case["medians"])]
            extra.append("| " + label.split()[-1] + " | " + " | ".join(values) + " |")
    extra += ["", "[Interactive comparison](report.html) · [Rates and quartiles](summary.csv) · "
              "[All samples](samples.csv) · [Environment](machine.json)", ""]
    (folder / "REPORT.md").write_text(head + "\n".join(rows+extra))


def render(folder, info, cases):
    data = []
    for label, c in cases.items():
        group = ("Matrix" if label.startswith("Matrix") else "Scaling" if label.startswith("Parallel")
                 else "Memory" if label.startswith(("Chase", "Scan", "FP64 triad"))
                 else "Algorithms" if label.startswith(("Prime", "Heapsort", "Conditional")) else "CPU")
        data.append(dict(label=label, group=group, stats=c["stats"], unit=c["unit"],
                         rounds=info["rounds"], wins=c["pair_wins"], ratios=c["ratios"],
                         verdict=[classify(r, w, info["rounds"], k) for r,w,k in
                                  zip(c["ratios"], c["pair_wins"], ["Safe","Fast"])]))
    page = Path(__file__).with_name("template.html").read_text()
    meta = f"{info['cpu']} · {info['system'].split('-')[0]} · {info['started'][:10]} UTC"
    page = (page.replace("@META@", html.escape(meta))
            .replace("@BLOOD@", html.escape(info["blood"].split(" (")[0]))
            .replace("@ZIG@", html.escape(info["zig"]))
            .replace("@RUN@", ("Quick check" if info["quick"] else "Full run") +
                     f" · {len(data)} workloads · {info['rounds']} rounds")
            .replace("@DATA@", json.dumps(data).replace("<", "\\u003c")))
    (folder / "report.html").write_text(page)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results")
    info, cases = collect(out)
    summary(out, info, cases)
    render(out, info, cases)
    print("Report:", out / "report.html")
