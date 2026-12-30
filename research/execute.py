"""Run matched cases on Linux x86-64. No external Python packages required."""
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
import zlib
from datetime import datetime,timezone
from contextlib import ExitStack
from cases import GROUPS,SEED

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT.parent))
from bench import topology

BUILDS=["blood","zig"]
METRICS=["ns","result","crc32","rss_kib","alloc_calls","alloc_bytes","cycles","instructions","cache_misses"]
FIELDS=["id","category","family","size","fn","work","unit","build","round","position",*METRICS]
B=ROOT/".bench"


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run_case(d,cpus,rounds,tmp):
    for k in ("a","b"):
        path=tmp/k
        path.write_bytes(d[k])
    expected=(d["expected"],zlib.crc32(d["out"]))
    out=[]
    with ExitStack() as stack:
        workers={}
        for build in BUILDS:
            cmd=[B/"runner", B/(build+".so"), d["fn"],d["op"],d["n"],len(d["a"]),len(d["b"]),
                 len(d["out"]),",".join(map(str,cpus)),d["jobs"]]
            p=stack.enter_context(subprocess.Popen(list(map(str,cmd)),stdin=subprocess.PIPE,
                  stdout=subprocess.PIPE,text=True,cwd=tmp))
            workers[build]=p
            if p.stdout.readline().strip()!="ready":
                raise RuntimeError((build,d["id"],"initialization failed"))
        rng=random.Random(SEED+d["id"])
        order=list(BUILDS)
        for r in range(-2,rounds):
            if r%2==0:
                rng.shuffle(order)
            else:
                order.reverse()
            for pos,build in enumerate(order):
                p=workers[build]
                p.stdin.write("r")
                p.stdin.flush()
                line=p.stdout.readline()
                row=list(map(int,line.split()))
                if len(row)!=len(METRICS) or tuple(row[1:3])!=expected or row[0]<=0:
                    raise RuntimeError((build,d["id"],d["family"],d["size"],r,expected,row))
                if r<0:
                    continue
                if d["fn"]=="parallel":
                    row[4:]=[-1]*5
                out.append([*(d[k] for k in FIELDS[:7]),build,r+1,pos+1,
                            *(x if x!=-1 else "" for x in row)])
        for p in workers.values():
            p.stdin.close()
            if p.wait(timeout=10):
                raise RuntimeError("worker exit")
    return out


def execute(folder,rounds=30,groups=None):
    cpus=topology()[:8]
    if len(cpus)<8:
        raise RuntimeError("This profile requires eight available logical CPUs")
    folder.mkdir(exist_ok=True,parents=True)
    paths=[*Path("blood").glob("*.blood"),*Path("zig").glob("*.zig"),*Path("micro").glob("*.blood"),
           *map(Path,["runner.c","cases.py","execute.py","build.sh","build_times.py","../bench.py",
                      ".bench/runner",".bench/zig.so",".bench/blood.so",".bench/tiny-blood",".bench/tiny-zig"])]
    meta=dict(started=(B/"tools-start").read_text(),native_started=now(),cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
              if s.startswith("model name")),system=platform.platform(),cpus=cpus,seed=SEED,
              versions={k:subprocess.check_output([k,"version"],text=True).strip() for k in BUILDS},
              gcc=subprocess.check_output(["gcc","-dumpfullversion"],text=True).strip(),
              python=platform.python_version(),rounds=rounds, warmups=2,
              perf_paranoid=Path("/proc/sys/kernel/perf_event_paranoid").read_text().strip(),
              energy_files=[str(p) for p in Path("/sys/class/powercap").glob("*/energy_uj")],
              hashes={str(p):digest(p.read_bytes()) for p in paths}, cases=[])
    index=0
    with tempfile.TemporaryDirectory(dir=B) as t, (folder/"raw.tmp").open("w",newline="",buffering=1) as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(FIELDS)
        for group in GROUPS:
            if groups and group.__name__ not in groups:
                continue
            for d in group():
                index+=1
                d["id"]=index
                count=min(rounds,d["limit"])
                rows=run_case(d,cpus,count,Path(t))
                w.writerows(rows)
                meta["cases"].append(dict(id=index,fn=d["fn"],op=d["op"],n=d["n"],jobs=d["jobs"],
                    expected=d["expected"],output_crc=zlib.crc32(d["out"]),input_a=digest(d["a"]),
                    input_b=digest(d["b"]),output=digest(d["out"]),rounds=count))
                print(index,d["family"],d["size"],flush=True)
        if not groups:
            for cat,name,build,r,ns,size in json.loads((B/"tools.json").read_text()):
                pos={"New project":1,"Warm rebuild":2,"Launch to exit":3,"Stripped ELF":4}[name]
                w.writerow([index+pos,cat,name,"tiny CLI","process",1,"bytes" if size else "processes",
                            build,r+1,1+((r+BUILDS.index(build))%2) if not size else "",
                            ns or "",size if size else "ready",*([""]*7)])
    meta["finished"]=now()
    (folder/"machine.json").write_text(json.dumps(meta,indent=2)+"\n")
    (folder/"raw.tmp").replace(folder/"raw.csv")


if __name__=="__main__":
    execute(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results"),
            int(sys.argv[2]) if len(sys.argv)>2 else 30,sys.argv[3:])
