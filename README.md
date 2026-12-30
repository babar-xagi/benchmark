# Zig vs Blood · 185 benchmarks

**One billion dependent integer updates took 1.829 s in Zig and 1.830 s in Blood.** Matrix loop order made a much bigger difference. For a 192 × 192 product, Blood was 2.05× faster on the IKJ loop, while Zig was 1.23× faster with 32 × 32 tiles.

[Run a test](#run-a-test) · [All 185 results](#all-185-results) · [Category results](#category-results) · [Code and reports](#code-and-reports) · [Methodology](research/README.md)

| Reference run | Configuration |
|---|---|
| Hardware | Intel Core i5-10210U · 4 cores · 8 logical CPUs · AVX2 |
| Platform | Ubuntu on WSL2 · x86-64 Linux · 30 December 2026 UTC |
| Builds | Zig 0.17.1 ReleaseFast with LLVM · Blood 0.0.26 release O3 · native CPU |
| Coverage | 58 workload families · 19 categories · 185 matched configurations |
| Samples | 184 timed cases × 30 rounds × 2 builds, plus 2 stripped file sizes = **11,042 observations** |
| Case outcomes | **50 Blood leads · 44 Zig leads · 91 mixed** including the size comparison |

![Relative throughput for 18 timed categories with 95% paired bootstrap intervals. Ratios above one favor Blood.](research/results/categories.svg)

The case counts reflect the mix of workloads and sizes in this suite. Three results worth checking on your own machine are [matrix loop order](#matrix), [explicit SIMD](#simd) and [parallel scaling](#scalability). Eight workers delivered 5.66× the one-worker throughput in Blood and 5.59× in Zig on the fixed-work test.

**Independent rerun.** A [clean checkout on the same host](research/verification/REPORT.md) passed all 185 checks. The 181 native cases matched the reference input and output digests. The lead classification changed in 14 cases, with 49 Blood leads, 43 Zig leads and 93 mixed results on the rerun. The tables below use the original run. Compare the [reference CSV](research/results/summary.csv) and [rerun CSV](research/verification/summary.csv) by ID to see how stable a result was.

## Run a test

### 1. Clone and inspect the results

Use Git or [download the repository ZIP](https://github.com/babar-xagi/benchmark/archive/refs/heads/main.zip). If using the ZIP, extract it and open the `research` directory before running the Python commands.

```bash
git clone https://github.com/babar-xagi/benchmark.git
cd benchmark/research
python3 audit.py results
python3 try_case.py --list
```

Python 3.10+ is enough to inspect the saved results with the standard library. The audit checks the samples, reference values, source digests and reported medians. Run it before building so local binary hashes cannot conflict with the reference run. To explore the interactive charts, open `research/results/report.html` from the clone in a browser.

### 2. Set up the native toolchain

Use x86-64 Linux with glibc, including Ubuntu under WSL2. The full suite needs at least eight available logical CPUs. On Ubuntu, install the build dependencies and put [Zig](https://ziglang.org/download/) and [Blood](https://blood-lang.org/) on your Linux `PATH`. For the closest reproduction use the versions above. The reference environment used Python 3.15.2 and GCC 15.2.0.

```bash
sudo apt-get update
sudo apt-get install -y build-essential binutils linux-libc-dev zlib1g-dev python3
zig version
blood version
python3 --version
nproc
```

### 3. Run one case or compare several

All commands below run from `benchmark/research`. The first command builds both libraries and the common runner, warms up each build, checks outputs, and prints the two medians.

```bash
# Quick check with 100,000 dependent ALU iterations
python3 try_case.py 1 --rounds 4

# Compare all three matrix implementations at 192 × 192
python3 try_case.py 136 137 138 --rounds 6 --skip-build

# Run the 100 million and 1 billion iteration cases
python3 try_case.py 179 180 --rounds 30 --skip-build
```

Use the **ID** column below to choose any native case from 1 to 181. Each invocation writes its raw samples to `.bench/selected.csv`. Omit `--skip-build` after changing source code or compilers. Cases 182–185 measure the CLI toolchain and run as part of the full suite.

### 4. Reproduce all 185 cases

```bash
bash run.sh
python3 audit.py .bench/repeat
# Optional dashboard checks with Node.js
node test_dashboard.js .bench/repeat
```

The full run rebuilds the libraries, measures the CLI, runs 30 paired rounds for each timed case, generates the reports and audits them. Open `.bench/repeat/report.html` for your results. To keep multiple runs, give each one a different directory, for example `bash run.sh .bench/run-02`. Keep the machine idle and run one suite at a time. The checked-in `results/` snapshot stays unchanged.

## Code and reports

| Resource | Files |
|---|---|
| Native implementations | [Zig kernels](research/zig/) · [Blood kernels](research/blood/) · [Zig CLI](research/zig/tiny.zig) · [Blood CLI](research/micro/main.blood) |
| Workloads and measurements | [Inputs and reference answers](research/cases.py) · [C runner](research/runner.c) · [Paired driver](research/execute.py) · [Build and startup](research/build_times.py) |
| Reproduction | [Full run](research/run.sh) · [Individual cases](research/try_case.py) · [Compiler flags](research/build.sh) · [Output audit](research/audit.py) |
| Reports | [Interactive HTML](research/results/report.html) · [Markdown](research/results/REPORT.md) · [JSON](research/results/report.json) · [Summary CSV](research/results/summary.csv) · [Category CSV](research/results/categories.csv) |
| Raw observations | [CSV](research/results/raw.csv) · [JSON](research/results/samples.json) · [Environment and digests](research/results/machine.json) |
| Report generation | [Analysis](research/report_suite.py) · [HTML template](research/dashboard.html) · [README charts and tables](research/readme_charts.py) |

The earlier [26-case comparison](LEGACY.md) includes Zig ReleaseSafe. Its measurements belong to a separate run. The 185 cases below compare Blood O3 and Zig ReleaseFast.

## How to read the results

- **Lower is better** for elapsed time and binary size. **Z/B** divides Zig's median by Blood's. A ratio of 2 means Blood was twice as fast. A ratio of 0.5 means Zig was twice as fast. The binary row compares stripped bytes.
- A timed case gets a lead only with at least 5% higher median throughput, a 95% paired bootstrap interval excluding 1, and at least 23 wins in 30 rounds. **Mixed** includes small and inconsistent differences. The intervals use 2,000 resamples, with no multiple-testing adjustment.
- Category ratios give equal weight to workload families and then to sizes within each family. The category rule uses the margin and interval. See the [full protocol](research/README.md) for exact aggregation, input generation, and limitations.
- The dashboard includes P95, throughput, latency, peak worker RSS, intercepted allocation calls and requested bytes. Hardware counters cover user-mode cycles, instructions and generic cache misses on the calling thread. Worker-wide counters and energy efficiency are **N/A** where unavailable.
- File tests use cached reads and buffered writes. Networking uses local sockets. Async measures a nonblocking datagram pump. Parallel tests share a pthread driver. Build time, startup and size describe a six-byte-output CLI. Interpret these results within those limits.

<!-- BEGIN GENERATED BENCHMARKS -->

## Category results

Select a category to jump to every test in that group. The last three columns count individual cases.

| Category | Cases | Z/B | 95% interval | Category lead | Blood | Zig | Mixed |
|---|---:|---:|---:|---|---:|---:|---:|
| [CPU](#cpu) | 18 | 1.029 | 1.013 – 1.053 | Mixed | 3 | 0 | 15 |
| [Stress](#stress) | 3 | 1.727 | 1.695 – 1.775 | Blood | 1 | 0 | 2 |
| [Matrix](#matrix) | 9 | 0.995 | 0.984 – 1.015 | Mixed | 3 | 6 | 0 |
| [Math](#math) | 12 | 1.136 | 1.119 – 1.169 | Blood | 5 | 0 | 7 |
| [Optimization](#optimization) | 9 | 1.266 | 1.235 – 1.314 | Blood | 9 | 0 | 0 |
| [SIMD](#simd) | 9 | 0.816 | 0.792 – 0.842 | Zig | 0 | 8 | 1 |
| [Memory](#memory) | 15 | 1.057 | 1.041 – 1.076 | Blood | 6 | 4 | 5 |
| [Containers](#containers) | 15 | 0.971 | 0.956 – 0.988 | Mixed | 3 | 9 | 3 |
| [Algorithms](#algorithms) | 24 | 0.967 | 0.957 – 0.980 | Mixed | 5 | 5 | 14 |
| [Strings](#strings) | 12 | 2.259 | 2.169 – 2.302 | Blood | 9 | 3 | 0 |
| [Applications](#applications) | 15 | 1.451 | 1.431 – 1.475 | Blood | 6 | 6 | 3 |
| [File I/O](#file-io) | 12 | 1.006 | 0.982 – 1.034 | Mixed | 0 | 0 | 12 |
| [Networking](#networking) | 12 | 1.012 | 0.971 – 1.033 | Mixed | 0 | 0 | 12 |
| [Async](#async) | 8 | 0.997 | 0.984 – 1.017 | Mixed | 0 | 0 | 8 |
| [Concurrency](#concurrency) | 4 | 1.010 | 0.984 – 1.025 | Mixed | 0 | 0 | 4 |
| [Scalability](#scalability) | 4 | 0.999 | 0.984 – 1.015 | Mixed | 0 | 0 | 4 |
| [Build](#build) | 2 | 0.206 | 0.203 – 0.209 | Zig | 0 | 2 | 0 |
| [Startup](#startup) | 1 | 1.081 | 1.003 – 1.148 | Mixed | 0 | 0 | 1 |
| [Binary size](#binary-size) | 1 | 0.047 | N/A | Zig | 0 | 1 | 0 |

## All 185 results

Each ID matches the [case selector](#run-a-test) and the [summary CSV](research/results/summary.csv). Each chart scales bars within a row. Use the numbers to compare different rows.

### CPU

Inputs count iterations for arithmetic and items for conditionals. Four lanes update four independent values per iteration.

<details>
<summary>View CPU chart</summary>

![CPU paired results in ms for 18 cases](research/results/charts/cpu.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | ALU chain | 100,000 | 0.21360 | 0.21310 | 0.998 | 0.946 – 0.998 | Mixed |
| 5 | ALU chain | 500,000 | 1.00555 | 1.00375 | 0.998 | 0.971 – 1.032 | Mixed |
| 9 | ALU chain | 2,000,000 | 3.87995 | 3.78535 | 0.976 | 0.932 – 1.022 | Mixed |
| 13 | Conditional 1.56% | 65,536 | 0.04765 | 0.04835 | 1.015 | 0.900 – 1.206 | Mixed |
| 16 | Conditional 1.56% | 524,288 | 0.50260 | 0.49500 | 0.985 | 0.967 – 1.024 | Mixed |
| 14 | Conditional 50% | 65,536 | 0.04335 | 0.04225 | 0.975 | 0.820 – 1.096 | Mixed |
| 17 | Conditional 50% | 524,288 | 0.51625 | 0.49785 | 0.964 | 0.940 – 1.020 | Mixed |
| 15 | Conditional ≈100% | 65,536 | 0.04350 | 0.04240 | 0.975 | 0.887 – 1.192 | Mixed |
| 18 | Conditional ≈100% | 524,288 | 0.47855 | 0.48870 | 1.021 | 0.999 – 1.062 | Mixed |
| 4 | FP64 chain | 100,000 | 0.22420 | 0.23355 | 1.042 | 0.993 – 1.057 | Mixed |
| 8 | FP64 chain | 500,000 | 1.03790 | 1.07060 | 1.032 | 0.976 – 1.068 | Mixed |
| 12 | FP64 chain | 2,000,000 | 4.21605 | 4.20470 | 0.997 | 0.967 – 1.031 | Mixed |
| 2 | Four lanes | 100,000 | 0.25035 | 0.31700 | 1.266 | 1.222 – 1.312 | Blood |
| 6 | Four lanes | 500,000 | 1.25620 | 1.53790 | 1.224 | 1.198 – 1.281 | Blood |
| 10 | Four lanes | 2,000,000 | 4.72965 | 6.00290 | 1.269 | 1.242 – 1.301 | Blood |
| 3 | Integer division | 100,000 | 1.10240 | 1.06730 | 0.968 | 0.930 – 1.022 | Mixed |
| 7 | Integer division | 500,000 | 5.12640 | 5.15115 | 1.005 | 0.991 – 1.046 | Mixed |
| 11 | Integer division | 2,000,000 | 20.06770 | 20.16375 | 1.005 | 0.971 – 1.021 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Stress

The long chains depend on the previous result. The image test thresholds a 64 MiB buffer.

![Stress paired results in ms for 3 cases](research/results/charts/stress.svg)

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 181 | Large image threshold | 64 MiB | 8.01015 | 23.99485 | 2.996 | 2.883 – 3.153 | Blood |
| 179 | Long ALU chain | 100,000,000 | 182.10635 | 180.83435 | 0.993 | 0.987 – 1.003 | Mixed |
| 180 | Long ALU chain | 1,000,000,000 | 1,830.40785 | 1,828.91700 | 0.999 | 0.996 – 1.009 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Matrix

Input is the side length of each square FP64 matrix. Tile32 uses 32 × 32 blocks. Each order must return the same matrix.

![Matrix paired results in ms for 9 cases](research/results/charts/matrix.svg)

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 130 | IJK | 64 | 0.27480 | 0.16585 | 0.604 | 0.580 – 0.679 | Zig |
| 133 | IJK | 128 | 2.57895 | 1.93050 | 0.749 | 0.722 – 0.780 | Zig |
| 136 | IJK | 192 | 8.10285 | 6.87595 | 0.849 | 0.825 – 0.874 | Zig |
| 131 | IKJ | 64 | 0.09305 | 0.11790 | 1.267 | 1.214 – 1.362 | Blood |
| 134 | IKJ | 128 | 0.49720 | 0.93250 | 1.876 | 1.800 – 1.931 | Blood |
| 137 | IKJ | 192 | 1.56305 | 3.20710 | 2.052 | 1.964 – 2.153 | Blood |
| 132 | Tile32 | 64 | 0.17160 | 0.13620 | 0.794 | 0.767 – 0.804 | Zig |
| 135 | Tile32 | 128 | 1.21955 | 0.96850 | 0.794 | 0.767 – 0.819 | Zig |
| 138 | Tile32 | 192 | 4.58650 | 3.73320 | 0.814 | 0.776 – 0.860 | Zig |

[Categories](#category-results) · [Run a test](#run-a-test)

### Math

Inputs count integer pairs or FP64 elements. The stencil uses three neighboring elements.

<details>
<summary>View Math chart</summary>

![Math paired results in ms for 12 cases](research/results/charts/math.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 105 | 3-point stencil | 16,384 | 0.00680 | 0.01005 | 1.478 | 1.395 – 1.644 | Blood |
| 114 | 3-point stencil | 131,072 | 0.10815 | 0.16235 | 1.501 | 1.327 – 1.648 | Blood |
| 123 | 3-point stencil | 1,048,576 | 1.05170 | 1.27195 | 1.209 | 1.113 – 1.247 | Blood |
| 104 | Cubic polynomial | 16,384 | 0.00700 | 0.01085 | 1.550 | 1.405 – 1.623 | Blood |
| 113 | Cubic polynomial | 131,072 | 0.11860 | 0.14855 | 1.253 | 1.170 – 1.378 | Blood |
| 122 | Cubic polynomial | 1,048,576 | 1.83450 | 1.79350 | 0.978 | 0.933 – 1.250 | Mixed |
| 103 | Dot product | 16,384 | 0.01895 | 0.01870 | 0.987 | 0.948 – 1.022 | Mixed |
| 112 | Dot product | 131,072 | 0.19080 | 0.18365 | 0.963 | 0.901 – 1.065 | Mixed |
| 121 | Dot product | 1,048,576 | 1.56680 | 1.51235 | 0.965 | 0.943 – 0.979 | Mixed |
| 40 | Euclidean GCD | 8,192 | 1.27265 | 1.28660 | 1.011 | 0.968 – 1.036 | Mixed |
| 54 | Euclidean GCD | 65,536 | 9.85650 | 9.77300 | 0.992 | 0.963 – 1.023 | Mixed |
| 68 | Euclidean GCD | 262,144 | 38.44635 | 38.08955 | 0.991 | 0.967 – 1.009 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Optimization

These scalar-source loops allow compiler vectorization. Compare each result with the matching explicit vector loop in the SIMD section.

<details>
<summary>View Optimization chart</summary>

![Optimization paired results in ms for 9 cases](research/results/charts/optimization.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 106 | Scalar add | 16,384 | 0.00680 | 0.00995 | 1.463 | 1.304 – 1.592 | Blood |
| 115 | Scalar add | 131,072 | 0.11335 | 0.13595 | 1.199 | 1.124 – 1.306 | Blood |
| 124 | Scalar add | 1,048,576 | 1.29810 | 1.57145 | 1.211 | 1.166 – 1.304 | Blood |
| 107 | Scalar multiply | 16,384 | 0.00670 | 0.00940 | 1.403 | 1.215 – 1.612 | Blood |
| 116 | Scalar multiply | 131,072 | 0.10925 | 0.13325 | 1.220 | 1.151 – 1.303 | Blood |
| 125 | Scalar multiply | 1,048,576 | 1.34125 | 1.47475 | 1.100 | 1.081 – 1.128 | Blood |
| 111 | Scalar triad | 16,384 | 0.00690 | 0.01040 | 1.507 | 1.337 – 1.870 | Blood |
| 120 | Scalar triad | 131,072 | 0.12100 | 0.15135 | 1.251 | 1.192 – 1.366 | Blood |
| 129 | Scalar triad | 1,048,576 | 1.36200 | 1.51375 | 1.111 | 1.053 – 1.156 | Blood |

[Categories](#category-results) · [Run a test](#run-a-test)

### SIMD

Each explicit vector contains four FP64 lanes. The triad computes A + 3B.

<details>
<summary>View SIMD chart</summary>

![SIMD paired results in ms for 9 cases](research/results/charts/simd.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 108 | Vector add | 16,384 | 0.00960 | 0.00660 | 0.688 | 0.680 – 0.707 | Zig |
| 117 | Vector add | 131,072 | 0.14425 | 0.11645 | 0.807 | 0.755 – 0.888 | Zig |
| 126 | Vector add | 1,048,576 | 1.49700 | 1.32325 | 0.884 | 0.845 – 0.920 | Zig |
| 109 | Vector multiply | 16,384 | 0.01540 | 0.01175 | 0.763 | 0.695 – 0.925 | Zig |
| 118 | Vector multiply | 131,072 | 0.13520 | 0.11960 | 0.885 | 0.789 – 0.927 | Zig |
| 127 | Vector multiply | 1,048,576 | 1.46875 | 1.34755 | 0.917 | 0.900 – 0.962 | Zig |
| 110 | Vector triad | 16,384 | 0.01015 | 0.00660 | 0.650 | 0.582 – 0.670 | Zig |
| 119 | Vector triad | 131,072 | 0.16885 | 0.15080 | 0.893 | 0.756 – 1.003 | Mixed |
| 128 | Vector triad | 1,048,576 | 1.49270 | 1.34995 | 0.904 | 0.854 – 0.945 | Zig |

[Categories](#category-results) · [Run a test](#run-a-test)

### Memory

Each sequential sum processes 32 MiB of logical traffic. Working set size varies. Dependent loads follow a permutation. Gather inputs count elements.

<details>
<summary>View Memory chart</summary>

![Memory paired results in ms for 15 cases](research/results/charts/memory.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 20 | Dependent loads | 16 KiB | 0.43250 | 0.43105 | 0.997 | 0.958 – 1.024 | Mixed |
| 22 | Dependent loads | 128 KiB | 1.00065 | 0.93570 | 0.935 | 0.905 – 0.973 | Zig |
| 24 | Dependent loads | 512 KiB | 2.54560 | 2.48740 | 0.977 | 0.928 – 1.033 | Mixed |
| 26 | Dependent loads | 2,048 KiB | 5.84400 | 5.60820 | 0.960 | 0.868 – 1.125 | Mixed |
| 28 | Dependent loads | 8,192 KiB | 9.21345 | 9.37535 | 1.018 | 0.909 – 1.114 | Mixed |
| 30 | Dependent loads | 32,768 KiB | 12.71595 | 13.20860 | 1.039 | 1.004 – 1.112 | Mixed |
| 33 | Indirect gather | 8,192 | 0.01600 | 0.00540 | 0.338 | 0.329 – 0.346 | Zig |
| 47 | Indirect gather | 65,536 | 0.15500 | 0.08650 | 0.558 | 0.534 – 0.597 | Zig |
| 61 | Indirect gather | 262,144 | 0.76435 | 0.64440 | 0.843 | 0.772 – 0.896 | Zig |
| 19 | Sequential sum | 16 KiB | 0.29025 | 1.24275 | 4.282 | 4.182 – 4.419 | Blood |
| 21 | Sequential sum | 128 KiB | 0.34465 | 1.26390 | 3.667 | 3.537 – 3.734 | Blood |
| 23 | Sequential sum | 512 KiB | 0.59650 | 1.35210 | 2.267 | 2.195 – 2.379 | Blood |
| 25 | Sequential sum | 2,048 KiB | 0.63490 | 1.38780 | 2.186 | 2.009 – 2.339 | Blood |
| 27 | Sequential sum | 8,192 KiB | 2.23185 | 2.78775 | 1.249 | 1.149 – 1.330 | Blood |
| 29 | Sequential sum | 32,768 KiB | 2.63105 | 3.17845 | 1.208 | 1.167 – 1.248 | Blood |

[Categories](#category-results) · [Run a test](#run-a-test)

### Containers

Inputs count items. Growing vector includes dynamic allocation. The other tests use preallocated storage.

<details>
<summary>View Containers chart</summary>

![Containers paired results in ms for 15 cases](research/results/charts/containers.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 38 | Bitset | 8,192 | 0.00760 | 0.00650 | 0.855 | 0.832 – 0.882 | Zig |
| 52 | Bitset | 65,536 | 0.07630 | 0.06610 | 0.866 | 0.803 – 0.933 | Zig |
| 66 | Bitset | 262,144 | 0.35770 | 0.32090 | 0.897 | 0.858 – 0.933 | Zig |
| 41 | Growing vector | 8,192 | 0.00790 | 0.01040 | 1.316 | 1.281 – 1.377 | Blood |
| 55 | Growing vector | 65,536 | 0.07845 | 0.10365 | 1.321 | 1.195 – 1.443 | Blood |
| 69 | Growing vector | 262,144 | 0.71110 | 0.71040 | 0.999 | 0.845 – 1.115 | Mixed |
| 37 | Linear probing | 8,192 | 0.03770 | 0.04100 | 1.088 | 1.044 – 1.120 | Blood |
| 51 | Linear probing | 65,536 | 0.41650 | 0.44110 | 1.059 | 0.982 – 1.116 | Mixed |
| 65 | Linear probing | 262,144 | 2.51310 | 2.61185 | 1.039 | 1.009 – 1.090 | Mixed |
| 36 | Ring buffer | 8,192 | 0.00520 | 0.00430 | 0.827 | 0.811 – 0.846 | Zig |
| 50 | Ring buffer | 65,536 | 0.04180 | 0.03700 | 0.885 | 0.831 – 0.960 | Zig |
| 64 | Ring buffer | 262,144 | 0.22170 | 0.18350 | 0.828 | 0.776 – 0.918 | Zig |
| 35 | Stack | 8,192 | 0.03495 | 0.03070 | 0.878 | 0.844 – 0.930 | Zig |
| 49 | Stack | 65,536 | 0.27450 | 0.25680 | 0.936 | 0.908 – 0.979 | Zig |
| 63 | Stack | 262,144 | 1.20205 | 1.12285 | 0.934 | 0.889 – 0.994 | Zig |

[Categories](#category-results) · [Run a test](#run-a-test)

### Algorithms

Input is the number of items or the sieve upper bound. Heapsort covers three input distributions.

<details>
<summary>View Algorithms chart</summary>

![Algorithms paired results in ms for 24 cases](research/results/charts/algorithms.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 34 | Binary search | 8,192 | 0.62345 | 0.61100 | 0.980 | 0.924 – 1.027 | Mixed |
| 48 | Binary search | 65,536 | 8.13785 | 7.84930 | 0.965 | 0.947 – 0.998 | Mixed |
| 62 | Binary search | 262,144 | 44.25760 | 43.09260 | 0.974 | 0.942 – 1.011 | Mixed |
| 39 | Counting sort | 8,192 | 0.00990 | 0.00770 | 0.778 | 0.689 – 0.838 | Zig |
| 53 | Counting sort | 65,536 | 0.07240 | 0.07185 | 0.992 | 0.888 – 1.060 | Mixed |
| 67 | Counting sort | 262,144 | 0.36480 | 0.36435 | 0.999 | 0.927 – 1.055 | Mixed |
| 43 | Heapsort ascending | 8,192 | 0.38895 | 0.38875 | 0.999 | 0.978 – 1.034 | Mixed |
| 57 | Heapsort ascending | 65,536 | 2.94520 | 3.02115 | 1.026 | 0.979 – 1.075 | Mixed |
| 71 | Heapsort ascending | 262,144 | 13.97295 | 13.80715 | 0.988 | 0.962 – 1.021 | Mixed |
| 44 | Heapsort duplicates | 8,192 | 0.51025 | 0.51815 | 1.015 | 0.997 – 1.046 | Mixed |
| 58 | Heapsort duplicates | 65,536 | 3.34955 | 3.50950 | 1.048 | 0.991 – 1.079 | Mixed |
| 72 | Heapsort duplicates | 262,144 | 15.33780 | 15.23600 | 0.993 | 0.974 – 1.029 | Mixed |
| 42 | Heapsort random | 8,192 | 0.54695 | 0.55255 | 1.010 | 0.962 – 1.040 | Mixed |
| 56 | Heapsort random | 65,536 | 5.69230 | 6.10460 | 1.072 | 1.010 – 1.111 | Blood |
| 70 | Heapsort random | 262,144 | 27.09455 | 28.47495 | 1.051 | 1.007 – 1.083 | Blood |
| 31 | Histogram | 8,192 | 0.00560 | 0.00515 | 0.920 | 0.852 – 1.045 | Mixed |
| 45 | Histogram | 65,536 | 0.04870 | 0.04245 | 0.872 | 0.832 – 0.976 | Zig |
| 59 | Histogram | 262,144 | 0.23275 | 0.21895 | 0.941 | 0.890 – 1.008 | Mixed |
| 32 | Prefix scan | 8,192 | 0.00530 | 0.00345 | 0.651 | 0.630 – 0.712 | Zig |
| 46 | Prefix scan | 65,536 | 0.04630 | 0.03830 | 0.827 | 0.765 – 0.950 | Zig |
| 60 | Prefix scan | 262,144 | 0.24070 | 0.22105 | 0.918 | 0.854 – 0.967 | Zig |
| 73 | Prime sieve | 100,000 | 0.10715 | 0.12285 | 1.147 | 1.121 – 1.165 | Blood |
| 74 | Prime sieve | 500,000 | 0.74260 | 0.81630 | 1.099 | 1.037 – 1.156 | Blood |
| 75 | Prime sieve | 2,000,000 | 3.70695 | 4.11140 | 1.109 | 1.074 – 1.183 | Blood |

[Categories](#category-results) · [Run a test](#run-a-test)

### Strings

Inputs are byte lengths. UTF-8 counting uses valid text. Literal search counts occurrences of the lowercase string get.

<details>
<summary>View Strings chart</summary>

![Strings paired results in ms for 12 cases](research/results/charts/strings.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 76 | ASCII uppercase | 32,768 B | 0.00200 | 0.01680 | 8.400 | 7.952 – 9.333 | Blood |
| 85 | ASCII uppercase | 262,144 B | 0.01295 | 0.13540 | 10.456 | 6.703 – 11.321 | Blood |
| 94 | ASCII uppercase | 1,048,576 B | 0.07990 | 0.53900 | 6.746 | 6.364 – 7.430 | Blood |
| 78 | Find get | 32,768 B | 0.02000 | 0.00980 | 0.490 | 0.475 – 0.512 | Zig |
| 87 | Find get | 262,144 B | 0.15595 | 0.07420 | 0.476 | 0.475 – 0.498 | Zig |
| 96 | Find get | 1,048,576 B | 0.62430 | 0.30890 | 0.495 | 0.475 – 0.518 | Zig |
| 83 | UTF-8 codepoints | 33,792 B | 0.00420 | 0.01180 | 2.810 | 2.786 – 2.810 | Blood |
| 92 | UTF-8 codepoints | 270,336 B | 0.03345 | 0.09685 | 2.895 | 2.672 – 3.034 | Blood |
| 101 | UTF-8 codepoints | 1,081,344 B | 0.15210 | 0.44155 | 2.903 | 2.762 – 3.051 | Blood |
| 77 | Word boundaries | 32,768 B | 0.00740 | 0.01595 | 2.155 | 2.127 – 2.183 | Blood |
| 86 | Word boundaries | 262,144 B | 0.06240 | 0.13610 | 2.181 | 2.129 – 2.246 | Blood |
| 95 | Word boundaries | 1,048,576 B | 0.24170 | 0.56185 | 2.325 | 2.212 – 2.460 | Blood |

[Categories](#category-results) · [Run a test](#run-a-test)

### Applications

These kernels process deterministic text, records and byte images. Parsing covers the specified input formats.

<details>
<summary>View Applications chart</summary>

![Applications paired results in ms for 15 cases](research/results/charts/applications.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 79 | CSV numeric sum | 32,768 B | 0.02120 | 0.01870 | 0.882 | 0.858 – 0.915 | Zig |
| 88 | CSV numeric sum | 262,144 B | 0.18035 | 0.15660 | 0.868 | 0.832 – 0.925 | Zig |
| 97 | CSV numeric sum | 1,048,576 B | 0.75445 | 0.65410 | 0.867 | 0.843 – 0.927 | Zig |
| 82 | Image threshold | 32,768 B | 0.00160 | 0.00930 | 5.812 | 5.750 – 6.200 | Blood |
| 91 | Image threshold | 262,144 B | 0.01285 | 0.07870 | 6.125 | 5.535 – 6.527 | Blood |
| 100 | Image threshold | 1,048,576 B | 0.09320 | 0.37535 | 4.027 | 3.439 – 4.715 | Blood |
| 84 | JSON minify | 38,432 B | 0.06355 | 0.04305 | 0.677 | 0.658 – 0.691 | Zig |
| 93 | JSON minify | 307,503 B | 0.50645 | 0.34635 | 0.684 | 0.660 – 0.711 | Zig |
| 102 | JSON minify | 1,230,006 B | 2.06125 | 1.39940 | 0.679 | 0.658 – 0.701 | Zig |
| 80 | Log 5xx count | 32,756 B | 0.00870 | 0.01760 | 2.023 | 2.017 – 2.052 | Blood |
| 89 | Log 5xx count | 262,124 B | 0.06850 | 0.14510 | 2.118 | 2.075 – 2.237 | Blood |
| 98 | Log 5xx count | 1,048,572 B | 0.32100 | 0.66425 | 2.069 | 2.014 – 2.131 | Blood |
| 81 | Run-length encoding | 32,544 B | 0.02600 | 0.02560 | 0.985 | 0.981 – 0.988 | Mixed |
| 90 | Run-length encoding | 262,080 B | 0.21235 | 0.21665 | 1.020 | 0.983 – 1.054 | Mixed |
| 99 | Run-length encoding | 1,048,320 B | 0.98620 | 0.98075 | 0.994 | 0.961 – 1.040 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### File I/O

Each input lists total payload and chunk size. Opening, truncation, verification and durable storage flushes are outside timing.

<details>
<summary>View File I/O chart</summary>

![File I/O paired results in ms for 12 cases](research/results/charts/file-io.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 140 | Buffered write | 256 KiB / 1 KiB chunks | 0.16555 | 0.16660 | 1.006 | 0.964 – 1.076 | Mixed |
| 142 | Buffered write | 256 KiB / 16 KiB chunks | 0.06905 | 0.06725 | 0.974 | 0.919 – 1.120 | Mixed |
| 144 | Buffered write | 256 KiB / 64 KiB chunks | 0.07045 | 0.06825 | 0.969 | 0.859 – 1.074 | Mixed |
| 146 | Buffered write | 4,096 KiB / 1 KiB chunks | 2.86335 | 2.87465 | 1.004 | 0.972 – 1.034 | Mixed |
| 148 | Buffered write | 4,096 KiB / 16 KiB chunks | 1.24750 | 1.26515 | 1.014 | 0.996 – 1.063 | Mixed |
| 150 | Buffered write | 4,096 KiB / 64 KiB chunks | 1.20270 | 1.18335 | 0.984 | 0.935 – 1.021 | Mixed |
| 139 | Cached read | 256 KiB / 1 KiB chunks | 0.08790 | 0.08765 | 0.997 | 0.940 – 1.048 | Mixed |
| 141 | Cached read | 256 KiB / 16 KiB chunks | 0.03365 | 0.03275 | 0.973 | 0.851 – 1.152 | Mixed |
| 143 | Cached read | 256 KiB / 64 KiB chunks | 0.02770 | 0.03030 | 1.094 | 0.873 – 1.265 | Mixed |
| 145 | Cached read | 4,096 KiB / 1 KiB chunks | 1.79790 | 1.80395 | 1.003 | 0.956 – 1.049 | Mixed |
| 147 | Cached read | 4,096 KiB / 16 KiB chunks | 0.71670 | 0.73545 | 1.026 | 0.982 – 1.089 | Mixed |
| 149 | Cached read | 4,096 KiB / 64 KiB chunks | 0.60905 | 0.62895 | 1.033 | 0.994 – 1.069 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Networking

Payload bytes × round trips over an established local connection. A single request measures round-trip latency. A batch measures total elapsed time.

<details>
<summary>View Networking chart</summary>

![Networking paired results in ms for 12 cases](research/results/charts/networking.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 151 | TCP loopback | 64 B × 1 | 0.08400 | 0.08670 | 1.032 | 0.938 – 1.120 | Mixed |
| 152 | TCP loopback | 64 B × 128 | 10.32605 | 10.63350 | 1.030 | 0.981 – 1.075 | Mixed |
| 153 | TCP loopback | 1,024 B × 1 | 0.07810 | 0.07905 | 1.012 | 0.985 – 1.095 | Mixed |
| 154 | TCP loopback | 1,024 B × 128 | 10.67175 | 10.55690 | 0.989 | 0.936 – 1.060 | Mixed |
| 155 | TCP loopback | 16,384 B × 1 | 0.08660 | 0.08605 | 0.994 | 0.944 – 1.026 | Mixed |
| 156 | TCP loopback | 16,384 B × 128 | 11.75640 | 11.53215 | 0.981 | 0.955 – 1.009 | Mixed |
| 157 | Unix stream | 64 B × 1 | 0.05910 | 0.05810 | 0.983 | 0.837 – 0.994 | Mixed |
| 158 | Unix stream | 64 B × 128 | 5.29195 | 5.43475 | 1.027 | 0.940 – 1.142 | Mixed |
| 159 | Unix stream | 1,024 B × 1 | 0.07855 | 0.08420 | 1.072 | 0.781 – 1.230 | Mixed |
| 160 | Unix stream | 1,024 B × 128 | 5.50435 | 5.53195 | 1.005 | 0.868 – 1.134 | Mixed |
| 161 | Unix stream | 16,384 B × 1 | 0.08650 | 0.08690 | 1.005 | 0.909 – 1.057 | Mixed |
| 162 | Unix stream | 16,384 B × 128 | 6.60900 | 6.72515 | 1.018 | 0.911 – 1.147 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Async

A single nonblocking pump processes 256-byte Unix datagrams across the specified lanes.

<details>
<summary>View Async chart</summary>

![Async paired results in ms for 8 cases](research/results/charts/async.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 163 | Nonblocking datagrams | 1 lane / 256 packets | 0.27930 | 0.28525 | 1.021 | 1.000 – 1.062 | Mixed |
| 164 | Nonblocking datagrams | 1 lane / 2,048 packets | 2.27365 | 2.26680 | 0.997 | 0.963 – 1.023 | Mixed |
| 165 | Nonblocking datagrams | 4 lanes / 256 packets | 0.27125 | 0.26850 | 0.990 | 0.952 – 1.040 | Mixed |
| 166 | Nonblocking datagrams | 4 lanes / 2,048 packets | 2.21705 | 2.24020 | 1.010 | 0.960 – 1.053 | Mixed |
| 167 | Nonblocking datagrams | 16 lanes / 256 packets | 0.29365 | 0.29440 | 1.003 | 0.962 – 1.085 | Mixed |
| 168 | Nonblocking datagrams | 16 lanes / 2,048 packets | 2.29325 | 2.31960 | 1.011 | 0.979 – 1.033 | Mixed |
| 169 | Nonblocking datagrams | 32 lanes / 256 packets | 0.32000 | 0.30515 | 0.954 | 0.932 – 1.036 | Mixed |
| 170 | Nonblocking datagrams | 32 lanes / 2,048 packets | 2.61275 | 2.59335 | 0.993 | 0.913 – 1.073 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Concurrency

Each worker performs 400,000 updates. Total work grows with the worker count.

<details>
<summary>View Concurrency chart</summary>

![Concurrency paired results in ms for 4 cases](research/results/charts/concurrency.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 172 | Fixed work per thread | 1 worker | 0.80920 | 0.80130 | 0.990 | 0.954 – 1.020 | Mixed |
| 174 | Fixed work per thread | 2 workers | 0.83310 | 0.84340 | 1.012 | 0.968 – 1.048 | Mixed |
| 176 | Fixed work per thread | 4 workers | 0.89750 | 0.91835 | 1.023 | 0.970 – 1.059 | Mixed |
| 178 | Fixed work per thread | 8 workers | 1.01575 | 1.02910 | 1.013 | 0.965 – 1.044 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Scalability

All worker counts share eight chains of 300,000 updates each. This keeps total work fixed.

![Scalability paired results in ms for 4 cases](research/results/charts/scalability.svg)

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 171 | Fixed work | 1 worker | 4.52480 | 4.42565 | 0.978 | 0.954 – 1.006 | Mixed |
| 173 | Fixed work | 2 workers | 2.24110 | 2.29830 | 1.026 | 1.000 – 1.058 | Mixed |
| 175 | Fixed work | 4 workers | 1.29560 | 1.29650 | 1.001 | 0.977 – 1.028 | Mixed |
| 177 | Fixed work | 8 workers | 0.79990 | 0.79240 | 0.991 | 0.952 – 1.027 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Build

New projects use fresh local directories. Warm rebuilds reuse caches. Global toolchain caches remain available.

<details>
<summary>View Build chart</summary>

![Build paired results in ms for 2 cases](research/results/charts/build.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 182 | New project | tiny CLI | 1,559.00332 | 112.80008 | 0.072 | 0.070 – 0.074 | Zig |
| 183 | Warm rebuild | tiny CLI | 186.77299 | 109.83062 | 0.588 | 0.579 – 0.597 | Zig |

[Categories](#category-results) · [Run a test](#run-a-test)

### Startup

Launch through exit includes process dispatch, loading and capture of the same six bytes of output.

<details>
<summary>View Startup chart</summary>

![Startup paired results in ms for 1 case](research/results/charts/startup.svg)

</details>

| ID | Workload | Input | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 184 | Launch to exit | tiny CLI | 0.60251 | 0.65161 | 1.081 | 1.003 – 1.148 | Mixed |

[Categories](#category-results) · [Run a test](#run-a-test)

### Binary size

One measurement per stripped ELF executable. The smaller file wins. A sampling interval does not apply.

<details>
<summary>View Binary size chart</summary>

![Binary size paired results in bytes for 1 case](research/results/charts/binary-size.svg)

</details>

| ID | Workload | Input | Blood bytes | Zig bytes | Z/B | 95% interval | Lead |
|---:|---|---|---:|---:|---:|---:|---|
| 185 | Stripped ELF | tiny CLI | 112,976 | 5,344 | 0.047 | N/A | Zig |

[Categories](#category-results) · [Run a test](#run-a-test)

<!-- END GENERATED BENCHMARKS -->
