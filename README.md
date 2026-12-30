# Blood vs Zig · CPU benchmarks

**Blood 0.0.26 and Zig 0.17.1 were close on scalar arithmetic and parallel scaling.** The largest gaps appeared in sequential reads and matrix multiplication. Blood scanned a 16 KiB buffer at **4.02×** Zig ReleaseFast’s throughput. In the 512 × 512 matrix test, Blood led by **2.37×** with IKJ loop order, while Zig ReleaseFast led by **1.23×** with 32 × 32 tiles.

[Matrix](#matrix-multiplication) · [CPU](#cpu-arithmetic) · [Memory](#memory-access) · [Algorithms](#algorithms-and-conditionals) · [Scaling](#parallel-scaling) · [Reproduce](#reproduce-the-run)

| Test environment | Configuration |
|---|---|
| Processor | Intel Core i5-10210U · 4 cores · 8 logical CPUs · AVX2 |
| Platform | Ubuntu on WSL2 · x86-64 Linux · Python 3.15.2 |
| Blood | 0.0.26 (`9278c48e`) · native CPU · release O3 |
| Zig | 0.17.1 · native CPU · LLVM · ReleaseSafe and ReleaseFast |
| Run | 30 December 2026 UTC · 26 workloads × 3 builds × 9 rounds = **702 timed samples** |

All outputs matched for the same inputs. Each build received one untimed warmup per case. Tables show **median milliseconds** across nine rounds. Lower times are better. The bars show throughput or speedup, where longer is better.

The comparison columns name the faster build and its throughput ratio. A lead requires a margin of at least 5% and a win in at least seven of nine paired rounds. A dash means the result was close or inconsistent. Against Zig Fast, Blood led in **6** cases, Zig Fast in **2**, and **18** had no clear lead. Several cases use the same code at different sizes, so these counts describe this suite only.

## Matrix multiplication

![FP64 matrix throughput across six combinations of dimension and loop order. Blood leads both IKJ cases and Zig Fast leads both tiled cases.](results/charts/matrix.svg)

| Workload | Blood O3 | Zig Safe | Zig Fast | Blood vs Safe | Blood vs Fast |
|---|---:|---:|---:|---|---|
| 256 × 256 · IJK | 26.349 | 25.197 | 23.614 | — | — |
| 256 × 256 · IKJ | 3.392 | 14.160 | 7.732 | Blood 4.17× | Blood 2.28× |
| 256 × 256 · 32 × 32 tiles | 9.626 | 16.172 | 7.969 | Blood 1.68× | Fast 1.21× |
| 512 × 512 · IJK | 212.905 | 212.945 | 207.687 | — | — |
| 512 × 512 · IKJ | 27.828 | 115.452 | 65.830 | Blood 4.15× | Blood 2.37× |
| 512 × 512 · 32 × 32 tiles | 78.703 | 128.569 | 63.922 | Blood 1.63× | Fast 1.23× |

At 512 × 512, changing from IJK to IKJ reduced Blood’s median from 212.905 to 27.828 ms. IKJ walks adjacent elements of a row, whereas IJK reads a column with a 4,096-byte stride. The [generated instructions](results/instructions.md) show packed FP64 operations in Blood’s IKJ path and scalar operations in both Zig builds. All three algorithms produced identical matrices.

## CPU arithmetic

![CPU arithmetic in millions of updates per second. The three builds are close on both dependent ALU chains.](results/charts/cpu.svg)

| Workload | Blood O3 | Zig Safe | Zig Fast | Blood vs Safe | Blood vs Fast |
|---|---:|---:|---:|---|---|
| ALU chain · 100M | 190.483 | 190.315 | 188.243 | — | — |
| ALU chain · 1B | 3338.847 | 3335.052 | 3268.650 | — | — |
| 4 lanes · 100M each | 568.254 | 542.481 | 580.935 | — | — |
| u64 division · 30M | 296.132 | 301.428 | 299.403 | — | — |
| FP64 chain · 100M | 210.061 | 207.315 | 207.795 | — | — |

The 100 million and one billion iteration loops use a shift, XOR, multiply and add. Each update consumes the previous result. The four-lane version runs four independent chains for 400 million updates.

![Times for every billion-iteration round. All three builds start near two seconds and approach four seconds in round eight.](results/charts/billion.svg)

The billion-iteration tests ranged from **1.98 to 3.87 seconds** across all builds. Zig Fast recorded the lowest median and beat Blood in five of nine rounds. Host load, power limits and CPU frequency were uncontrolled. The longer test shows why extrapolating from the shorter run can be misleading.

## Memory access

![Effective bandwidth. Blood’s scan advantage over Zig Fast narrows from 4.02× at 16 KiB to 1.10× at 64 MiB.](results/charts/memory.svg)

| Workload | Blood O3 | Zig Safe | Zig Fast | Blood vs Safe | Blood vs Fast |
|---|---:|---:|---:|---|---|
| Scan 16 KiB | 8.565 | 34.843 | 34.460 | Blood 4.07× | Blood 4.02× |
| Scan 2 MiB | 19.478 | 43.476 | 40.678 | Blood 2.23× | Blood 2.09× |
| Scan 64 MiB | 73.211 | 89.373 | 80.611 | Blood 1.22× | Blood 1.10× |
| Chase 16 KiB | 28.796 | 29.565 | 29.448 | — | — |
| Chase 2 MiB | 61.277 | 63.661 | 60.356 | — | — |
| Chase 32 MiB | 476.554 | 483.754 | 486.001 | — | — |
| FP64 triad | 10.180 | 11.883 | 11.240 | Blood 1.17× | Blood 1.10× |

Each scan reads 1 GiB in total. The small buffer can be reused in cache, so the chart counts logical bytes read. Blood’s scan used packed integer additions and Zig’s used unrolled scalar additions. For pointer chasing, each address depends on the previous load. The 32 MiB walk took about 119 ns per load for Blood and 122 ns for Zig Fast.

## Algorithms and conditionals

| Workload | Blood O3 | Zig Safe | Zig Fast | Blood vs Safe | Blood vs Fast |
|---|---:|---:|---:|---|---|
| Conditional 50% | 7.208 | 7.516 | 7.239 | — | — |
| Conditional 1.56% | 7.250 | 7.551 | 7.430 | — | — |
| Heapsort | 55.885 | 66.553 | 56.905 | Blood 1.19× | — |
| Prime sieve | 41.925 | 44.411 | 43.012 | Blood 1.06× | — |

Heapsort processes 500,000 integers. The sieve counted **664,579** primes below 10 million in every build. Both conditional tests compiled to conditional moves, which limits what these measurements say about branch prediction.

## Parallel scaling

![Speedup against the same build using one worker. Eight workers delivered 6.83× for Blood, 6.95× for Zig Safe and 6.93× for Zig Fast.](results/charts/scaling.svg)

| Workload | Blood O3 | Zig Safe | Zig Fast | Blood vs Safe | Blood vs Fast |
|---|---:|---:|---:|---|---|
| 1 worker | 734.195 | 737.268 | 729.549 | — | — |
| 2 workers | 371.056 | 372.921 | 370.855 | — | — |
| 4 workers | 192.956 | 192.865 | 193.361 | — | — |
| 8 workers | 107.469 | 106.042 | 105.245 | — | — |

The total work stays fixed at 400 million updates across eight independent chains. A shared Python driver dispatches native functions on pinned threads. With eight workers, Blood reached **6.83×**, Zig Safe **6.95×** and Zig Fast **6.93×** their respective one-worker throughput.

## Data and analysis

[Full results](results/REPORT.md) · [Raw samples](results/samples.csv) · [Rates and quartiles](results/summary.csv) · [Machine metadata](results/machine.json) · [Assembly excerpts](results/instructions.md) · [Detailed analysis](FINDINGS.md)

Download [the interactive report](results/report.html) and open it locally to filter workloads, switch between time and throughput, and inspect the spread of each result.

## Reproduce the run

Run from WSL with Blood, Zig and Python 3.10+ on your PATH. Python uses only its standard library.
The original starter entry points are separate from these native benchmarks.

```bash
git clone https://github.com/babar-xagi/benchmark.git
cd benchmark
python3 bench.py --quick
python3 bench.py --rounds 9 --out .bench/my-run
```

The first command builds and validates all three libraries and writes a short smoke test to `.bench/quick`.
The second builds and runs the full suite. Open `.bench/my-run/report.html` locally.
A plain `python3 bench.py` runs six rounds and replaces the files in `results/`.
Use `--skip-build` only when the binaries already match the sources.
To refresh the charts or inspect the most recent matching binaries with GNU binutils, run the following commands from the repository root.

```bash
python3 report.py .bench/my-run
python3 charts.py .bench/my-run
python3 instructions.py .bench/my-run
```

## What runs

[Blood source](bloodlang/kernels.blood) and [Zig source](ziglang/src/kernels.zig) implement 13 functions.
[build.sh](build.sh) runs native checks and creates shared libraries. Blood uses
`BLOOD_CPU=native --release --opt 3`. Zig uses `-mcpu=native -fllvm` and both
`ReleaseSafe` and `ReleaseFast`. The integer workloads explicitly use wrapping arithmetic.
Blood retains bounds checks, as does Zig Safe where necessary. Zig Fast can omit them.
The buffers are disjoint and sized by the driver. Zig declares non-aliasing output for the FP kernels.
Blood's C entry wrappers also validate slice arguments. These modes have different safety guarantees.

| Full workload | Timed work |
|---|---|
| ALU chain | 100 million and 1 billion shift, XOR, multiply and add iterations. Each iteration consumes the previous result. |
| Four lanes | 100 million iterations with four independent u64 accumulators, 400 million updates. |
| Division and FP64 | 30 million varying divisors and a separate 100 million dependent multiply-add steps. |
| Conditional | 8,388,608 random u64 values. Choose add or XOR at two thresholds. The compiler may remove data-dependent branches. |
| Heapsort and sieve | Sort 500,000 u64 values in place. Mark composite numbers and count primes below 10 million. |
| Sequential scan | Read 1 GiB in total using 16 KiB, 2 MiB or 64 MiB buffers. Rates count logical reads including cache hits. |
| Pointer chasing | Follow a single full-period permutation in 16 KiB, 2 MiB and 32 MiB tables. Each address depends on the preceding load. |
| FP64 triad | Compute A + 3B into C for 8,388,608 elements. Logical bandwidth counts two reads and one write per item. |
| Matrix product | Square FP64 matrices of order 256 and 512. IJK computes dot products, IKJ walks contiguous rows, tiled IKJ uses 32×32 blocks. Count 2N³ operations, no external BLAS. |
| Parallel | Eight independent 50 million iteration chains shared by 1, 2, 4 or 8 pinned workers where available. Fixed total of 400 million updates. |

## Measurement and correctness

- [bench.py](bench.py) passes runtime inputs through the same C ABI and measures wall time with `perf_counter_ns`. Each serial sample includes one native call and its Python boundary. Build time, setup, output hashing and validation are excluded.
- Small independent Python cases check every function, including overflow, duplicates, and partial matrix tiles. Full runs compare returned values or SHA-256 digests of entire output buffers across all builds and repeats. Each matrix size must also agree across loop orders. Dyadic inputs make these matrix products exact. A Blood trap stops the run.
- Each case gets one untimed warmup per build, then shuffled rotations in groups of three. The three builds occupy each position equally often in nine rounds. The suite uses one pinned logical CPU for serial work. Concurrent calls release the Python GIL. Parallel time includes dispatch from a start event and collecting results from existing threads. It measures common-driver scaling, independent of the languages' own thread pools.
- The CPU order, compiler versions and file digests are in [machine.json](results/machine.json). The host controls frequency and scheduling. Workloads run in sequence, so compare builds within a row. Working set sizes do not prove which cache served any specific request.
- [summary.csv](results/summary.csv) reports median, inclusive quartiles, min, max, throughput and relative speed. Ratios above one in `speed_vs_blood` mean that build was faster than Blood. The report uses a 5% throughput margin and at least 75% of paired rounds in the same direction to highlight a lead. This heuristic makes no statistical confidence claim.
