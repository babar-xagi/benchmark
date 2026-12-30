// C ABI for the shared driver. Buffers must be disjoint and sizes valid.
export fn bench_mix(n: u64, seed: u64) u64 {
    var x = seed;
    for (0..n) |i| x = (x ^ (x >> 17)) *% 1664525 +% i;
    return x;
}

export fn bench_lanes(n: u64, seed: u64) u64 {
    var a = seed;
    var b = seed +% 1;
    var c = seed +% 2;
    var d = seed +% 3;
    for (0..n) |i| {
        a = (a ^ (a >> 17)) *% 1664525 +% i;
        b = (b ^ (b >> 17)) *% 1664525 +% i;
        c = (c ^ (c >> 17)) *% 1664525 +% i;
        d = (d ^ (d >> 17)) *% 1664525 +% i;
    }
    return a ^ b ^ c ^ d;
}

export fn bench_divide(n: u64, seed: u64) u64 {
    var x = seed;
    for (0..n) |i| x = (x *% 1664525 +% i) / ((i & 255) + 3);
    return x;
}

export fn bench_real(n: u64, seed: f64) f64 {
    var x = seed;
    for (0..n) |_| x = 0.0000000001 + 0.999999999 * x;
    return x;
}

export fn bench_select(p: [*]const u64, len: usize, threshold: u64) u64 {
    var x: u64 = 0;
    for (p[0..len]) |v| {
        if (v < threshold) {
            x +%= v;
        } else {
            x ^= v;
        }
    }
    return x;
}

export fn bench_sum(p: [*]const u64, len: usize, passes: u64) u64 {
    var x: u64 = 0;
    for (0..passes) |_| {
        for (p[0..len]) |v| x +%= v;
    }
    return x;
}

export fn bench_chase(p: [*]const u64, len: usize, n: u64) u64 {
    const a = p[0..len];
    var x: u64 = 0;
    for (0..n) |_| x = a[x];
    return x;
}

export fn bench_triad(ap: [*]const f64, al: usize, bp: [*]const f64, bl: usize, noalias cp: [*]f64, cl: usize) void {
    const a = ap[0..al];
    const b = bp[0..bl];
    const c = cp[0..cl];
    for (0..a.len) |i| c[i] = a[i] + 3.0 * b[i];
}

export fn bench_naive(n: usize, ap: [*]const f64, al: usize, bp: [*]const f64, bl: usize, noalias cp: [*]f64, cl: usize) void {
    const a = ap[0..al];
    const b = bp[0..bl];
    const c = cp[0..cl];
    for (0..n) |i| {
        for (0..n) |j| {
            var x = c[i *% n +% j];
            for (0..n) |k| x += a[i *% n +% k] * b[k *% n +% j];
            c[i *% n +% j] = x;
        }
    }
}

export fn bench_matrix(n: usize, ap: [*]const f64, al: usize, bp: [*]const f64, bl: usize, noalias cp: [*]f64, cl: usize) void {
    const a = ap[0..al];
    const b = bp[0..bl];
    const c = cp[0..cl];
    for (0..n) |i| {
        for (0..n) |k| {
            const v = a[i *% n +% k];
            for (0..n) |j| c[i *% n +% j] += v * b[k *% n +% j];
        }
    }
}

export fn bench_tiled(n: usize, ap: [*]const f64, al: usize, bp: [*]const f64, bl: usize, noalias cp: [*]f64, cl: usize) void {
    const a = ap[0..al];
    const b = bp[0..bl];
    const c = cp[0..cl];
    var ii: usize = 0;
    while (ii < n) : (ii +%= 32) {
        var kk: usize = 0;
        while (kk < n) : (kk +%= 32) {
            var jj: usize = 0;
            while (jj < n) : (jj +%= 32) {
                const ie = @min(ii +% 32, n);
                const ke = @min(kk +% 32, n);
                const je = @min(jj +% 32, n);
                for (ii..ie) |i| {
                    for (kk..ke) |k| {
                        const v = a[i *% n +% k];
                        for (jj..je) |j| c[i *% n +% j] += v * b[k *% n +% j];
                    }
                }
            }
        }
    }
}

export fn bench_sieve(ptr: [*]u8, len: usize) u64 {
    const composite = ptr[0..len];
    var p: usize = 2;
    while (p *% p < len) : (p +%= 1) {
        if (composite[p] == 0) {
            var j = p *% p;
            while (j < len) : (j +%= p) composite[j] = 1;
        }
    }
    var count: u64 = 0;
    for (2..len) |i| {
        if (composite[i] == 0) count +%= 1;
    }
    return count;
}

fn sift(a: []u64, start: usize, end: usize) void {
    var i = start;
    while (2 *% i +% 1 < end) {
        var j = 2 *% i +% 1;
        if (j +% 1 < end and a[j] < a[j +% 1]) j +%= 1;
        if (a[i] >= a[j]) break;
        const tmp = a[i];
        a[i] = a[j];
        a[j] = tmp;
        i = j;
    }
}

export fn bench_sort(ptr: [*]u64, len: usize) void {
    const a = ptr[0..len];
    var i = len / 2;
    while (i > 0) {
        i -%= 1;
        sift(a, i, len);
    }
    var end = len;
    while (end > 1) {
        end -%= 1;
        const tmp = a[0];
        a[0] = a[end];
        a[end] = tmp;
        sift(a, 0, end);
    }
}

test "mix has a loop dependency" {
    try @import("std").testing.expectEqual(@as(u64, 11651675), bench_mix(1, 7));
}
