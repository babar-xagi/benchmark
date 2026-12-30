"""Validate every pair and report effect sizes with deterministic paired bootstrap intervals."""
from collections import Counter, defaultdict
import csv
from html import escape
import json
import math
from pathlib import Path
import random
from statistics import mean,median,stdev
import sys

HERE=Path(__file__).resolve().parent
BUILDS=("blood","zig")
BOOT=2000
COUNTERS=("cycles","instructions","cache_misses","alloc_calls","alloc_bytes","rss_kib")
META=("id","category","family","size","fn","work","unit")
NOTES=[
    "Blood release O3 vs Zig ReleaseFast, native CPU. Timing is monotonic wall time. Memory is worker peak RSS in KiB including inputs, buffers and runtime.",
    "A speed ratio above 1 favors Blood. Ratio is Zig median time divided by Blood median time. The size row compares stripped bytes. No composite score mixes bytes with timings.",
    "The 95% percentile intervals use 2,000 paired bootstrap samples. A lead needs at least 5% throughput advantage, an interval excluding parity and at least 75% paired wins. No multiple-testing correction. Treat these as exploratory comparisons.",
    "Category ratios weight each workload family equally, then each size within a family. Intervals resample paired rounds within the fixed case set. They describe this run, not other machines.",
    "P95 is across timed batches. Per-unit latency is amortized batch time divided by work. TCP includes the echo round trip. The peer and kernel are excluded from hardware counts.",
    "Perf events count caller user mode, including dispatch and timer overhead. Allocation metrics count intercepted libc allocation requests, including reallocations. Internal arenas and direct mmap are outside that metric.",
    "N/A indicates unavailable or inapplicable data. Multi-worker counters are omitted because caller-only events exclude worker threads. Startup, build and binary-size rows have no worker telemetry.",
    "Energy and performance per watt are N/A. No usable package energy counter was exposed to this WSL session. Runtime-specific schedulers and durable disk writes are outside these common-driver tests."
]


def check(ok,description):
    if not ok:
        raise ValueError(description)


def quantile(a,q):
    x=sorted(a)
    pos=q*(len(x)-1)
    lo=int(pos)
    return x[lo]+(x[math.ceil(pos)]-x[lo])*(pos-lo)


def interval(data):
    return [quantile(data,.025),quantile(data,.975)]


def geometric(xs):
    return math.exp(mean(map(math.log,xs)))


def verdict(ratio,ci):
    if ratio>=1.05 and ci[0]>1:
        return "Blood"
    if ratio<=1/1.05 and ci[1]<1:
        return "Zig"
    return "Mixed"


def measures(rows):
    if rows[0]["category"]=="Binary size":
        return {"bytes":int(rows[0]["result"])}
    ns=[r["ns"] for r in rows]
    m=median(ns)
    work=rows[0]["work"]
    v=dict(median_ns=m,mean_ns=mean(ns),sd_ns=stdev(ns) if len(ns)>1 else None,
           mad_ns=median(abs(x-m) for x in ns),p05_ns=quantile(ns,.05),p95_ns=quantile(ns,.95),
           min_ns=min(ns),max_ns=max(ns),throughput_s=work*1e9/m,ns_per_unit=m/work)
    for key in COUNTERS:
        vals=[r[key] for r in rows if r[key] is not None]
        v[key]=median(vals) if len(vals)==len(rows) else None
    v["ipc"]=v["instructions"]/v["cycles"] if v["cycles"] and v["instructions"] else None
    return v


def analyse(folder):
    meta=json.loads((folder/"machine.json").read_text())
    ref={row["id"]:row for row in meta["cases"]}
    byid=defaultdict(lambda:defaultdict(list))
    raw=[]
    with (folder/"raw.csv").open() as f:
        for r in csv.DictReader(f):
            for k in ("id","work","round","position","ns","crc32",*COUNTERS):
                r[k]=int(r[k]) if r[k] else None
            ident=r["id"]
            if ident in ref:
                check(str(ref[ident]["expected"])==r["result"] and ref[ident]["output_crc"]==r["crc32"],r)
            elif r["category"]!="Binary size":
                check(r["result"]=="ready",r)
            if r["ns"] is not None:
                check(r["ns"]>0,r)
            byid[ident][r["build"]].append(r)
            raw.append(r)
    cases=[]
    rng=random.Random(9282)
    boot={}
    for ident,groups in byid.items():
        check(set(groups)==set(BUILDS),ident)
        b,z=(groups[x] for x in BUILDS)
        cfg={k:b[0][k] for k in META}
        n=len(b)
        check(len(z)==n and all(all(r[k]==v for k,v in cfg.items()) for r in b+z),cfg)
        if ident in ref:
            check(n==ref[ident]["rounds"],cfg)
        for i,(left,right) in enumerate(zip(b,z),1):
            check(left["round"]==right["round"]==i,cfg)
            if cfg["category"]!="Binary size":
                check(left["position"]+right["position"]==3,cfg)
        cfg.update(pairs=n,blood=measures(b),zig=measures(z))
        if cfg["category"]=="Binary size":
            ratio=cfg["zig"]["bytes"]/cfg["blood"]["bytes"]
            cfg.update(ratio=ratio,winner="Zig" if ratio<1 else "Blood" if ratio>1 else "Mixed",ci=None)
        else:
            bn=[r["ns"] for r in b]
            zn=[r["ns"] for r in z]
            ratio=median(zn)/median(bn)
            stats=[]
            for _ in range(BOOT):
                ids=rng.choices(range(n),k=n)
                stats.append(median(zn[j] for j in ids)/median(bn[j] for j in ids))
            boot[ident]=stats
            ci=interval(stats)
            wins=sum(x<y for x,y in zip(bn,zn))
            losses=sum(x>y for x,y in zip(bn,zn))
            winner=verdict(ratio,ci)
            if n<5 or (wins if ratio>1 else losses)<.75*n:
                winner="Mixed"
            cfg.update(ratio=ratio,winner=winner,ci=ci,blood_wins=wins,zig_wins=losses)
        cases.append(cfg)
    categories=[]
    for name in sorted({c["category"] for c in cases}):
        members=[c for c in cases if c["category"]==name]
        families=defaultdict(list)
        for c in members:
            families[c["family"]].append(c["id"])
        def aggregate(ratios):
            return geometric([geometric([ratios[i] for i in indexes]) for indexes in families.values()])
        ratio=aggregate({c["id"]:c["ratio"] for c in members})
        if name=="Binary size":
            ci=None
            winner=members[0]["winner"]
        else:
            ci=interval([aggregate({c["id"]:boot[c["id"]][k] for c in members}) for k in range(BOOT)])
            winner=verdict(ratio,ci)
            if len(members)==1:
                winner=members[0]["winner"]
        categories.append(dict(category=name,ratio=ratio,ci=ci,winner=winner,families=len(families),
                               count=len(members),wins=dict(Counter(c["winner"] for c in members))))
    return dict(machine=meta,notes=NOTES,categories=categories,cases=cases,observations=len(raw),
                reported_energy_joules=None,reported_per_watt=None),raw


def save_csv(path,rows):
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def flatten(c):
    row={k:v for k,v in c.items() if k not in (*BUILDS,"ci","wins")}
    row["ci_low"],row["ci_high"]=c["ci"] or [None,None]
    for build in BUILDS:
        row.update({build+"_"+k:v for k,v in c.get(build,{}).items()})
    for key,v in c.get("wins",{}).items():
        row["cases_"+key]=v
    return row


def number(x):
    if x is None:
        return "N/A"
    return f"{x:.3f}"


def bounds(c):
    return " – ".join(number(v) for v in c["ci"]) if c["ci"] else "N/A"


def chart(categories,path):
    rows=[c for c in categories if c["category"]!="Binary size"]
    height=110+len(rows)*36
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}">',
         '<title>Relative throughput on a log scale</title>',
         '<rect width="100%" height="100%" fill="#f7f9fc" rx="12"/>',
         '<g font-family="DejaVu Sans,sans-serif" fill="#163244" font-size="16">',
         '<text x="22" y="34" font-size="22" font-weight="bold">Relative throughput by category</text>',
         '<text x="22" y="62">Equal family weights · log scale · whiskers show 95% paired intervals</text>']
    scale=270/max(abs(math.log(x)) for c in rows for x in c["ci"]+[c["ratio"]])
    def pos(x):
        return 510+scale*math.log(x)
    svg.append(f'<path d="M510 77 V{height-28}" stroke="#90a4b2"/>')
    for i,c in enumerate(rows):
        y=91+36*i
        x=pos(c["ratio"])
        col={"Blood":"#b32d54","Zig":"#08796a","Mixed":"#64778b"}[c["winner"]]
        lo,hi=map(pos,c["ci"])
        svg.extend([f'<text x="22" y="{y+5}">{escape(c["category"])}</text>',
                    f'<rect x="{min(510,x):.2f}" y="{y-8}" width="{abs(510-x):.2f}" height="16" fill="{col}" opacity="0.65"/>',
                    f'<path d="M{lo:.2f} {y} H{hi:.2f}" stroke="#172f42" stroke-width="2"/>',
                    f'<circle cx="{x:.2f}" cy="{y}" r="4" fill="{col}"/>',
                    f'<text x="938" text-anchor="end" y="{y+5}">{c["ratio"]:.2f}× · {c["winner"]}</text>'])
    svg.extend([f'<text x="220" y="{height-10}">← Zig faster</text>',
                f'<text x="510" text-anchor="middle" y="{height-10}">1×</text>',
                f'<text x="780" text-anchor="end" y="{height-10}">Blood faster →</text>',"</g></svg>"])
    path.write_text("\n".join(svg)+"\n")



def findings(cases):
    lookup={(c["family"],c["size"]):c for c in cases}
    def row(family,size):
        return lookup[family,str(size)]
    def val(family,size,lang,key="median_ns"):
        return row(family,size)[lang][key]
    def pair(family,size,key="median_ns",scale=1):
        return " and ".join(f"{val(family,size,k,key)/scale:,.2f}" for k in BUILDS)
    def change(family,a,b,lang):
        return val(family,a,lang)/val(family,b,lang)
    required=[("Long ALU chain","1000000000"),("New project","tiny CLI"),("Scalar triad","16384")]
    if not all(key in lookup for key in required):
        return []
    return [
        ("Long runs", f"The billion-update chain took {pair('Long ALU chain',1000000000,scale=1e9)} s for Blood and Zig. The loop depends on its preceding result. Try independent chains when the application permits it."),
        ("Data locality", f"At 32 MiB, dependent reads took {pair('Dependent loads','32768 KiB','ns_per_unit')} ns per load for Blood and Zig. Compare that with {pair('Dependent loads','16 KiB','ns_per_unit')} ns at 16 KiB. Group related records and batch independent lookups."),
        ("Loop order", f"At 192 × 192, switching from IJK to IKJ changed throughput by {val('IJK',192,'blood')/val('IKJ',192,'blood'):.2f}× for Blood and {val('IJK',192,'zig')/val('IKJ',192,'zig'):.2f}× for Zig. Start with contiguous row traversal and tune tile size separately."),
        ("Compiler optimization", f"For 16,384 FP64 elements, explicit four-wide triad throughput divided by scalar-source throughput was {val('Scalar triad',16384,'blood')/val('Vector triad',16384,'blood'):.2f}× in Blood and {val('Scalar triad',16384,'zig')/val('Vector triad',16384,'zig'):.2f}× in Zig. Check generated instructions before replacing compiler-vectorizable loops."),
        ("Container growth", f"The 262,144-item vector requested {pair('Growing vector',262144,'alloc_bytes',1048576)} MiB through intercepted allocation calls in Blood and Zig. Reserve capacity before appending known volumes. Requested bytes accumulate across reallocations."),
        ("Scaling", f"Eight workers versus one delivered {change('Fixed work','1 workers','8 workers','blood'):.2f}× and {change('Fixed work','1 workers','8 workers','zig'):.2f}× throughput for Blood and Zig. Check larger task sizes before choosing a thread count."),
        ("Build workflow", f"For the tiny CLI, warm rebuilds took {pair('Warm rebuild','tiny CLI',scale=1e6)} ms in Blood and Zig. New project builds took {pair('New project','tiny CLI',scale=1e6)} ms. Reuse caches and measure real project builds before extrapolating."),
        ("Energy efficiency", "N/A. No package energy readings were available. Repeat on hardware with a readable package energy meter. Record idle baseline and joules per completed unit.")
    ]


def md(data,path):
    m=data["machine"]
    cases=data["cases"]
    rows=["# Blood vs Zig on Linux", "",
          f"{m['cpu']} · {m['system']} · {m['started'][:10]} UTC", "",
          f"{m['versions']['blood']} · Zig {m['versions']['zig']} · {len(cases)} matched cases · {data['observations']:,} observations including binary sizes.",
          "", "[Interactive dashboard](report.html) · [Raw data](raw.csv) · [Summary](summary.csv) · [JSON](report.json) · [Method](../README.md)", "",
          "![Relative throughput with 95% intervals](categories.svg)", "",
          "## Category results", "",
          "Ratios above 1 favor Blood. The last three columns count individual case leads. Mixed includes small or uncertain differences.", "",
          "| Category | Cases | Ratio | 95% interval | Category lead | Blood | Zig | Mixed |",
          "|---|---:|---:|---:|---|---:|---:|---:|"]
    for c in data["categories"]:
        wins=" | ".join(str(c["wins"].get(k,0)) for k in ("Blood","Zig","Mixed"))
        rows.append(f"| {c['category']} | {c['count']} | {number(c['ratio'])} | {bounds(c)} | {c['winner']} | {wins} |")
    rows+=["","## Findings and recommendations","",*[f"**{h}**  {t}\n" for h,t in data["findings"]]]
    rows+=["","## Reading the results","",*["- "+x for x in NOTES]]
    for category in data["categories"]:
        cat=category["category"]
        u="bytes" if cat=="Binary size" else "ms"
        rows+=["",f"## {cat}","",f"| Workload | Input | Pairs | Blood {u} | Zig {u} | Z/B | 95% interval | Lead |",
               "|---|---|---:|---:|---:|---:|---:|---|"]
        for c in cases:
            if c["category"]!=cat:
                continue
            def value(build):
                return str(c[build]["bytes"]) if u=="bytes" else f'{c[build]["median_ns"]/1e6:.5f}'
            rows.append(f"| {c['family']} | {c['size']} | {c['pairs']} | {value('blood')} | {value('zig')} | {number(c['ratio'])} | {bounds(c)} | {c['winner']} |")
    path.write_text("\n".join(rows)+"\n")


def generate(folder):
    data,raw=analyse(folder)
    data["findings"]=findings(data["cases"])
    save_csv(folder/"summary.csv",[flatten(c) for c in data["cases"]])
    save_csv(folder/"categories.csv",[flatten(c) for c in data["categories"]])
    chart(data["categories"],folder/"categories.svg")
    md(data,folder/"REPORT.md")
    (folder/"report.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    (folder/"samples.json").write_text(json.dumps(raw,separators=(",",":"),allow_nan=False)+"\n")
    timings=defaultdict(lambda:{"blood":[],"zig":[]})
    for r in raw:
        if r["ns"]:
            timings[r["id"]][r["build"]].append(r["ns"])
    for c in data["cases"]:
        c["samples"]=timings[c["id"]]
    template=HERE/"dashboard.html"
    html=template.read_text().replace("@@DATA@@",json.dumps(data,allow_nan=False).replace("<","\\u003c"))
    (folder/"report.html").write_text(html)
    print(len(data["cases"]),"cases",len(raw),"observations")


if __name__=="__main__":
    generate(Path(sys.argv[1] if len(sys.argv)>1 else "results"))
