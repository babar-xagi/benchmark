# Native CPU benchmarks

Intel(R) Core(TM) i5-10210U CPU @ 1.60GHz · 2026-12-30 UTC · 9 timed rounds after warmup

blood 0.0.26 (#9278c48e, store vintage #33f2e756) · Zig 0.17.1 · Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.43

Median elapsed milliseconds. Lower wins. Last two columns compare Blood with each Zig mode.
A lead needs at least 5% higher median throughput and a lower time in at least 75% of rounds.
This descriptive rule is not a significance test. Quick runs are only for validation.

| Workload | Blood O3 | Zig Safe | Zig Fast | vs Safe | vs Fast |
|---|---:|---:|---:|---|---|
| ALU chained 100,000,000 | 190.483 | 190.315 | 188.243 | Close / mixed | Close / mixed |
| ALU chained 1,000,000,000 | 3338.847 | 3335.052 | 3268.650 | Close / mixed | Close / mixed |
| ALU 4 lanes 100,000,000 | 568.254 | 542.481 | 580.935 | Close / mixed | Close / mixed |
| u64 division 30,000,000 | 296.132 | 301.428 | 299.403 | Close / mixed | Close / mixed |
| FP64 chained 100,000,000 | 210.061 | 207.315 | 207.795 | Close / mixed | Close / mixed |
| Conditional 50% | 7.208 | 7.516 | 7.239 | Close / mixed | Close / mixed |
| Conditional 1.56% | 7.250 | 7.551 | 7.430 | Close / mixed | Close / mixed |
| Heapsort | 55.885 | 66.553 | 56.905 | Blood 1.19× | Close / mixed |
| Prime sieve | 41.925 | 44.411 | 43.012 | Blood 1.06× | Close / mixed |
| Scan 16 KiB | 8.565 | 34.843 | 34.460 | Blood 4.07× | Blood 4.02× |
| Scan 2048 KiB | 19.478 | 43.476 | 40.678 | Blood 2.23× | Blood 2.09× |
| Scan 65536 KiB | 73.211 | 89.373 | 80.611 | Blood 1.22× | Blood 1.10× |
| Chase 16 KiB | 28.796 | 29.565 | 29.448 | Close / mixed | Close / mixed |
| Chase 2048 KiB | 61.277 | 63.661 | 60.356 | Close / mixed | Close / mixed |
| Chase 32768 KiB | 476.554 | 483.754 | 486.001 | Close / mixed | Close / mixed |
| FP64 triad | 10.180 | 11.883 | 11.240 | Blood 1.17× | Blood 1.10× |
| Matrix 256 IJK | 26.349 | 25.197 | 23.614 | Close / mixed | Close / mixed |
| Matrix 256 IKJ | 3.392 | 14.160 | 7.732 | Blood 4.17× | Blood 2.28× |
| Matrix 256 Tile32 | 9.626 | 16.172 | 7.969 | Blood 1.68× | Fast 1.21× |
| Matrix 512 IJK | 212.905 | 212.945 | 207.687 | Close / mixed | Close / mixed |
| Matrix 512 IKJ | 27.828 | 115.452 | 65.830 | Blood 4.15× | Blood 2.37× |
| Matrix 512 Tile32 | 78.703 | 128.569 | 63.922 | Blood 1.63× | Fast 1.23× |
| Parallel x1 | 734.195 | 737.268 | 729.549 | Close / mixed | Close / mixed |
| Parallel x2 | 371.056 | 372.921 | 370.855 | Close / mixed | Close / mixed |
| Parallel x4 | 192.956 | 192.865 | 193.361 | Close / mixed | Close / mixed |
| Parallel x8 | 107.469 | 106.042 | 105.245 | Close / mixed | Close / mixed |

## Fixed-work scaling

Speedup over one worker in the same build.

| Workers | Blood O3 | Zig Safe | Zig Fast |
|---:|---:|---:|---:|
| x1 | 1.00× | 1.00× | 1.00× |
| x2 | 1.98× | 1.98× | 1.97× |
| x4 | 3.80× | 3.82× | 3.77× |
| x8 | 6.83× | 6.95× | 6.93× |

[Interactive comparison](report.html) · [Rates and quartiles](summary.csv) · [All samples](samples.csv) · [Environment](machine.json)
