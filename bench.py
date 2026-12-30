#!/usr/bin/env python3
"""Linux x86-64. One Python driver, three native shared libraries, no pip dependencies."""
import argparse
import csv
import ctypes as C
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
import threading
from array import array
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
LIBS = ("blood", "ReleaseSafe", "ReleaseFast")
MASK = (1 << 64) - 1
SEED = 829347
U, D, P = C.c_uint64, C.c_double, C.c_void_p
SIG = {
    "mix": (U, U, U), "lanes": (U, U, U), "divide": (U, U, U), "real": (D, U, D),
    "select": (U, P, U, U), "sum": (U, P, U, U), "chase": (U, P, U, U),
    "sort": (None, P, U), "sieve": (U, P, U), "triad": (None, P, U, P, U, P, U),
    **{key: (None, U, P, U, P, U, P, U) for key in ("naive", "matrix", "tiled")},
}


class Native:
    def __init__(self, name):
        self.lib = C.CDLL(str(ROOT / ".bench" / (name + ".so")))
        self.fn = {}
        for key, (result, *args) in SIG.items():
            f = getattr(self.lib, "bench_" + key)
            f.restype, f.argtypes = result, args
            self.fn[key] = f
        self.trap = getattr(self.lib, "blood_last_trap_code", None)
        if name == "blood" and not self.trap:
            raise RuntimeError("missing trap API")

    def check(self):
        if self.trap and (code := self.trap()):
            raise RuntimeError(f"Blood trap {code}")


def require(value, expected, name):
    if value != expected:
        raise RuntimeError(f"{name} mismatch: {str(value)[:100]} vs {str(expected)[:100]}")


def ptr(a):
    return a.buffer_info()


def integers(n):
    a = array("Q")
    a.frombytes(random.Random(SEED).randbytes(n * 8))
    return a


def doubles(n, seed):
    # Small dyadic fractions keep all dot products exactly representable.
    rng = random.Random(seed)
    return array("d", ((v - 128) / 64 for v in rng.randbytes(n)))


def verify(lib):
    def run(key, *args):
        value = lib.fn[key](*args)
        lib.check()
        return value

    for n in (0, 1, 1031):
        xs = [MASK - 2, MASK - 1, MASK, 0]
        div, fp = xs[0], 0.75
        for i in range(n):
            xs = [((x ^ (x >> 17)) * 1664525 + i) & MASK for x in xs]
            div = ((div * 1664525 + i) & MASK) // ((i & 255) + 3)
            fp = 0.0000000001 + 0.999999999 * fp
        for key, expected in (("mix", xs[0]), ("lanes", xs[0] ^ xs[1] ^ xs[2] ^ xs[3]),
                              ("divide", div), ("real", fp)):
            require(run(key, n, 0.75 if key == "real" else MASK - 2), expected, key)

    a = integers(1021)
    a.extend([0, 0, MASK, MASK])
    require(run("sum", *ptr(a), 5), sum(a) * 5 & MASK, "sum")
    acc = 0
    for v in a:
        acc = (acc + v) & MASK if v < 1 << 63 else acc ^ v
    require(run("select", *ptr(a), 1 << 63), acc, "select")
    ordered = sorted(a)
    run("sort", *ptr(a))
    require(list(a), ordered, "sort")
    cycle = array("Q", [2, 0, 3, 1])
    require(run("chase", *ptr(cycle), 103), 1, "chase")
    flags = array("B", [0]) * 1000
    require(run("sieve", *ptr(flags)), 168, "sieve")
    n = 35  # includes partial edge tiles
    a, b = doubles(n*n, 10), doubles(n*n, 20)
    expected = array("d", (sum(a[i*n+k] * b[k*n+j] for k in range(n))
                           for i in range(n) for j in range(n)))
    for key in ("matrix", "naive", "tiled"):
        c = array("d", [0]) * (n*n)
        run(key, n, *ptr(a), *ptr(b), *ptr(c))
        require(c, expected, key)
    run("triad", *ptr(a), *ptr(b), *ptr(c))
    require(c, array("d", (x+3*y for x, y in zip(a, b))), "triad")


def topology():
    groups = {}
    for cpu in sorted(os.sched_getaffinity(0)):
        path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        key = path.read_text().strip() if path.exists() else str(cpu)
        groups.setdefault(key, []).append(cpu)
    cores = list(groups.values())
    # Keep CPU 0 out of single-worker runs if possible.
    cores = cores[1:] + cores[:1]
    return [g[i] for i in range(max(map(len, cores))) for g in cores if i < len(g)]


def digest(buf):
    return hashlib.sha256(buf).hexdigest()


def metadata(cpus, args):
    def version(cmd):
        return subprocess.check_output([cmd, "version"], text=True).strip()
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    return dict(started=datetime.now(timezone.utc).isoformat(), cpu=cpu, cpu_order=cpus,
                system=platform.platform(), python=platform.python_version(),
                zig=version("zig"), blood=version("blood"), seed=SEED,
                quick=args.quick, rounds=args.rounds,
                sources={f: digest(Path(f).read_bytes()) for f in (
                    "bloodlang/kernels.blood", "ziglang/src/kernels.zig", "bench.py", "build.sh")},
                libraries={name: digest(Path(f".bench/{name}.so").read_bytes()) for name in LIBS})


class Suite:
    def __init__(self, writer, libs, args, cpus):
        self.writer, self.libs, self.args, self.cpus = writer, libs, args, cpus
        self.expected = {}
        self.order = random.Random(SEED)

    def measure(self, label, key, args, work, unit, output=None, reset=None,
                equivalent=None, parallel=None, known=None):
        # One warmup per build, then randomised balanced rotations.
        times = {name: [] for name in LIBS}
        order = list(LIBS)
        group = equivalent or label
        for r in range(-1, self.args.rounds):
            if r % len(order) == 0:
                self.order.shuffle(order)
            else:
                order = order[1:] + order[:1]
            for pos, name in enumerate(order):
                lib = self.libs[name]
                fn = lib.fn[key]
                if reset:
                    reset()
                if parallel:
                    ns, val = parallel(lib)
                else:
                    start = perf_counter_ns()
                    val = fn(*args)
                    ns = perf_counter_ns() - start
                    lib.check()
                if known is not None:
                    require(val, known, label)
                result = str(val)
                if output is not None:
                    result += "/" + digest(output)
                require(result, self.expected.setdefault(group, result), f"{label} {name}")
                if r >= 0:
                    times[name].append(ns)
                    self.writer.writerow([label, key, name, r+1, pos+1, ns, work, unit, result])
        print(f"{label:27}", " ".join(f"{median(v)/1e6:10.3f}" for v in times.values()), flush=True)

    def memory(self, quick):
        for size in (16, 2048, 65536):
            n = size * 128
            passes = (65536 if quick else 1048576) // size
            a = integers(n)
            self.measure(f"Scan {size} KiB", "sum", (*ptr(a), passes), n*passes*8, "GB/s",
                         known=(sum(a) * passes) & MASK)
            del a
        for bits in (11, 18, 22):
            n = 1 << bits
            # Full-period LCG modulo 2**bits, stored as a table, one dependent load per step.
            a = array("Q", ((1664525*i + 1013904223) & (n-1) for i in range(n)))
            steps = (200_003 if quick else (20_000_003 if bits == 11 else 4_000_003))
            self.measure(f"Chase {n//128} KiB", "chase", (*ptr(a), steps), steps, "M loads/s",
                         known=lcg(steps, n))
            del a
        n = 2**18 if quick else 2**23
        a, b, c = doubles(n, SEED), doubles(n, SEED+1), array("d", [0])*n
        self.measure("FP64 triad", "triad", (*ptr(a), *ptr(b), *ptr(c)), n*24, "GB/s", c)

    def matrices(self, quick):
        for n in ((65,) if quick else (256, 512)):
            a, b, c = doubles(n*n, SEED), doubles(n*n, SEED+1), array("d", [0])*(n*n)
            for key, title in (("naive", "IJK"), ("matrix", "IKJ"), ("tiled", "Tile32")):
                self.measure(f"Matrix {n} {title}", key, (n, *ptr(a), *ptr(b), *ptr(c)),
                             2*n**3, "GFLOP/s", c, lambda: zero(c), f"mat{n}")

    def algorithms(self, quick):
        n = 2**17 if quick else 2**23
        a = integers(n)
        for threshold, title in ((1 << 63, "50%"), (1 << 58, "1.56%")):
            self.measure(f"Conditional {title}", "select", (*ptr(a), threshold), n, "M items/s")
        del a
        n = 10_000 if quick else 500_000
        a = integers(n)
        orig = a[:]
        self.expected["Heapsort"] = "None/" + digest(array("Q", sorted(orig)))
        self.measure("Heapsort", "sort", ptr(a), n, "M items/s", a,
                     lambda: C.memmove(ptr(a)[0], ptr(orig)[0], 8*n))
        n = 100_000 if quick else 10_000_000
        flags = array("B", [0])*n
        self.measure("Prime sieve", "sieve", ptr(flags), n, "M items/s", flags,
                     lambda: zero(flags), known=9592 if quick else 664579)

    def scaling(self, quick):
        # Same eight independent chains for every worker count, 400M total in full mode.
        n = 500_000 if quick else 50_000_000
        for width in (1, 2, 4, 8):
            if width > len(self.cpus):
                continue
            with ThreadPoolExecutor(max_workers=width) as pool:
                def parallel(lib):
                    ready = threading.Barrier(width + 1, timeout=60)
                    go = threading.Event()

                    def worker(index):
                        os.sched_setaffinity(0, {self.cpus[index]})
                        if lib.trap:
                            require(lib.lib.blood_thread_enter(), 0, "thread registration")
                        try:
                            ready.wait()
                            go.wait(60)
                            values = []
                            for i in range(index, 8, width):
                                values.append((i, lib.fn["mix"](n, SEED+i)))
                                lib.check()
                            return values
                        finally:
                            if lib.trap:
                                lib.lib.blood_thread_leave()

                    futures = [pool.submit(worker, i) for i in range(width)]
                    ready.wait()
                    start = perf_counter_ns()
                    go.set()
                    results = [f.result() for f in futures]
                    ns = perf_counter_ns() - start
                    return ns, sorted(pair for row in results for pair in row)
                self.measure(f"Parallel x{width}", "mix", (), 8*n, "M iter/s",
                             equivalent="parallel", parallel=parallel)

    def run(self):
        quick = self.args.quick
        print("Median ms                        Blood    Zig Safe   Zig Fast", flush=True)
        for key, label, n in (("mix", "ALU chained", 100_000_000),
                              ("mix", "ALU chained", 1_000_000_000),
                              ("lanes", "ALU 4 lanes", 100_000_000),
                              ("divide", "u64 division", 30_000_000),
                              ("real", "FP64 chained", 100_000_000)):
            if quick:
                n //= 100
            self.measure(f"{label} {n:,}", key, (n, 0.75 if key == "real" else SEED),
                         n * (4 if key == "lanes" else 1), "M updates/s")
        self.algorithms(quick)
        self.memory(quick)
        self.matrices(quick)
        self.scaling(quick)


def zero(a):
    C.memset(ptr(a)[0], 0, len(a)*a.itemsize)


def lcg(steps, size):
    # Exponentiate the affine transform to verify a long walk independently.
    mul, add, x = 1664525, 1013904223, 0
    while steps:
        if steps & 1:
            x = (mul*x + add) % size
        mul, add = (mul*mul) % size, ((mul+1)*add) % size
        steps >>= 1
    return x


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--skip-build", action="store_true")
    args = parser.parse_args()
    if args.rounds is None:
        args.rounds = 2 if args.quick else 6
    if args.rounds < 1:
        parser.error("rounds must be positive")
    if not args.skip_build:
        subprocess.run(["bash", "build.sh"], check=True)
    cpus = topology()
    info = metadata(cpus, args)
    os.sched_setaffinity(0, {cpus[0]})
    libs = {key: Native(key) for key in LIBS}
    for lib in libs.values():
        verify(lib)
    print("Reference checks passed. CPU order:", cpus, flush=True)
    out = args.out or Path(".bench/quick" if args.quick else "results")
    out.mkdir(exist_ok=True, parents=True)
    with (out / "samples.tmp").open("w", newline="", buffering=1) as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["case", "kernel", "build", "round", "position", "ns", "work", "unit", "result"])
        Suite(writer, libs, args, cpus).run()
    info["finished"] = datetime.now(timezone.utc).isoformat()
    (out / "samples.tmp").replace(out / "samples.csv")
    (out / "machine.json").write_text(json.dumps(info, indent=2) + "\n")
    subprocess.run([sys.executable, "report.py", str(out)], check=True)


if __name__ == "__main__":
    main()
