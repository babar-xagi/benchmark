# Zig and Blood · paired native benchmark suite

[Interactive report](results/report.html) · [Markdown tables and findings](results/REPORT.md) · [Category chart](results/categories.svg) · [Summary CSV](results/summary.csv) · [Report JSON](results/report.json)

The reference run covers **185 matched configurations in 58 workload families**. Different input sizes, orders and worker counts are distinct cases. The suite uses 30 paired rounds per timed configuration. File size is a property of the stripped executable and is measured once. The raw [CSV](results/raw.csv) and [JSON](results/samples.json) contain individual observations. [Machine metadata](results/machine.json) includes compiler versions, seed, affinity, source digests, binary digests and expected outputs.

## Reproduction

Use the repository root and an x86-64 glibc Linux host with eight accessible logical CPUs. The recorded environment is WSL2. Install Blood 0.0.26, Zig 0.17.1, Python 3.10+ with its standard library, GCC, Linux development headers, binutils, pthreads and zlib development files. No third-party Python dependencies or external network services are needed. The pinned Python version in the metadata is best for exact seed replay.

```bash
cd research
bash run.sh
python3 audit.py .bench/repeat
node test_dashboard.js .bench/repeat
```

The last check uses Node.js and is optional. Open `.bench/repeat/report.html` in a browser. The dashboard is self-contained. Neighboring files supply download links. The script keeps the reference snapshot in `results` untouched unless you explicitly choose that output directory. Run only one copy per checkout. Use an idle machine on AC power. Close background jobs, log the power profile, and record temperature and host scheduling if possible.

To regenerate the reports from the supplied observations, run `python3 report_suite.py results`. Use `python3 audit.py results` for a consistency check. An existing local build with different digests will fail the binary identity check. The audit also works from a clean checkout with the ignored binaries absent.

The toolchain emitted warnings about ignored negative AVX10 and AMX target feature flags during the CLI build stage. Neither extension was used by the workload. The flags were left unchanged, and build timings include any diagnostic overhead. The local build log is at `.bench/compiler.log` after running the suite.

### Run selected native cases

From this directory, list the stable IDs and pass one or more to the selector. It uses the same inputs, warmups and output checks as the full run. The first call builds the libraries. Supplying `--skip-build` reuses those files.

```bash
python3 try_case.py --list
python3 try_case.py 1 --rounds 4
python3 try_case.py 136 137 138 --rounds 6 --skip-build
```

IDs 1–181 are native cases. The selector writes `.bench/selected.csv`. Use the full run for the two build cases, process startup and stripped binary size. See the [root tables](../README.md#all-185-results) for every ID.

### Verify the README

Run `python3 readme_charts.py --check` to compare the root tables and all 19 case charts with the checked-in report. Running without `--check` regenerates the marked section and SVG files. The headline and interpretation above the generated section are specific to this reference run and should be reviewed separately if the snapshot changes.

## Workloads and controls

| Area | Actual work |
|---|---|
| CPU and stress | Dependent and independent wrapping u64 arithmetic, division, FP64 recurrence, conditional selection, 100M and 1B iterations, 64 MiB image threshold |
| Memory | Sequential sums over 32 MiB of logical traffic, dependent permutations from 16 KiB to 32 MiB, indirect gather |
| Algorithms and containers | Prefix sums, histograms, lower-bound search, counting sort, heapsort on three distributions, sieve, stack, ring buffer, linear probing, bitset, dynamic vector growth |
| Text and applications | ASCII uppercase, word starts, literal search, code-point counting on valid UTF-8, numeric CSV sum, 5xx log count, byte RLE, grayscale threshold, JSON whitespace removal with escaped quotes |
| Math and compiler optimization | GCD, dot product, polynomial, stencil, three FP64 matrix loop orders. Scalar-source add, multiply and triad versus explicit four-wide vectors with identical inputs. Compilers can auto-vectorize the scalar source. |
| File I/O | Cached reads and buffered writes to private temporary files with 1, 16 and 64 KiB chunks. Open, truncate, validation and persistence are outside the timed region. No fsync or cold storage claim. |
| Networking | An established TCP loopback or Unix stream connection and a common echo peer on another logical CPU. Cases send 64, 1,024 or 16,384 bytes. Single round trips and 128-request batches are separate. TCP_NODELAY is enabled. |
| Async | One cooperative pump with nonblocking Unix datagram socket pairs, 1–32 lanes and four in-flight packets per lane. Sends and receives alternate after filling the window. Language-specific async executors are N/A. |
| Concurrency and scalability | A shared pthread harness pins workers on distinct cores first, then SMT siblings. A barrier releases tasks and waits for completion. Fixed total work measures strong scaling. Fixed work per thread measures weak scaling. Thread creation is excluded. |
| Build, startup and size | Two tiny native CLIs write the same six bytes. New project builds use fresh local directories, Blood object caching disabled, Zig local cache isolated. Shared compiler installations and global caches remain available. Warm rebuilds retain caches and recreate the output. Launch timing includes Python process dispatch, loading, output capture and exit. GNU strip removes symbols in both size measurements. |

These are application kernels and bounded stress tests. Production services, full parsers, disk durability, WAN behavior, power draw and long-duration reliability require separate experiments. The CPU and I/O measurements cover the code in this directory, including C ABI wrappers. They cannot establish a general language ranking.

## Timing and output checks

- [Build script](build.sh) compiles Blood with `BLOOD_CPU=native --release --opt 3` and Zig with `-O ReleaseFast -mcpu=native -fllvm`. Bounds checking, runtime features and default vector growth policies can differ. [Blood](blood/) and [Zig](zig/) implement the timed kernels. The base files match the parent suite. The result collector uses the parent `bench.py` for CPU topology.
- [Cases](cases.py) generates a single input pair per case. Both workers load those bytes into 64-byte-aligned buffers. Dynamic vector tests additionally allocate inside the native implementation. Python computes expected scalars and output buffers independently. The two long ALU recurrences use frozen, cross-checked values from the [earlier run](../results/samples.csv). Small recurrences have direct Python references. Dyadic FP inputs avoid rounding ambiguity in the selected workloads.
- [Runner](runner.c) compares through the [driver](execute.py). A bad scalar, output CRC-32, trap, timeout or child failure aborts the run. The CRC covers every byte of the output buffer, including per-task answers and file readback. It is a compact mismatch detector, so a collision is possible. Timing excludes buffer preparation, validation, subprocess control and input generation. The only timed file operations are reads or writes. Compiler and startup outputs are checked against `ready\n`.
- Each native case starts two separate persistent workers, one per language. Two warmups per build precede timed rounds. A seeded shuffle selects the first build for each pair of rounds and the next round reverses it. Each build runs first 15 times. Build tests use one discarded warmup, startup uses three, and both alternate run order. No outliers are removed. The workloads follow a fixed sequence. Measurements across cases can experience different clock rates or background conditions.
- The timer uses `CLOCK_MONOTONIC_RAW` inside the worker. Process tests use Python's monotonic high-resolution clock. Wall time includes dispatch, FFI wrappers and any descheduling. The shortest kernels are sensitive to timer granularity and measurement overhead. P95 uses linear interpolation on the 30 samples. No P99 or tail SLA claim is justified by this sample size.

## Metrics and limits

| Field | Interpretation |
|---|---|
| `ns`, `median_ns`, `p95_ns`, `mad_ns` | Batch elapsed time, median, 95th percentile and median absolute deviation. The summary also includes mean, sample standard deviation, P05 and range. |
| `throughput_s`, `ns_per_unit` | Work per second and amortized time from the median. The unit column distinguishes bytes, FLOP, packets, round trips, updates and items. A single-request batch measures one round trip. |
| `cycles`, `instructions`, `cache_misses` | Linux perf_event_open for the caller in user mode. Counts bracket the timer and include some instrumentation. Generic cache misses are hardware events, not L1 misses or unique cache lines. Virtualized PMU fidelity is unverified. Kernel, hypervisor and echo peer work are excluded. Events that fail to open or run for less than the full interval are omitted. |
| `rss_kib` | Process peak RSS from Linux VmHWM since exec as observed after each batch. Includes the driver, runtime, resident inputs, outputs, warmups and thread pages. This is a running high-water mark, not incremental heap usage. |
| `alloc_calls`, `alloc_bytes` | Caller-thread requests to dynamically interposed glibc malloc, calloc, realloc, aligned_alloc and posix_memalign. Requested bytes include reallocation sizes. Internal pools, direct mmap, static/internal allocator calls and other threads may bypass these hooks. Zero means no intercepted requests. |
| Missing values | Blank CSV cells, JSON null or absent nonapplicable fields, and N/A in the dashboard. Process tests have no in-worker counters. Parallel tests omit caller-only allocation and hardware counters. The WSL environment exposes no readable package energy channel. Joules, watts and throughput per watt are N/A. |

## Statistical interpretation

Zig median elapsed time divided by Blood median elapsed time gives Blood's relative throughput. Values below 1 favor Zig. The size row uses Zig bytes divided by Blood bytes. The smaller file wins that row without a sampling interval.

The analysis draws 2,000 deterministic paired bootstrap samples, preserving run pairs and recomputing the ratio of medians. Individual leads require a 5% throughput margin, a 95% percentile interval excluding 1 and wins in at least 75% of rounds. Category ratios are geometric means across sizes within each family and then across families. Category leads use the same margin and interval, with no pooled round vote across dissimilar workloads. Category intervals hold families fixed and resample paired rounds independently within cases.

These intervals describe this session. Correlated thermal drift, common VM interference and multiple comparisons can make them optimistic. There is no correction for multiple tests, no randomized host sample and no formal equivalence test. Mixed means the descriptive criteria did not establish a lead. Inspect per-case data before acting on a category result.
