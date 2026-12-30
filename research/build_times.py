"""Interleave warmed rebuilds of a six-byte CLI, then time start through exit."""
import datetime, json, os, shutil, subprocess, tempfile, time
from pathlib import Path

def run():
    out = Path(".bench")
    out.mkdir(exist_ok=True)
    (out/"tools-start").write_text(datetime.datetime.now(datetime.timezone.utc).isoformat())
    records = []
    for i in range(-1, 30):
        for name in (["blood","zig"] if i%2==0 else ["zig","blood"]):
            with tempfile.TemporaryDirectory(dir=out) as path:
                tmp = Path(path).resolve()
                dest = tmp / "app"
                if name == "blood":
                    for f in Path("micro").glob("*.blood"):
                        shutil.copy(f,tmp)
                    cmd = ["blood","build","--release","--opt","3","-o",str(dest)]
                else:
                    shutil.copy("zig/tiny.zig",tmp)
                    cmd = ["zig","build-exe","tiny.zig","-lc","-fllvm","-O","ReleaseFast","-mcpu=native","-fstrip","--cache-dir","local-cache","-femit-bin="+str(dest)]
                start = time.perf_counter_ns()
                subprocess.run(cmd,cwd=tmp,env=dict(os.environ,BLOOD_CPU="native",BLOOD_OBJ_CACHE="0"),
                               check=True,stdout=subprocess.DEVNULL)
                ns = time.perf_counter_ns()-start
                if subprocess.check_output([dest]) != b"ready\n":
                    raise ValueError(name)
                if i>=0:
                    records.append(["Build","New project",name,i,ns,0])
                print("new",name,i,round(ns/1e6,2),flush=True)
    for i in range(-1, 30):
        for name in (["blood", "zig"] if i%2==0 else ["zig", "blood"]):
            dest = (out / ("tiny-" + name)).resolve()
            src = Path("micro" if name == "blood" else "zig")
            cmd = (["blood","build","--release","--opt","3","-o",str(dest)] if name=="blood" else
                   ["zig","build-exe","tiny.zig","-lc","-fllvm","-O","ReleaseFast","-mcpu=native","-fstrip","-femit-bin="+str(dest)])
            # New output path on disk each time, with existing compiler caches retained.
            dest.unlink(missing_ok=True)
            start = time.perf_counter_ns()
            subprocess.run(cmd,cwd=src,env=dict(os.environ,BLOOD_CPU="native"),check=True,stdout=subprocess.DEVNULL)
            ns = time.perf_counter_ns()-start
            if subprocess.check_output([str(dest)]) != b"ready\n":
                raise ValueError(name)
            if i>=0:
                records.append(["Build","Warm rebuild",name,i,ns,0])
            print(name,i,round(ns/1e6,2),flush=True)
    for name in ["blood","zig"]:
        dest = out / ("tiny-" + name)
        subprocess.run(["strip","--strip-all",dest],check=True)
        records.append(["Binary size","Stripped ELF",name,0,0,dest.stat().st_size])
    cpu = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu[min(2,len(cpu)-1)]})
    for i in range(-3,30):
        for name in (["blood","zig"] if i%2==0 else ["zig","blood"]):
            cmd = [str(out / ("tiny-"+name))]
            start = time.perf_counter_ns()
            answer = subprocess.check_output(cmd)
            ns = time.perf_counter_ns()-start
            if answer != b"ready\n":
                raise ValueError(name)
            if i>=0:
                records.append(["Startup","Launch to exit",name,i,ns,0])
    Path(".bench/tools.json").write_text(json.dumps(records))
if __name__ == "__main__":
    run()
