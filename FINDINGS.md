# Blood 0.0.26 vs Zig 0.17.1 on the Core i5-10210U

**The biggest difference came from matrix access order.** For 512×512 FP64 multiplication, Blood's time dropped from 212.91 ms to 27.83 ms when the inner loop walked contiguous rows. The same change took Zig ReleaseFast from 207.69 ms to 65.83 ms. For simple integer loops the two builds were within a few percent.

These observations cover the [nine-round WSL2 run](results/machine.json). Every one of the 702 timed outputs agreed across builds for the same input. See the [full table](results/REPORT.md), [interactive charts](results/report.html), [measurements](results/samples.csv) and [instructions](results/instructions.md).

## CPU arithmetic

One ALU iteration shifts, XORs, multiplies and adds using the previous result. The 100 million iteration case took 190.48 ms in Blood, 190.32 ms in Zig Safe and 188.24 ms in Zig Fast. The billion iteration case took 3.339 s, 3.335 s and 3.269 s respectively. Zig Fast had the lowest median but won only five of nine billion-iteration pairs against Blood.

All builds slowed during the long case. For example, Blood went from 525 million updates/s at 100 million to 300 million updates/s at one billion. The raw billion-iteration samples span 1.98–3.87 s across builds. CPU frequency, host load and power limits were uncontrolled. No frequency or temperature counters were recorded, so the cause cannot be isolated. A tenfold extrapolation from the short case would underestimate this run.

The four independent chains allow instruction-level parallelism. Zig generated packed integer operations including `vpmuludq` and Blood used scalar `imul`. The timings varied too much for a clear lead. Variable division and dependent FP64 arithmetic were also close. The two conditional tests compile to conditional moves in all three builds, so their similar timings say little about branch misprediction costs.

## Matrix multiplication

| 512×512 FP64 | Blood O3 | Zig Safe | Zig Fast |
|---|---:|---:|---:|
| IJK | 1.26 GFLOP/s | 1.26 GFLOP/s | 1.29 GFLOP/s |
| IKJ | **9.65 GFLOP/s** | 2.33 GFLOP/s | 4.08 GFLOP/s |
| 32×32 tiles | 3.41 GFLOP/s | 2.09 GFLOP/s | 4.20 GFLOP/s |

In IJK order, successive reads down a column of B are 4,096 bytes apart at N=512. IKJ reuses one A value across a contiguous row update. Blood emitted 256-bit packed multiply and add instructions (`vmulpd`, `vaddpd`) for this path. Both Zig builds emitted scalar double operations (`vmulsd`, `vaddsd`). This helps explain Blood's 2.37× lead over Zig Fast on identical IKJ loops. The generated code is specific to these versions, sources and flags.

Zig Fast won all nine paired tiled runs at each dimension. At 512 it was 1.23× faster than Blood on that implementation. However, the fastest tested Blood variant (IKJ) still delivered 2.30× the throughput of the fastest tested Zig variant (tiled). The single tile size is an experiment. No tuning search, hand-written SIMD or vendor BLAS was used.

## Memory and algorithms

- A 16 KiB buffer scanned repeatedly gave 125.36 GB/s in Blood and 31.16 GB/s in Zig Fast. Blood used packed `vpaddq`, while Zig's loop used unrolled scalar additions. This 4.02× gap fell to 2.09× at 2 MiB and 1.10× at 64 MiB. These are effective read rates including cache reuse.
- Dependent loads behaved differently. At 32 MiB each lookup took about 119 ns for Blood and 122 ns for Zig Fast. A dependency chain limits the opportunity to process several elements at once.
- Heapsort took 55.88 ms for Blood and 56.91 ms for Zig Fast. Zig Safe took 66.55 ms. Prime counting returned 664,579 in each build. Both workloads were close between Blood and Zig Fast.

## Parallel scaling and interpretation

With 400 million updates split over eight pinned workers the medians were 107.47 ms for Blood, 106.04 ms for Zig Safe and 105.25 ms for Zig Fast. That corresponds to 6.83×, 6.95× and 6.93× the single-worker throughput. WSL exposed four cores and eight logical CPUs. The harness dispatches the same native calls from Python threads, so this measures compute scaling through a common driver.

Under the [report rule](README.md#measurement-and-correctness), Blood led Zig Fast on six cases and Zig Fast led on two. Eighteen were close or mixed. Several rows test the same kernel with different sizes. Counting those rows as independent votes would give misleading weight to repeated workloads. For an application dominated by row-wise FP64 processing, start by testing Blood's IKJ path. For primarily scalar code, these measurements give little reason to choose based on speed alone.
