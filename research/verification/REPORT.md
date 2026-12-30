# Blood vs Zig on Linux

Intel(R) Core(TM) i5-10210U CPU @ 1.60GHz · Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.43 · 2026-12-30 UTC

blood 0.0.26 (#9278c48e, store vintage #33f2e756) · Zig 0.17.1 · 185 matched cases · 11,042 observations including binary sizes.

[Interactive dashboard](report.html) · [Raw data](raw.csv) · [Summary](summary.csv) · [JSON](report.json) · [Method](../README.md)

![Relative throughput with 95% intervals](categories.svg)

## Category results

Ratios above 1 favor Blood. The last three columns count individual case leads. Mixed includes small or uncertain differences.

| Category | Cases | Ratio | 95% interval | Category lead | Blood | Zig | Mixed |
|---|---:|---:|---:|---|---:|---:|---:|
| Algorithms | 24 | 0.974 | 0.961 – 0.987 | Mixed | 4 | 4 | 16 |
| Applications | 15 | 1.468 | 1.451 – 1.484 | Blood | 6 | 6 | 3 |
| Async | 8 | 1.009 | 0.993 – 1.025 | Mixed | 0 | 0 | 8 |
| Binary size | 1 | 0.047 | N/A | Zig | 0 | 1 | 0 |
| Build | 2 | 0.207 | 0.204 – 0.209 | Zig | 0 | 2 | 0 |
| CPU | 18 | 1.035 | 1.015 – 1.049 | Mixed | 3 | 0 | 15 |
| Concurrency | 4 | 0.995 | 0.977 – 1.013 | Mixed | 0 | 0 | 4 |
| Containers | 15 | 0.992 | 0.979 – 1.008 | Mixed | 3 | 8 | 4 |
| File I/O | 12 | 0.999 | 0.980 – 1.023 | Mixed | 0 | 0 | 12 |
| Math | 12 | 1.181 | 1.162 – 1.193 | Blood | 6 | 1 | 5 |
| Matrix | 9 | 1.009 | 0.996 – 1.025 | Mixed | 3 | 6 | 0 |
| Memory | 15 | 1.056 | 1.042 – 1.072 | Blood | 6 | 4 | 5 |
| Networking | 12 | 0.981 | 0.964 – 1.023 | Mixed | 0 | 0 | 12 |
| Optimization | 9 | 1.240 | 1.212 – 1.275 | Blood | 7 | 0 | 2 |
| SIMD | 9 | 0.816 | 0.798 – 0.837 | Zig | 0 | 8 | 1 |
| Scalability | 4 | 0.990 | 0.973 – 1.010 | Mixed | 0 | 0 | 4 |
| Startup | 1 | 1.124 | 1.049 – 1.186 | Blood | 1 | 0 | 0 |
| Stress | 3 | 1.715 | 1.692 – 1.758 | Blood | 1 | 0 | 2 |
| Strings | 12 | 2.284 | 2.229 – 2.310 | Blood | 9 | 3 | 0 |

## Findings and recommendations

**Long runs**  The billion-update chain took 1.83 and 1.84 s for Blood and Zig. The loop depends on its preceding result. Try independent chains when the application permits it.

**Data locality**  At 32 MiB, dependent reads took 131.33 and 137.43 ns per load for Blood and Zig. Compare that with 1.43 and 1.43 ns at 16 KiB. Group related records and batch independent lookups.

**Loop order**  At 192 × 192, switching from IJK to IKJ changed throughput by 5.71× for Blood and 2.35× for Zig. Start with contiguous row traversal and tune tile size separately.

**Compiler optimization**  For 16,384 FP64 elements, explicit four-wide triad throughput divided by scalar-source throughput was 0.65× in Blood and 1.49× in Zig. Check generated instructions before replacing compiler-vectorizable loops.

**Container growth**  The 262,144-item vector requested 4.00 and 8.84 MiB through intercepted allocation calls in Blood and Zig. Reserve capacity before appending known volumes. Requested bytes accumulate across reallocations.

**Scaling**  Eight workers versus one delivered 5.67× and 5.76× throughput for Blood and Zig. Check larger task sizes before choosing a thread count.

**Build workflow**  For the tiny CLI, warm rebuilds took 190.73 and 111.10 ms in Blood and Zig. New project builds took 1,525.25 and 111.92 ms. Reuse caches and measure real project builds before extrapolating.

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
| Histogram | 8192 | 30 | 0.00620 | 0.00595 | 0.960 | 0.903 – 1.025 | Mixed |
| Prefix scan | 8192 | 30 | 0.00575 | 0.00410 | 0.713 | 0.640 – 0.825 | Zig |
| Binary search | 8192 | 30 | 0.62535 | 0.63305 | 1.012 | 0.935 – 1.061 | Mixed |
| Counting sort | 8192 | 30 | 0.00885 | 0.00735 | 0.831 | 0.706 – 0.876 | Zig |
| Heapsort random | 8192 | 30 | 0.50650 | 0.52240 | 1.031 | 0.942 – 1.062 | Mixed |
| Heapsort ascending | 8192 | 30 | 0.33655 | 0.34220 | 1.017 | 0.983 – 1.045 | Mixed |
| Heapsort duplicates | 8192 | 30 | 0.41995 | 0.44635 | 1.063 | 1.019 – 1.099 | Blood |
| Histogram | 65536 | 30 | 0.03800 | 0.03300 | 0.868 | 0.823 – 1.077 | Mixed |
| Prefix scan | 65536 | 30 | 0.04720 | 0.03675 | 0.779 | 0.736 – 0.834 | Zig |
| Binary search | 65536 | 30 | 8.30965 | 7.93745 | 0.955 | 0.936 – 0.978 | Mixed |
| Counting sort | 65536 | 30 | 0.07035 | 0.06910 | 0.982 | 0.883 – 1.151 | Mixed |
| Heapsort random | 65536 | 30 | 5.70135 | 6.01085 | 1.054 | 1.030 – 1.088 | Blood |
| Heapsort ascending | 65536 | 30 | 3.04305 | 3.11170 | 1.023 | 0.966 – 1.085 | Mixed |
| Heapsort duplicates | 65536 | 30 | 3.81915 | 3.95190 | 1.035 | 0.978 – 1.062 | Mixed |
| Histogram | 262144 | 30 | 0.23470 | 0.22895 | 0.976 | 0.918 – 1.022 | Mixed |
| Prefix scan | 262144 | 30 | 0.24860 | 0.22540 | 0.907 | 0.866 – 0.961 | Zig |
| Binary search | 262144 | 30 | 43.82330 | 43.27895 | 0.988 | 0.972 – 1.009 | Mixed |
| Counting sort | 262144 | 30 | 0.37315 | 0.36830 | 0.987 | 0.916 – 1.042 | Mixed |
| Heapsort random | 262144 | 30 | 27.88895 | 28.28380 | 1.014 | 0.999 – 1.062 | Mixed |
| Heapsort ascending | 262144 | 30 | 13.54820 | 13.59020 | 1.003 | 0.973 – 1.043 | Mixed |
| Heapsort duplicates | 262144 | 30 | 15.19670 | 15.27620 | 1.005 | 0.978 – 1.047 | Mixed |
| Prime sieve | 100000 | 30 | 0.10570 | 0.11975 | 1.133 | 1.102 – 1.177 | Blood |
| Prime sieve | 500000 | 30 | 0.80940 | 0.88680 | 1.096 | 1.070 – 1.137 | Blood |
| Prime sieve | 2000000 | 30 | 3.72045 | 4.01040 | 1.078 | 1.030 – 1.151 | Mixed |

## Applications

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| CSV numeric sum | 32768 B | 30 | 0.02210 | 0.01950 | 0.882 | 0.878 – 0.899 | Zig |
| Log 5xx count | 32756 B | 30 | 0.00880 | 0.01760 | 2.000 | 1.939 – 2.088 | Blood |
| Run-length encoding | 32544 B | 30 | 0.02600 | 0.02560 | 0.985 | 0.977 – 0.988 | Mixed |
| Image threshold | 32768 B | 30 | 0.00160 | 0.00920 | 5.750 | 5.750 – 5.812 | Blood |
| JSON minify | 38432 B | 30 | 0.05960 | 0.03980 | 0.668 | 0.664 – 0.670 | Zig |
| CSV numeric sum | 262144 B | 30 | 0.17195 | 0.14655 | 0.852 | 0.798 – 0.902 | Zig |
| Log 5xx count | 262124 B | 30 | 0.06550 | 0.13800 | 2.107 | 2.101 – 2.110 | Blood |
| Run-length encoding | 262080 B | 30 | 0.21070 | 0.21565 | 1.023 | 0.980 – 1.055 | Mixed |
| Image threshold | 262144 B | 30 | 0.01035 | 0.07360 | 7.111 | 6.761 – 7.695 | Blood |
| JSON minify | 307503 B | 30 | 0.48940 | 0.34110 | 0.697 | 0.658 – 0.724 | Zig |
| CSV numeric sum | 1048576 B | 30 | 0.70410 | 0.62285 | 0.885 | 0.860 – 0.909 | Zig |
| Log 5xx count | 1048572 B | 30 | 0.28645 | 0.61555 | 2.149 | 2.028 – 2.246 | Blood |
| Run-length encoding | 1048320 B | 30 | 0.88500 | 0.87075 | 0.984 | 0.935 – 1.004 | Mixed |
| Image threshold | 1048576 B | 30 | 0.09290 | 0.38315 | 4.124 | 3.701 – 4.423 | Blood |
| JSON minify | 1230006 B | 30 | 2.40125 | 1.62890 | 0.678 | 0.658 – 0.693 | Zig |

## Async

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Nonblocking datagrams | 1 lanes / 256 packets | 30 | 0.28035 | 0.27850 | 0.993 | 0.961 – 1.005 | Mixed |
| Nonblocking datagrams | 1 lanes / 2048 packets | 30 | 2.33025 | 2.31390 | 0.993 | 0.960 – 1.021 | Mixed |
| Nonblocking datagrams | 4 lanes / 256 packets | 30 | 0.27070 | 0.28130 | 1.039 | 0.944 – 1.076 | Mixed |
| Nonblocking datagrams | 4 lanes / 2048 packets | 30 | 2.14390 | 2.23850 | 1.044 | 1.020 – 1.091 | Mixed |
| Nonblocking datagrams | 16 lanes / 256 packets | 30 | 0.28645 | 0.29610 | 1.034 | 0.998 – 1.088 | Mixed |
| Nonblocking datagrams | 16 lanes / 2048 packets | 30 | 2.33395 | 2.29960 | 0.985 | 0.956 – 1.065 | Mixed |
| Nonblocking datagrams | 32 lanes / 256 packets | 30 | 0.29830 | 0.29405 | 0.986 | 0.961 – 1.047 | Mixed |
| Nonblocking datagrams | 32 lanes / 2048 packets | 30 | 2.38660 | 2.37740 | 0.996 | 0.973 – 1.043 | Mixed |

## Binary size

| Workload | Input | Pairs | Blood bytes | Zig bytes | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Stripped ELF | tiny CLI | 1 | 112976 | 5344 | 0.047 | N/A | Zig |

## Build

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| New project | tiny CLI | 30 | 1525.24865 | 111.91970 | 0.073 | 0.072 – 0.074 | Zig |
| Warm rebuild | tiny CLI | 30 | 190.72514 | 111.09789 | 0.583 | 0.571 – 0.589 | Zig |

## CPU

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| ALU chain | 100000 | 30 | 0.25180 | 0.25140 | 0.998 | 0.958 – 1.079 | Mixed |
| Four lanes | 100000 | 30 | 0.24530 | 0.31300 | 1.276 | 1.225 – 1.295 | Blood |
| Integer division | 100000 | 30 | 1.03075 | 1.04730 | 1.016 | 0.979 – 1.054 | Mixed |
| FP64 chain | 100000 | 30 | 0.22285 | 0.21725 | 0.975 | 0.931 – 1.021 | Mixed |
| ALU chain | 500000 | 30 | 0.89510 | 0.87265 | 0.975 | 0.943 – 1.037 | Mixed |
| Four lanes | 500000 | 30 | 1.22625 | 1.51505 | 1.236 | 1.200 – 1.319 | Blood |
| Integer division | 500000 | 30 | 5.17395 | 5.11820 | 0.989 | 0.966 – 1.009 | Mixed |
| FP64 chain | 500000 | 30 | 1.01410 | 1.02660 | 1.012 | 0.972 – 1.040 | Mixed |
| ALU chain | 2000000 | 30 | 3.81110 | 3.82895 | 1.005 | 0.958 – 1.044 | Mixed |
| Four lanes | 2000000 | 30 | 4.81080 | 6.21955 | 1.293 | 1.235 – 1.315 | Blood |
| Integer division | 2000000 | 30 | 21.04385 | 20.87875 | 0.992 | 0.970 – 1.011 | Mixed |
| FP64 chain | 2000000 | 30 | 4.50785 | 4.38580 | 0.973 | 0.941 – 1.009 | Mixed |
| Conditional 1.56% | 65536 | 30 | 0.04485 | 0.04395 | 0.980 | 0.774 – 1.034 | Mixed |
| Conditional 50% | 65536 | 30 | 0.04070 | 0.04010 | 0.985 | 0.916 – 1.052 | Mixed |
| Conditional ~100% | 65536 | 30 | 0.04035 | 0.04130 | 1.024 | 0.945 – 1.136 | Mixed |
| Conditional 1.56% | 524288 | 30 | 0.49550 | 0.50205 | 1.013 | 0.979 – 1.039 | Mixed |
| Conditional 50% | 524288 | 30 | 0.48950 | 0.50990 | 1.042 | 0.999 – 1.112 | Mixed |
| Conditional ~100% | 524288 | 30 | 0.51315 | 0.51690 | 1.007 | 0.966 – 1.066 | Mixed |

## Concurrency

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Fixed work per thread | 1 workers | 30 | 0.80500 | 0.78960 | 0.981 | 0.943 – 1.023 | Mixed |
| Fixed work per thread | 2 workers | 30 | 0.83025 | 0.82605 | 0.995 | 0.947 – 1.030 | Mixed |
| Fixed work per thread | 4 workers | 30 | 0.94700 | 0.93900 | 0.992 | 0.972 – 1.038 | Mixed |
| Fixed work per thread | 8 workers | 30 | 1.02395 | 1.03900 | 1.015 | 0.961 – 1.034 | Mixed |

## Containers

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Stack | 8192 | 30 | 0.03170 | 0.02830 | 0.893 | 0.876 – 0.924 | Zig |
| Ring buffer | 8192 | 30 | 0.00540 | 0.00440 | 0.815 | 0.782 – 0.886 | Zig |
| Linear probing | 8192 | 30 | 0.03790 | 0.03840 | 1.013 | 0.986 – 1.080 | Mixed |
| Bitset | 8192 | 30 | 0.00745 | 0.00660 | 0.886 | 0.842 – 0.898 | Zig |
| Growing vector | 8192 | 30 | 0.00670 | 0.00990 | 1.478 | 1.449 – 1.485 | Blood |
| Stack | 65536 | 30 | 0.27985 | 0.25925 | 0.926 | 0.881 – 0.981 | Zig |
| Ring buffer | 65536 | 30 | 0.03630 | 0.03010 | 0.829 | 0.807 – 0.862 | Zig |
| Linear probing | 65536 | 30 | 0.40380 | 0.41975 | 1.039 | 0.965 – 1.067 | Mixed |
| Bitset | 65536 | 30 | 0.06295 | 0.05515 | 0.876 | 0.802 – 0.984 | Zig |
| Growing vector | 65536 | 30 | 0.07290 | 0.10175 | 1.396 | 1.299 – 1.496 | Blood |
| Stack | 262144 | 30 | 1.15085 | 1.08415 | 0.942 | 0.891 – 1.011 | Mixed |
| Ring buffer | 262144 | 30 | 0.20795 | 0.17915 | 0.862 | 0.819 – 0.942 | Zig |
| Linear probing | 262144 | 30 | 2.45740 | 2.52860 | 1.029 | 0.972 – 1.072 | Mixed |
| Bitset | 262144 | 30 | 0.36815 | 0.33920 | 0.921 | 0.880 – 0.963 | Zig |
| Growing vector | 262144 | 30 | 0.45450 | 0.55710 | 1.226 | 1.157 – 1.281 | Blood |

## File I/O

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Cached read | 256 KiB / 1 KiB chunks | 30 | 0.07365 | 0.07470 | 1.014 | 0.956 – 1.051 | Mixed |
| Buffered write | 256 KiB / 1 KiB chunks | 30 | 0.13550 | 0.13215 | 0.975 | 0.908 – 1.040 | Mixed |
| Cached read | 256 KiB / 16 KiB chunks | 30 | 0.01835 | 0.01795 | 0.978 | 0.895 – 1.079 | Mixed |
| Buffered write | 256 KiB / 16 KiB chunks | 30 | 0.04895 | 0.04970 | 1.015 | 0.947 – 1.101 | Mixed |
| Cached read | 256 KiB / 64 KiB chunks | 30 | 0.01605 | 0.01790 | 1.115 | 0.983 – 1.269 | Mixed |
| Buffered write | 256 KiB / 64 KiB chunks | 30 | 0.04450 | 0.04390 | 0.987 | 0.863 – 1.154 | Mixed |
| Cached read | 4096 KiB / 1 KiB chunks | 30 | 1.69275 | 1.66500 | 0.984 | 0.941 – 1.027 | Mixed |
| Buffered write | 4096 KiB / 1 KiB chunks | 30 | 2.81575 | 2.81455 | 1.000 | 0.976 – 1.023 | Mixed |
| Cached read | 4096 KiB / 16 KiB chunks | 30 | 0.68175 | 0.70940 | 1.041 | 0.987 – 1.063 | Mixed |
| Buffered write | 4096 KiB / 16 KiB chunks | 30 | 1.29730 | 1.35130 | 1.042 | 1.008 – 1.071 | Mixed |
| Cached read | 4096 KiB / 64 KiB chunks | 30 | 0.75380 | 0.68955 | 0.915 | 0.824 – 1.018 | Mixed |
| Buffered write | 4096 KiB / 64 KiB chunks | 30 | 1.25190 | 1.17940 | 0.942 | 0.890 – 0.994 | Mixed |

## Math

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Euclidean GCD | 8192 | 30 | 1.13980 | 1.19675 | 1.050 | 1.022 – 1.082 | Mixed |
| Euclidean GCD | 65536 | 30 | 9.63745 | 9.78455 | 1.015 | 0.993 – 1.043 | Mixed |
| Euclidean GCD | 262144 | 30 | 38.49975 | 38.18535 | 0.992 | 0.969 – 1.003 | Mixed |
| Dot product | 16384 | 30 | 0.02000 | 0.02030 | 1.015 | 0.976 – 1.040 | Mixed |
| Cubic polynomial | 16384 | 30 | 0.00775 | 0.01240 | 1.600 | 1.485 – 1.685 | Blood |
| 3-point stencil | 16384 | 30 | 0.00570 | 0.01050 | 1.842 | 1.780 – 1.877 | Blood |
| Dot product | 131072 | 30 | 0.19380 | 0.19085 | 0.985 | 0.942 – 1.023 | Mixed |
| Cubic polynomial | 131072 | 30 | 0.11435 | 0.14215 | 1.243 | 1.104 – 1.365 | Blood |
| 3-point stencil | 131072 | 30 | 0.08185 | 0.10720 | 1.310 | 1.225 – 1.426 | Blood |
| Dot product | 1048576 | 30 | 1.60925 | 1.52665 | 0.949 | 0.925 – 0.967 | Zig |
| Cubic polynomial | 1048576 | 30 | 1.30615 | 1.62975 | 1.248 | 1.202 – 1.267 | Blood |
| 3-point stencil | 1048576 | 30 | 1.04530 | 1.27705 | 1.222 | 1.197 – 1.246 | Blood |

## Matrix

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| IJK | 64 | 30 | 0.32315 | 0.19865 | 0.615 | 0.608 – 0.635 | Zig |
| IKJ | 64 | 30 | 0.10385 | 0.12760 | 1.229 | 1.186 – 1.270 | Blood |
| Tile32 | 64 | 30 | 0.17055 | 0.13530 | 0.793 | 0.775 – 0.818 | Zig |
| IJK | 128 | 30 | 2.24065 | 1.94015 | 0.866 | 0.813 – 0.891 | Zig |
| IKJ | 128 | 30 | 0.51700 | 0.89245 | 1.726 | 1.606 – 1.804 | Blood |
| Tile32 | 128 | 30 | 1.18035 | 0.96350 | 0.816 | 0.785 – 0.869 | Zig |
| IJK | 192 | 30 | 8.31270 | 7.35345 | 0.885 | 0.861 – 0.902 | Zig |
| IKJ | 192 | 30 | 1.45650 | 3.12975 | 2.149 | 2.067 – 2.352 | Blood |
| Tile32 | 192 | 30 | 4.09695 | 3.20530 | 0.782 | 0.757 – 0.814 | Zig |

## Memory

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Sequential sum | 16 KiB | 30 | 0.28050 | 1.20180 | 4.284 | 4.143 – 4.454 | Blood |
| Dependent loads | 16 KiB | 30 | 0.42915 | 0.43040 | 1.003 | 0.960 – 1.028 | Mixed |
| Sequential sum | 128 KiB | 30 | 0.34300 | 1.26890 | 3.699 | 3.544 – 3.811 | Blood |
| Dependent loads | 128 KiB | 30 | 1.09985 | 1.00690 | 0.915 | 0.895 – 0.937 | Zig |
| Sequential sum | 512 KiB | 30 | 0.57660 | 1.38345 | 2.399 | 2.315 – 2.450 | Blood |
| Dependent loads | 512 KiB | 30 | 2.75755 | 2.78990 | 1.012 | 0.961 – 1.044 | Mixed |
| Sequential sum | 2048 KiB | 30 | 0.74220 | 1.54865 | 2.087 | 1.977 – 2.222 | Blood |
| Dependent loads | 2048 KiB | 30 | 6.36290 | 6.22785 | 0.979 | 0.874 – 1.108 | Mixed |
| Sequential sum | 8192 KiB | 30 | 2.55325 | 3.43790 | 1.346 | 1.174 – 1.436 | Blood |
| Dependent loads | 8192 KiB | 30 | 9.26155 | 9.85810 | 1.064 | 0.959 – 1.146 | Mixed |
| Sequential sum | 32768 KiB | 30 | 2.82025 | 3.10940 | 1.103 | 1.061 – 1.167 | Blood |
| Dependent loads | 32768 KiB | 30 | 13.13325 | 13.74355 | 1.046 | 1.027 – 1.073 | Mixed |
| Indirect gather | 8192 | 30 | 0.01500 | 0.00490 | 0.327 | 0.327 – 0.329 | Zig |
| Indirect gather | 65536 | 30 | 0.14970 | 0.08470 | 0.566 | 0.539 – 0.595 | Zig |
| Indirect gather | 262144 | 30 | 0.79690 | 0.64620 | 0.811 | 0.788 – 0.870 | Zig |

## Networking

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| TCP loopback | 64 B × 1 | 30 | 0.07760 | 0.07435 | 0.958 | 0.843 – 1.021 | Mixed |
| TCP loopback | 64 B × 128 | 30 | 10.19850 | 9.62530 | 0.944 | 0.900 – 1.024 | Mixed |
| TCP loopback | 1024 B × 1 | 30 | 0.07965 | 0.07870 | 0.988 | 0.958 – 1.037 | Mixed |
| TCP loopback | 1024 B × 128 | 30 | 9.97560 | 10.20615 | 1.023 | 0.981 – 1.052 | Mixed |
| TCP loopback | 16384 B × 1 | 30 | 0.08565 | 0.08550 | 0.998 | 0.961 – 1.064 | Mixed |
| TCP loopback | 16384 B × 128 | 30 | 11.19190 | 11.50050 | 1.028 | 0.966 – 1.056 | Mixed |
| Unix stream | 64 B × 1 | 30 | 0.05935 | 0.05870 | 0.989 | 0.980 – 1.003 | Mixed |
| Unix stream | 64 B × 128 | 30 | 5.67620 | 5.20615 | 0.917 | 0.812 – 1.040 | Mixed |
| Unix stream | 1024 B × 1 | 30 | 0.06045 | 0.06150 | 1.017 | 0.992 – 1.337 | Mixed |
| Unix stream | 1024 B × 128 | 30 | 5.61805 | 5.29220 | 0.942 | 0.889 – 1.089 | Mixed |
| Unix stream | 16384 B × 1 | 30 | 0.06415 | 0.06495 | 1.012 | 0.947 – 1.334 | Mixed |
| Unix stream | 16384 B × 128 | 30 | 6.61280 | 6.38645 | 0.966 | 0.887 – 1.129 | Mixed |

## Optimization

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Scalar add | 16384 | 30 | 0.00680 | 0.00920 | 1.353 | 1.319 – 1.445 | Blood |
| Scalar multiply | 16384 | 30 | 0.00665 | 0.00930 | 1.398 | 1.257 – 1.526 | Blood |
| Scalar triad | 16384 | 30 | 0.00695 | 0.00995 | 1.432 | 1.253 – 1.707 | Blood |
| Scalar add | 131072 | 30 | 0.11610 | 0.14005 | 1.206 | 1.146 – 1.310 | Blood |
| Scalar multiply | 131072 | 30 | 0.10645 | 0.13025 | 1.224 | 1.167 – 1.316 | Blood |
| Scalar triad | 131072 | 30 | 0.10690 | 0.12625 | 1.181 | 1.124 – 1.309 | Blood |
| Scalar add | 1048576 | 30 | 1.30775 | 1.51180 | 1.156 | 1.047 – 1.211 | Mixed |
| Scalar multiply | 1048576 | 30 | 1.31705 | 1.47965 | 1.123 | 1.107 – 1.153 | Blood |
| Scalar triad | 1048576 | 30 | 1.31780 | 1.49000 | 1.131 | 1.046 – 1.151 | Mixed |

## SIMD

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Vector add | 16384 | 30 | 0.00935 | 0.00630 | 0.674 | 0.636 – 0.729 | Zig |
| Vector multiply | 16384 | 30 | 0.00930 | 0.00675 | 0.726 | 0.694 – 0.844 | Zig |
| Vector triad | 16384 | 30 | 0.01070 | 0.00670 | 0.626 | 0.575 – 0.667 | Zig |
| Vector add | 131072 | 30 | 0.12825 | 0.11270 | 0.879 | 0.780 – 0.957 | Zig |
| Vector multiply | 131072 | 30 | 0.12550 | 0.12115 | 0.965 | 0.891 – 1.044 | Mixed |
| Vector triad | 131072 | 30 | 0.14135 | 0.11825 | 0.837 | 0.762 – 0.880 | Zig |
| Vector add | 1048576 | 30 | 1.43690 | 1.30190 | 0.906 | 0.877 – 0.925 | Zig |
| Vector multiply | 1048576 | 30 | 1.46705 | 1.33020 | 0.907 | 0.895 – 0.935 | Zig |
| Vector triad | 1048576 | 30 | 1.47895 | 1.33575 | 0.903 | 0.851 – 0.921 | Zig |

## Scalability

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Fixed work | 1 workers | 30 | 4.43620 | 4.43745 | 1.000 | 0.982 – 1.031 | Mixed |
| Fixed work | 2 workers | 30 | 2.29870 | 2.24560 | 0.977 | 0.959 – 1.018 | Mixed |
| Fixed work | 4 workers | 30 | 1.25980 | 1.25760 | 0.998 | 0.975 – 1.024 | Mixed |
| Fixed work | 8 workers | 30 | 0.78190 | 0.77020 | 0.985 | 0.928 – 1.037 | Mixed |

## Startup

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Launch to exit | tiny CLI | 30 | 0.54736 | 0.61496 | 1.124 | 1.049 – 1.186 | Blood |

## Stress

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| Long ALU chain | 100000000 | 30 | 181.20920 | 182.17400 | 1.005 | 0.997 – 1.011 | Mixed |
| Long ALU chain | 1000000000 | 30 | 1831.14135 | 1836.73825 | 1.003 | 0.998 – 1.010 | Mixed |
| Large image threshold | 64 MiB | 30 | 7.93560 | 23.24475 | 2.929 | 2.853 – 3.075 | Blood |

## Strings

| Workload | Input | Pairs | Blood ms | Zig ms | Z/B | 95% interval | Lead |
|---|---|---:|---:|---:|---:|---:|---|
| ASCII uppercase | 32768 B | 30 | 0.00230 | 0.01930 | 8.391 | 8.000 – 8.478 | Blood |
| Word boundaries | 32768 B | 30 | 0.00740 | 0.01600 | 2.162 | 2.149 – 2.176 | Blood |
| Find get | 32768 B | 30 | 0.01905 | 0.00930 | 0.488 | 0.485 – 0.495 | Zig |
| UTF-8 codepoints | 33792 B | 30 | 0.00420 | 0.01180 | 2.810 | 2.744 – 2.821 | Blood |
| ASCII uppercase | 262144 B | 30 | 0.01150 | 0.12445 | 10.822 | 8.419 – 11.839 | Blood |
| Word boundaries | 262144 B | 30 | 0.05915 | 0.13225 | 2.236 | 2.211 – 2.261 | Blood |
| Find get | 262144 B | 30 | 0.14850 | 0.07070 | 0.476 | 0.475 – 0.477 | Zig |
| UTF-8 codepoints | 270336 B | 30 | 0.03150 | 0.09965 | 3.163 | 2.973 – 3.381 | Blood |
| ASCII uppercase | 1048576 B | 30 | 0.07355 | 0.54355 | 7.390 | 6.755 – 7.994 | Blood |
| Word boundaries | 1048576 B | 30 | 0.25780 | 0.57360 | 2.225 | 2.119 – 2.318 | Blood |
| Find get | 1048576 B | 30 | 0.62725 | 0.30560 | 0.487 | 0.455 – 0.509 | Zig |
| UTF-8 codepoints | 1081344 B | 30 | 0.17830 | 0.49470 | 2.775 | 2.691 – 2.846 | Blood |
