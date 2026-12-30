# Blood vs Zig on Linux

Intel(R) Core(TM) i5-10210U CPU @ 1.60GHz · Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.43 · 2026-12-30 UTC

blood 0.0.26 (#9278c48e, store vintage #33f2e756) · Zig 0.17.1 · 185 matched cases · 11,042 observations including binary sizes.

[Interactive dashboard](report.html) · [Raw data](raw.csv) · [Summary](summary.csv) · [JSON](report.json) · [Method](../README.md)

![Relative throughput with 95% intervals](categories.svg)

## Category results

Ratios above 1 favor Blood. The last three columns count individual case leads. Mixed includes small or uncertain differences.

| Category | Cases | Ratio | 95% interval | Category lead | Blood | Zig | Mixed |
|---|---:|---:|---:|---|---:|---:|---:|
| Algorithms | 24 | 0.967 | 0.957 – 0.980 | Mixed | 5 | 5 | 14 |
| Applications | 15 | 1.451 | 1.431 – 1.475 | Blood | 6 | 6 | 3 |
| Async | 8 | 0.997 | 0.984 – 1.017 | Mixed | 0 | 0 | 8 |
| Binary size | 1 | 0.047 | N/A | Zig | 0 | 1 | 0 |
| Build | 2 | 0.206 | 0.203 – 0.209 | Zig | 0 | 2 | 0 |
| CPU | 18 | 1.029 | 1.013 – 1.053 | Mixed | 3 | 0 | 15 |
| Concurrency | 4 | 1.010 | 0.984 – 1.025 | Mixed | 0 | 0 | 4 |
| Containers | 15 | 0.971 | 0.956 – 0.988 | Mixed | 3 | 9 | 3 |
| File I/O | 12 | 1.006 | 0.982 – 1.034 | Mixed | 0 | 0 | 12 |
| Math | 12 | 1.136 | 1.119 – 1.169 | Blood | 5 | 0 | 7 |
| Matrix | 9 | 0.995 | 0.984 – 1.015 | Mixed | 3 | 6 | 0 |
| Memory | 15 | 1.057 | 1.041 – 1.076 | Blood | 6 | 4 | 5 |
| Networking | 12 | 1.012 | 0.971 – 1.033 | Mixed | 0 | 0 | 12 |
| Optimization | 9 | 1.266 | 1.235 – 1.314 | Blood | 9 | 0 | 0 |
| SIMD | 9 | 0.816 | 0.792 – 0.842 | Zig | 0 | 8 | 1 |
| Scalability | 4 | 0.999 | 0.984 – 1.015 | Mixed | 0 | 0 | 4 |
| Startup | 1 | 1.081 | 1.003 – 1.148 | Mixed | 0 | 0 | 1 |
| Stress | 3 | 1.727 | 1.695 – 1.775 | Blood | 1 | 0 | 2 |
| Strings | 12 | 2.259 | 2.169 – 2.302 | Blood | 9 | 3 | 0 |

## Findings and recommendations

**Long runs**  The billion-update chain took 1.83 and 1.83 s for Blood and Zig. The loop depends on its preceding result. Try independent chains when the application permits it.

**Data locality**  At 32 MiB, dependent reads took 127.16 and 132.08 ns per load for Blood and Zig. Compare that with 1.44 and 1.44 ns at 16 KiB. Group related records and batch independent lookups.

**Loop order**  At 192 × 192, switching from IJK to IKJ changed throughput by 5.18× for Blood and 2.14× for Zig. Start with contiguous row traversal and tune tile size separately.

**Compiler optimization**  For 16,384 FP64 elements, explicit four-wide triad throughput divided by scalar-source throughput was 0.68× in Blood and 1.58× in Zig. Check generated instructions before replacing compiler-vectorizable loops.

**Container growth**  The 262,144-item vector requested 4.00 and 8.84 MiB through intercepted allocation calls in Blood and Zig. Reserve capacity before appending known volumes. Requested bytes accumulate across reallocations.

**Scaling**  Eight workers versus one delivered 5.66× and 5.59× throughput for Blood and Zig. Check larger task sizes before choosing a thread count.

**Build workflow**  For the tiny CLI, warm rebuilds took 186.77 and 109.83 ms in Blood and Zig. New project builds took 1,559.00 and 112.80 ms. Reuse caches and measure real project builds before extrapolating.

**Energy efficiency**  N/A. No package energy readings were available. Repeat on hardware with a readable package energy meter. Record idle baseline and joules per completed unit.


## Reading the results

- Blood release O3 vs Zig ReleaseFast, native CPU. Timing is monotonic wall time. Memory is worker peak RSS in KiB including inputs, buffers and runtime.
- A speed ratio above 1 favors Blood. Ratio is Zig median time divided by Blood median time. The size row compares stripped bytes. No composite score mixes bytes with timings.
- The 95% percentile intervals use 2,000 paired bootstrap samples. A lead needs at least 5% throughput advantage, an interval excluding parity and at least 75% paired wins. No multiple-testing correction. Treat these as exploratory comparisons.
- Category ratios weight each workload family equally, then each size within a family. Intervals resample paired rounds within the fixed case set. They describe this run, not other machines.
- P95 is across timed batches. Per-unit latency is amortized batch time divided by work. TCP includes the echo round trip. The peer and kernel are excluded from hardware counts.
- Perf events count caller user mode, including dispatch and timer overhead. Allocation metrics count intercepted libc allocation requests, including reallocations. Internal arenas and direct mmap are outside that metric.
- N/A indicates unavailable or inapplicable data. Multi-worker counters are omitted because caller-only events exclude worker threads. Startup, build and binary-size rows have no worker telemetry.
- Energy and performance per watt are N/A. No usable package energy counter was exposed to this WSL session. Runtime-specific schedulers and durable disk writes are outside these common-driver tests.

## Algorithms

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Histogram | 8192 | 30 | 0.00560 | 0.00515 | 0.920 | 0.852 – 1.045 | Mixed |
| Prefix scan | 8192 | 30 | 0.00530 | 0.00345 | 0.651 | 0.630 – 0.712 | Zig |
| Binary search | 8192 | 30 | 0.62345 | 0.61100 | 0.980 | 0.924 – 1.027 | Mixed |
| Counting sort | 8192 | 30 | 0.00990 | 0.00770 | 0.778 | 0.689 – 0.838 | Zig |
| Heapsort random | 8192 | 30 | 0.54695 | 0.55255 | 1.010 | 0.962 – 1.040 | Mixed |
| Heapsort ascending | 8192 | 30 | 0.38895 | 0.38875 | 0.999 | 0.978 – 1.034 | Mixed |
| Heapsort duplicates | 8192 | 30 | 0.51025 | 0.51815 | 1.015 | 0.997 – 1.046 | Mixed |
| Histogram | 65536 | 30 | 0.04870 | 0.04245 | 0.872 | 0.832 – 0.976 | Zig |
| Prefix scan | 65536 | 30 | 0.04630 | 0.03830 | 0.827 | 0.765 – 0.950 | Zig |
| Binary search | 65536 | 30 | 8.13785 | 7.84930 | 0.965 | 0.947 – 0.998 | Mixed |
| Counting sort | 65536 | 30 | 0.07240 | 0.07185 | 0.992 | 0.888 – 1.060 | Mixed |
| Heapsort random | 65536 | 30 | 5.69230 | 6.10460 | 1.072 | 1.010 – 1.111 | Blood |
| Heapsort ascending | 65536 | 30 | 2.94520 | 3.02115 | 1.026 | 0.979 – 1.075 | Mixed |
| Heapsort duplicates | 65536 | 30 | 3.34955 | 3.50950 | 1.048 | 0.991 – 1.079 | Mixed |
| Histogram | 262144 | 30 | 0.23275 | 0.21895 | 0.941 | 0.890 – 1.008 | Mixed |
| Prefix scan | 262144 | 30 | 0.24070 | 0.22105 | 0.918 | 0.854 – 0.967 | Zig |
| Binary search | 262144 | 30 | 44.25760 | 43.09260 | 0.974 | 0.942 – 1.011 | Mixed |
| Counting sort | 262144 | 30 | 0.36480 | 0.36435 | 0.999 | 0.927 – 1.055 | Mixed |
| Heapsort random | 262144 | 30 | 27.09455 | 28.47495 | 1.051 | 1.007 – 1.083 | Blood |
| Heapsort ascending | 262144 | 30 | 13.97295 | 13.80715 | 0.988 | 0.962 – 1.021 | Mixed |
| Heapsort duplicates | 262144 | 30 | 15.33780 | 15.23600 | 0.993 | 0.974 – 1.029 | Mixed |
| Prime sieve | 100000 | 30 | 0.10715 | 0.12285 | 1.147 | 1.121 – 1.165 | Blood |
| Prime sieve | 500000 | 30 | 0.74260 | 0.81630 | 1.099 | 1.037 – 1.156 | Blood |
| Prime sieve | 2000000 | 30 | 3.70695 | 4.11140 | 1.109 | 1.074 – 1.183 | Blood |

## Applications

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| CSV numeric sum | 32768 B | 30 | 0.02120 | 0.01870 | 0.882 | 0.858 – 0.915 | Zig |
| Log 5xx count | 32756 B | 30 | 0.00870 | 0.01760 | 2.023 | 2.017 – 2.052 | Blood |
| Run-length encoding | 32544 B | 30 | 0.02600 | 0.02560 | 0.985 | 0.981 – 0.988 | Mixed |
| Image threshold | 32768 B | 30 | 0.00160 | 0.00930 | 5.812 | 5.750 – 6.200 | Blood |
| JSON minify | 38432 B | 30 | 0.06355 | 0.04305 | 0.677 | 0.658 – 0.691 | Zig |
| CSV numeric sum | 262144 B | 30 | 0.18035 | 0.15660 | 0.868 | 0.832 – 0.925 | Zig |
| Log 5xx count | 262124 B | 30 | 0.06850 | 0.14510 | 2.118 | 2.075 – 2.237 | Blood |
| Run-length encoding | 262080 B | 30 | 0.21235 | 0.21665 | 1.020 | 0.983 – 1.054 | Mixed |
| Image threshold | 262144 B | 30 | 0.01285 | 0.07870 | 6.125 | 5.535 – 6.527 | Blood |
| JSON minify | 307503 B | 30 | 0.50645 | 0.34635 | 0.684 | 0.660 – 0.711 | Zig |
| CSV numeric sum | 1048576 B | 30 | 0.75445 | 0.65410 | 0.867 | 0.843 – 0.927 | Zig |
| Log 5xx count | 1048572 B | 30 | 0.32100 | 0.66425 | 2.069 | 2.014 – 2.131 | Blood |
| Run-length encoding | 1048320 B | 30 | 0.98620 | 0.98075 | 0.994 | 0.961 – 1.040 | Mixed |
| Image threshold | 1048576 B | 30 | 0.09320 | 0.37535 | 4.027 | 3.439 – 4.715 | Blood |
| JSON minify | 1230006 B | 30 | 2.06125 | 1.39940 | 0.679 | 0.658 – 0.701 | Zig |

## Async

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Nonblocking datagrams | 1 lanes / 256 packets | 30 | 0.27930 | 0.28525 | 1.021 | 1.000 – 1.062 | Mixed |
| Nonblocking datagrams | 1 lanes / 2048 packets | 30 | 2.27365 | 2.26680 | 0.997 | 0.963 – 1.023 | Mixed |
| Nonblocking datagrams | 4 lanes / 256 packets | 30 | 0.27125 | 0.26850 | 0.990 | 0.952 – 1.040 | Mixed |
| Nonblocking datagrams | 4 lanes / 2048 packets | 30 | 2.21705 | 2.24020 | 1.010 | 0.960 – 1.053 | Mixed |
| Nonblocking datagrams | 16 lanes / 256 packets | 30 | 0.29365 | 0.29440 | 1.003 | 0.962 – 1.085 | Mixed |
| Nonblocking datagrams | 16 lanes / 2048 packets | 30 | 2.29325 | 2.31960 | 1.011 | 0.979 – 1.033 | Mixed |
| Nonblocking datagrams | 32 lanes / 256 packets | 30 | 0.32000 | 0.30515 | 0.954 | 0.932 – 1.036 | Mixed |
| Nonblocking datagrams | 32 lanes / 2048 packets | 30 | 2.61275 | 2.59335 | 0.993 | 0.913 – 1.073 | Mixed |

## Binary size

| Workload | Input | Pairs | Blood bytes | Zig bytes | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Stripped ELF | tiny CLI | 1 | 112976 | 5344 | 0.047 | N/A | Zig |

## Build

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| New project | tiny CLI | 30 | 1559.00332 | 112.80008 | 0.072 | 0.070 – 0.074 | Zig |
| Warm rebuild | tiny CLI | 30 | 186.77299 | 109.83062 | 0.588 | 0.579 – 0.597 | Zig |

## CPU

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| ALU chain | 100000 | 30 | 0.21360 | 0.21310 | 0.998 | 0.946 – 0.998 | Mixed |
| Four lanes | 100000 | 30 | 0.25035 | 0.31700 | 1.266 | 1.222 – 1.312 | Blood |
| Integer division | 100000 | 30 | 1.10240 | 1.06730 | 0.968 | 0.930 – 1.022 | Mixed |
| FP64 chain | 100000 | 30 | 0.22420 | 0.23355 | 1.042 | 0.993 – 1.057 | Mixed |
| ALU chain | 500000 | 30 | 1.00555 | 1.00375 | 0.998 | 0.971 – 1.032 | Mixed |
| Four lanes | 500000 | 30 | 1.25620 | 1.53790 | 1.224 | 1.198 – 1.281 | Blood |
| Integer division | 500000 | 30 | 5.12640 | 5.15115 | 1.005 | 0.991 – 1.046 | Mixed |
| FP64 chain | 500000 | 30 | 1.03790 | 1.07060 | 1.032 | 0.976 – 1.068 | Mixed |
| ALU chain | 2000000 | 30 | 3.87995 | 3.78535 | 0.976 | 0.932 – 1.022 | Mixed |
| Four lanes | 2000000 | 30 | 4.72965 | 6.00290 | 1.269 | 1.242 – 1.301 | Blood |
| Integer division | 2000000 | 30 | 20.06770 | 20.16375 | 1.005 | 0.971 – 1.021 | Mixed |
| FP64 chain | 2000000 | 30 | 4.21605 | 4.20470 | 0.997 | 0.967 – 1.031 | Mixed |
| Conditional 1.56% | 65536 | 30 | 0.04765 | 0.04835 | 1.015 | 0.900 – 1.206 | Mixed |
| Conditional 50% | 65536 | 30 | 0.04335 | 0.04225 | 0.975 | 0.820 – 1.096 | Mixed |
| Conditional ~100% | 65536 | 30 | 0.04350 | 0.04240 | 0.975 | 0.887 – 1.192 | Mixed |
| Conditional 1.56% | 524288 | 30 | 0.50260 | 0.49500 | 0.985 | 0.967 – 1.024 | Mixed |
| Conditional 50% | 524288 | 30 | 0.51625 | 0.49785 | 0.964 | 0.940 – 1.020 | Mixed |
| Conditional ~100% | 524288 | 30 | 0.47855 | 0.48870 | 1.021 | 0.999 – 1.062 | Mixed |

## Concurrency

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Fixed work per thread | 1 workers | 30 | 0.80920 | 0.80130 | 0.990 | 0.954 – 1.020 | Mixed |
| Fixed work per thread | 2 workers | 30 | 0.83310 | 0.84340 | 1.012 | 0.968 – 1.048 | Mixed |
| Fixed work per thread | 4 workers | 30 | 0.89750 | 0.91835 | 1.023 | 0.970 – 1.059 | Mixed |
| Fixed work per thread | 8 workers | 30 | 1.01575 | 1.02910 | 1.013 | 0.965 – 1.044 | Mixed |

## Containers

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Stack | 8192 | 30 | 0.03495 | 0.03070 | 0.878 | 0.844 – 0.930 | Zig |
| Ring buffer | 8192 | 30 | 0.00520 | 0.00430 | 0.827 | 0.811 – 0.846 | Zig |
| Linear probing | 8192 | 30 | 0.03770 | 0.04100 | 1.088 | 1.044 – 1.120 | Blood |
| Bitset | 8192 | 30 | 0.00760 | 0.00650 | 0.855 | 0.832 – 0.882 | Zig |
| Growing vector | 8192 | 30 | 0.00790 | 0.01040 | 1.316 | 1.281 – 1.377 | Blood |
| Stack | 65536 | 30 | 0.27450 | 0.25680 | 0.936 | 0.908 – 0.979 | Zig |
| Ring buffer | 65536 | 30 | 0.04180 | 0.03700 | 0.885 | 0.831 – 0.960 | Zig |
| Linear probing | 65536 | 30 | 0.41650 | 0.44110 | 1.059 | 0.982 – 1.116 | Mixed |
| Bitset | 65536 | 30 | 0.07630 | 0.06610 | 0.866 | 0.803 – 0.933 | Zig |
| Growing vector | 65536 | 30 | 0.07845 | 0.10365 | 1.321 | 1.195 – 1.443 | Blood |
| Stack | 262144 | 30 | 1.20205 | 1.12285 | 0.934 | 0.889 – 0.994 | Zig |
| Ring buffer | 262144 | 30 | 0.22170 | 0.18350 | 0.828 | 0.776 – 0.918 | Zig |
| Linear probing | 262144 | 30 | 2.51310 | 2.61185 | 1.039 | 1.009 – 1.090 | Mixed |
| Bitset | 262144 | 30 | 0.35770 | 0.32090 | 0.897 | 0.858 – 0.933 | Zig |
| Growing vector | 262144 | 30 | 0.71110 | 0.71040 | 0.999 | 0.845 – 1.115 | Mixed |

## File I/O

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Cached read | 256 KiB / 1 KiB chunks | 30 | 0.08790 | 0.08765 | 0.997 | 0.940 – 1.048 | Mixed |
| Buffered write | 256 KiB / 1 KiB chunks | 30 | 0.16555 | 0.16660 | 1.006 | 0.964 – 1.076 | Mixed |
| Cached read | 256 KiB / 16 KiB chunks | 30 | 0.03365 | 0.03275 | 0.973 | 0.851 – 1.152 | Mixed |
| Buffered write | 256 KiB / 16 KiB chunks | 30 | 0.06905 | 0.06725 | 0.974 | 0.919 – 1.120 | Mixed |
| Cached read | 256 KiB / 64 KiB chunks | 30 | 0.02770 | 0.03030 | 1.094 | 0.873 – 1.265 | Mixed |
| Buffered write | 256 KiB / 64 KiB chunks | 30 | 0.07045 | 0.06825 | 0.969 | 0.859 – 1.074 | Mixed |
| Cached read | 4096 KiB / 1 KiB chunks | 30 | 1.79790 | 1.80395 | 1.003 | 0.956 – 1.049 | Mixed |
| Buffered write | 4096 KiB / 1 KiB chunks | 30 | 2.86335 | 2.87465 | 1.004 | 0.972 – 1.034 | Mixed |
| Cached read | 4096 KiB / 16 KiB chunks | 30 | 0.71670 | 0.73545 | 1.026 | 0.982 – 1.089 | Mixed |
| Buffered write | 4096 KiB / 16 KiB chunks | 30 | 1.24750 | 1.26515 | 1.014 | 0.996 – 1.063 | Mixed |
| Cached read | 4096 KiB / 64 KiB chunks | 30 | 0.60905 | 0.62895 | 1.033 | 0.994 – 1.069 | Mixed |
| Buffered write | 4096 KiB / 64 KiB chunks | 30 | 1.20270 | 1.18335 | 0.984 | 0.935 – 1.021 | Mixed |

## Math

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Euclidean GCD | 8192 | 30 | 1.27265 | 1.28660 | 1.011 | 0.968 – 1.036 | Mixed |
| Euclidean GCD | 65536 | 30 | 9.85650 | 9.77300 | 0.992 | 0.963 – 1.023 | Mixed |
| Euclidean GCD | 262144 | 30 | 38.44635 | 38.08955 | 0.991 | 0.967 – 1.009 | Mixed |
| Dot product | 16384 | 30 | 0.01895 | 0.01870 | 0.987 | 0.948 – 1.022 | Mixed |
| Cubic polynomial | 16384 | 30 | 0.00700 | 0.01085 | 1.550 | 1.405 – 1.623 | Blood |
| 3-point stencil | 16384 | 30 | 0.00680 | 0.01005 | 1.478 | 1.395 – 1.644 | Blood |
| Dot product | 131072 | 30 | 0.19080 | 0.18365 | 0.963 | 0.901 – 1.065 | Mixed |
| Cubic polynomial | 131072 | 30 | 0.11860 | 0.14855 | 1.253 | 1.170 – 1.378 | Blood |
| 3-point stencil | 131072 | 30 | 0.10815 | 0.16235 | 1.501 | 1.327 – 1.648 | Blood |
| Dot product | 1048576 | 30 | 1.56680 | 1.51235 | 0.965 | 0.943 – 0.979 | Mixed |
| Cubic polynomial | 1048576 | 30 | 1.83450 | 1.79350 | 0.978 | 0.933 – 1.250 | Mixed |
| 3-point stencil | 1048576 | 30 | 1.05170 | 1.27195 | 1.209 | 1.113 – 1.247 | Blood |

## Matrix

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| IJK | 64 | 30 | 0.27480 | 0.16585 | 0.604 | 0.580 – 0.679 | Zig |
| IKJ | 64 | 30 | 0.09305 | 0.11790 | 1.267 | 1.214 – 1.362 | Blood |
| Tile32 | 64 | 30 | 0.17160 | 0.13620 | 0.794 | 0.767 – 0.804 | Zig |
| IJK | 128 | 30 | 2.57895 | 1.93050 | 0.749 | 0.722 – 0.780 | Zig |
| IKJ | 128 | 30 | 0.49720 | 0.93250 | 1.876 | 1.800 – 1.931 | Blood |
| Tile32 | 128 | 30 | 1.21955 | 0.96850 | 0.794 | 0.767 – 0.819 | Zig |
| IJK | 192 | 30 | 8.10285 | 6.87595 | 0.849 | 0.825 – 0.874 | Zig |
| IKJ | 192 | 30 | 1.56305 | 3.20710 | 2.052 | 1.964 – 2.153 | Blood |
| Tile32 | 192 | 30 | 4.58650 | 3.73320 | 0.814 | 0.776 – 0.860 | Zig |

## Memory

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Sequential sum | 16 KiB | 30 | 0.29025 | 1.24275 | 4.282 | 4.182 – 4.419 | Blood |
| Dependent loads | 16 KiB | 30 | 0.43250 | 0.43105 | 0.997 | 0.958 – 1.024 | Mixed |
| Sequential sum | 128 KiB | 30 | 0.34465 | 1.26390 | 3.667 | 3.537 – 3.734 | Blood |
| Dependent loads | 128 KiB | 30 | 1.00065 | 0.93570 | 0.935 | 0.905 – 0.973 | Zig |
| Sequential sum | 512 KiB | 30 | 0.59650 | 1.35210 | 2.267 | 2.195 – 2.379 | Blood |
| Dependent loads | 512 KiB | 30 | 2.54560 | 2.48740 | 0.977 | 0.928 – 1.033 | Mixed |
| Sequential sum | 2048 KiB | 30 | 0.63490 | 1.38780 | 2.186 | 2.009 – 2.339 | Blood |
| Dependent loads | 2048 KiB | 30 | 5.84400 | 5.60820 | 0.960 | 0.868 – 1.125 | Mixed |
| Sequential sum | 8192 KiB | 30 | 2.23185 | 2.78775 | 1.249 | 1.149 – 1.330 | Blood |
| Dependent loads | 8192 KiB | 30 | 9.21345 | 9.37535 | 1.018 | 0.909 – 1.114 | Mixed |
| Sequential sum | 32768 KiB | 30 | 2.63105 | 3.17845 | 1.208 | 1.167 – 1.248 | Blood |
| Dependent loads | 32768 KiB | 30 | 12.71595 | 13.20860 | 1.039 | 1.004 – 1.112 | Mixed |
| Indirect gather | 8192 | 30 | 0.01600 | 0.00540 | 0.338 | 0.329 – 0.346 | Zig |
| Indirect gather | 65536 | 30 | 0.15500 | 0.08650 | 0.558 | 0.534 – 0.597 | Zig |
| Indirect gather | 262144 | 30 | 0.76435 | 0.64440 | 0.843 | 0.772 – 0.896 | Zig |

## Networking

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| TCP loopback | 64 B × 1 | 30 | 0.08400 | 0.08670 | 1.032 | 0.938 – 1.120 | Mixed |
| TCP loopback | 64 B × 128 | 30 | 10.32605 | 10.63350 | 1.030 | 0.981 – 1.075 | Mixed |
| TCP loopback | 1024 B × 1 | 30 | 0.07810 | 0.07905 | 1.012 | 0.985 – 1.095 | Mixed |
| TCP loopback | 1024 B × 128 | 30 | 10.67175 | 10.55690 | 0.989 | 0.936 – 1.060 | Mixed |
| TCP loopback | 16384 B × 1 | 30 | 0.08660 | 0.08605 | 0.994 | 0.944 – 1.026 | Mixed |
| TCP loopback | 16384 B × 128 | 30 | 11.75640 | 11.53215 | 0.981 | 0.955 – 1.009 | Mixed |
| Unix stream | 64 B × 1 | 30 | 0.05910 | 0.05810 | 0.983 | 0.837 – 0.994 | Mixed |
| Unix stream | 64 B × 128 | 30 | 5.29195 | 5.43475 | 1.027 | 0.940 – 1.142 | Mixed |
| Unix stream | 1024 B × 1 | 30 | 0.07855 | 0.08420 | 1.072 | 0.781 – 1.230 | Mixed |
| Unix stream | 1024 B × 128 | 30 | 5.50435 | 5.53195 | 1.005 | 0.868 – 1.134 | Mixed |
| Unix stream | 16384 B × 1 | 30 | 0.08650 | 0.08690 | 1.005 | 0.909 – 1.057 | Mixed |
| Unix stream | 16384 B × 128 | 30 | 6.60900 | 6.72515 | 1.018 | 0.911 – 1.147 | Mixed |

## Optimization

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Scalar add | 16384 | 30 | 0.00680 | 0.00995 | 1.463 | 1.304 – 1.592 | Blood |
| Scalar multiply | 16384 | 30 | 0.00670 | 0.00940 | 1.403 | 1.215 – 1.612 | Blood |
| Scalar triad | 16384 | 30 | 0.00690 | 0.01040 | 1.507 | 1.337 – 1.870 | Blood |
| Scalar add | 131072 | 30 | 0.11335 | 0.13595 | 1.199 | 1.124 – 1.306 | Blood |
| Scalar multiply | 131072 | 30 | 0.10925 | 0.13325 | 1.220 | 1.151 – 1.303 | Blood |
| Scalar triad | 131072 | 30 | 0.12100 | 0.15135 | 1.251 | 1.192 – 1.366 | Blood |
| Scalar add | 1048576 | 30 | 1.29810 | 1.57145 | 1.211 | 1.166 – 1.304 | Blood |
| Scalar multiply | 1048576 | 30 | 1.34125 | 1.47475 | 1.100 | 1.081 – 1.128 | Blood |
| Scalar triad | 1048576 | 30 | 1.36200 | 1.51375 | 1.111 | 1.053 – 1.156 | Blood |

## SIMD

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Vector add | 16384 | 30 | 0.00960 | 0.00660 | 0.688 | 0.680 – 0.707 | Zig |
| Vector multiply | 16384 | 30 | 0.01540 | 0.01175 | 0.763 | 0.695 – 0.925 | Zig |
| Vector triad | 16384 | 30 | 0.01015 | 0.00660 | 0.650 | 0.582 – 0.670 | Zig |
| Vector add | 131072 | 30 | 0.14425 | 0.11645 | 0.807 | 0.755 – 0.888 | Zig |
| Vector multiply | 131072 | 30 | 0.13520 | 0.11960 | 0.885 | 0.789 – 0.927 | Zig |
| Vector triad | 131072 | 30 | 0.16885 | 0.15080 | 0.893 | 0.756 – 1.003 | Mixed |
| Vector add | 1048576 | 30 | 1.49700 | 1.32325 | 0.884 | 0.845 – 0.920 | Zig |
| Vector multiply | 1048576 | 30 | 1.46875 | 1.34755 | 0.917 | 0.900 – 0.962 | Zig |
| Vector triad | 1048576 | 30 | 1.49270 | 1.34995 | 0.904 | 0.854 – 0.945 | Zig |

## Scalability

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Fixed work | 1 workers | 30 | 4.52480 | 4.42565 | 0.978 | 0.954 – 1.006 | Mixed |
| Fixed work | 2 workers | 30 | 2.24110 | 2.29830 | 1.026 | 1.000 – 1.058 | Mixed |
| Fixed work | 4 workers | 30 | 1.29560 | 1.29650 | 1.001 | 0.977 – 1.028 | Mixed |
| Fixed work | 8 workers | 30 | 0.79990 | 0.79240 | 0.991 | 0.952 – 1.027 | Mixed |

## Startup

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Launch to exit | tiny CLI | 30 | 0.60251 | 0.65161 | 1.081 | 1.003 – 1.148 | Mixed |

## Stress

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Long ALU chain | 100000000 | 30 | 182.10635 | 180.83435 | 0.993 | 0.987 – 1.003 | Mixed |
| Long ALU chain | 1000000000 | 30 | 1830.40785 | 1828.91700 | 0.999 | 0.996 – 1.009 | Mixed |
| Large image threshold | 64 MiB | 30 | 8.01015 | 23.99485 | 2.996 | 2.883 – 3.153 | Blood |

## Strings

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| ASCII uppercase | 32768 B | 30 | 0.00200 | 0.01680 | 8.400 | 7.952 – 9.333 | Blood |
| Word boundaries | 32768 B | 30 | 0.00740 | 0.01595 | 2.155 | 2.127 – 2.183 | Blood |
| Find get | 32768 B | 30 | 0.02000 | 0.00980 | 0.490 | 0.475 – 0.512 | Zig |
| UTF-8 codepoints | 33792 B | 30 | 0.00420 | 0.01180 | 2.810 | 2.786 – 2.810 | Blood |
| ASCII uppercase | 262144 B | 30 | 0.01295 | 0.13540 | 10.456 | 6.703 – 11.321 | Blood |
| Word boundaries | 262144 B | 30 | 0.06240 | 0.13610 | 2.181 | 2.129 – 2.246 | Blood |
| Find get | 262144 B | 30 | 0.15595 | 0.07420 | 0.476 | 0.475 – 0.498 | Zig |
| UTF-8 codepoints | 270336 B | 30 | 0.03345 | 0.09685 | 2.895 | 2.672 – 3.034 | Blood |
| ASCII uppercase | 1048576 B | 30 | 0.07990 | 0.53900 | 6.746 | 6.364 – 7.430 | Blood |
| Word boundaries | 1048576 B | 30 | 0.24170 | 0.56185 | 2.325 | 2.212 – 2.460 | Blood |
| Find get | 1048576 B | 30 | 0.62430 | 0.30890 | 0.495 | 0.475 – 0.518 | Zig |
| UTF-8 codepoints | 1081344 B | 30 | 0.15210 | 0.44155 | 2.903 | 2.762 – 3.051 | Blood |
