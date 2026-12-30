"""Independent structural and arithmetic checks on a complete suite."""
from collections import Counter,defaultdict
from csv import DictReader
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
from xml.etree import ElementTree


def ensure(ok,label):
    if not ok:
        raise ValueError(label)


def audit(folder):
    report=json.loads((folder/"report.json").read_text())
    m=report["machine"]
    samples=json.loads((folder/"samples.json").read_text())
    with (folder/"raw.csv").open() as f:
        rows=list(DictReader(f))
    ensure(len(samples)==len(rows)==report["observations"],"row count")
    groups=defaultdict(list)
    for r,j in zip(rows,samples):
        ensure(all(v==("" if j[k] is None else str(j[k])) for k,v in r.items()),"JSON raw row")
        groups[(int(r["id"]),r["build"])].append(r)
    with (folder/"summary.csv").open() as f:
        summary=list(DictReader(f))
    ensure(len(summary)==len(report["cases"])>=100,"case count")
    for case,s in zip(report["cases"],summary):
        ident=case["id"]
        ensure(ident==int(s["id"]),"summary ID")
        size=case["category"]=="Binary size"
        count=1 if size else m["rounds"]
        if case["fn"]=="process" and not size:
            count=30
        medians=[]
        for lang in ("blood","zig"):
            g=groups[(ident,lang)]
            ensure(len(g)==count and [int(r["round"]) for r in g]==list(range(1,count+1)),(ident,"rounds"))
            if size:
                medians.append(int(g[0]["result"]))
                continue
            ensure(abs(sum(r["position"]=="1" for r in g)-count/2)<=.5,(ident,"order"))
            times=[int(r["ns"]) for r in g]
            medians.append(median(times))
            ensure(medians[-1]==float(s[lang+"_median_ns"])==case[lang]["median_ns"],ident)
            ensure(case[lang]["p95_ns"]>=medians[-1]>0,ident)
            if case["fn"]!="process":
                ensure(all(int(r["rss_kib"])>0 for r in g),ident)
                spec=m["cases"][ident-1]
                ensure(all(int(r["result"])==spec["expected"] and int(r["crc32"])==spec["output_crc"] for r in g),ident)
        ensure(medians[1]/medians[0]==case["ratio"]==float(s["ratio"]),ident)
    ensure(len(groups)==2*len(summary),"missing pairs")
    for file,expected in m["hashes"].items():
        path=Path(__file__).resolve().parent/file
        if file.startswith(".bench/") and not path.exists():
            continue
        ensure(hashlib.sha256(path.read_bytes()).hexdigest()==expected, file)
    ElementTree.parse(folder/"categories.svg")
    html=(folder/"report.html").read_text()
    ensure("@@DATA@@" not in html and "const data=" in html,"template")
    ensure(len(set(c["family"] for c in report["cases"]))>=50,"families")
    print("Audit passed.",len(summary),"matched cases,",len(rows),"observations.")
    print("Cases by lead:",dict(Counter(c["winner"] for c in report["cases"])))
    print("Hardware event samples:",sum(bool(r["cycles"]) for r in rows))


if __name__=="__main__":
    audit(Path(sys.argv[1] if len(sys.argv)>1 else "results"))
