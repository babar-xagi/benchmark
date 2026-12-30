const std = @import("std");
extern "c" fn read(fd: i32, dst: [*]u8, n: usize) isize;
extern "c" fn write(fd: i32, src: [*]const u8, n: usize) isize;

export fn bench_fp(op: u64, ap: [*]const f64, n: usize, bp: [*]const f64, bl: usize, noalias cp: [*]f64, cl: usize) f64 {
    const a = ap[0..n];
    const b = bp[0..bl];
    const c = cp[0..cl];
    var total: f64 = 0;
    switch (op) {
        0 => {
            for (0..n) |i| total += a[i] * b[i];
        },
        1 => {
            for (0..n) |i| c[i] = (a[i] * a[i] + 2.0) * a[i] + b[i];
        },
        2 => {
            for (1..n - 1) |i| c[i] = (a[i - 1] + 2.0 * a[i] + a[i + 1]) * 0.25;
        },
        3 => {
            for (0..n) |i| c[i] = a[i] + b[i];
        },
        4 => {
            for (0..n) |i| c[i] = a[i] * b[i];
        },
        else => {
            const V = @Vector(4, f64);
            const k: V = @splat(3.0);
            var i: usize = 0;
            while (i < n) : (i += 4) {
                const av: V = a[i..][0..4].*;
                const bv: V = b[i..][0..4].*;
                const out = if (op == 5) av + bv else if (op == 6) av * bv else av + k * bv;
                c[i..][0..4].* = out;
            }
        },
    }
    return total;
}

export fn bench_transfer(op: u64, fd: i32, chunk: usize, sp: [*]const u8, len: usize, noalias dp: [*]u8, dl: usize) u64 {
    const src = sp[0..len];
    const dst = dp[0..dl];
    var at: usize = 0;
    while (at < len) : (at += chunk) {
        const end = at + chunk;
        var pos = at;
        if (op != 0) {
            while (pos < end) {
                const r = write(fd, src[pos..end].ptr, end - pos);
                if (r <= 0) return 0;
                pos += @intCast(r);
            }
        }
        if (op != 1) {
            pos = at;
            while (pos < end) {
                const r = read(fd, dst[pos..end].ptr, end - pos);
                if (r <= 0) return 0;
                pos += @intCast(r);
            }
        }
    }
    return at;
}

export fn bench_pump(base: i32, lanes: usize, sp: [*]const u8, len: usize, noalias dp: [*]u8, dl: usize) u64 {
    const src = sp[0..len];
    const dst = dp[0..dl];
    var sent: usize = 0;
    var got: usize = 0;
    while (got < len) {
        while (sent < len and sent - got < lanes * 1024) {
            const tx = base + @as(i32, @intCast(2 * ((sent / 256) % lanes)));
            if (write(tx, src[sent .. sent + 256].ptr, 256) == 256) {
                sent += 256;
            } else break;
        }
        if (got < sent) {
            const rx = base + @as(i32, @intCast(2 * ((got / 256) % lanes))) + 1;
            if (read(rx, dst[got .. got + 256].ptr, 256) == 256) got += 256;
        }
    }
    return got;
}

export fn bench_ints(op: u64, p: [*]const u64, n: usize, noalias d: [*]u64, len: usize) u64 {
    const a = p[0..n];
    const dst = d[0..len];
    var s: u64 = 0;
    switch (op) {
        0 => {
            for (a) |x| dst[x & 255] +%= 1;
        },
        1 => {
            for (a, 0..) |x, i| {
                s +%= x;
                dst[i] = s;
            }
        },
        2 => {
            for (a, 0..) |x, i| dst[i] = a[x & (n - 1)];
        },
        3 => {
            for (0..n) |i| {
                const x = (i *% 1664525) & (n * 4 - 1);
                var lo: usize = 0;
                var hi = n;
                while (lo < hi) {
                    const mid = (lo + hi) / 2;
                    if (a[mid] < x) {
                        lo = mid + 1;
                    } else {
                        hi = mid;
                    }
                }
                s +%= lo;
            }
        },
        4 => {
            var top: usize = 0;
            for (a) |x| {
                if (top > 0 and (x & 1) == 0) {
                    top -= 1;
                    s ^= dst[top];
                } else {
                    dst[top] = x;
                    top += 1;
                }
            }
        },
        5 => {
            for (a, 0..) |x, i| {
                const j = i & 1023;
                s ^= dst[j];
                dst[j] = x;
            }
        },
        6 => {
            for (a) |x| {
                var j = (x *% 2654435761) & (len - 1);
                while (dst[j] != 0 and dst[j] != x) j = (j + 1) & (len - 1);
                if (dst[j] == 0) {
                    dst[j] = x;
                    s +%= 1;
                }
            }
        },
        7 => {
            for (a) |x| {
                const pos = x & (n - 1);
                const mask = @as(u64, 1) << @as(u6, @truncate(pos));
                const v = dst[pos / 64];
                if ((v & mask) == 0) s +%= 1;
                dst[pos / 64] = v | mask;
            }
        },
        8 => {
            for (a) |x| dst[n + (x & 255)] +%= 1;
            var pos: usize = 0;
            for (0..256) |i| {
                for (0..dst[n + i]) |_| {
                    dst[pos] = i;
                    pos += 1;
                }
            }
        },
        9 => {
            for (a) |v| {
                var x = v >> 32;
                var y = v & 4294967295;
                while (y != 0) {
                    const t = x % y;
                    x = y;
                    y = t;
                }
                s +%= x;
            }
        },
        else => {
            var v: std.ArrayList(u64) = .empty;
            defer v.deinit(std.heap.c_allocator);
            for (a) |x| v.append(std.heap.c_allocator, x) catch @panic("allocation");
            for (0..n) |i| dst[i] = v.items[n - 1 - i];
        },
    }
    return s;
}

export fn bench_bytes(op: u64, p: [*]const u8, n: usize, noalias d: [*]u8, len: usize) u64 {
    const a = p[0..n];
    const out = d[0..len];
    var count: u64 = 0;
    switch (op) {
        0 => {
            for (a, 0..) |x, i| out[i] = if (x >= 97 and x <= 122) x - 32 else x;
        },
        1 => {
            var word = false;
            for (a) |x| {
                if (x > 32 and !word) count += 1;
                word = x > 32;
            }
        },
        2 => {
            for (0..n - 2) |i| {
                if (a[i] == 103 and a[i + 1] == 101 and a[i + 2] == 116) count += 1;
            }
        },
        3 => {
            var x: u64 = 0;
            for (a) |v| {
                if (v == 44 or v == 10) {
                    count +%= x;
                    x = 0;
                } else {
                    x = x *% 10 +% v -% 48;
                }
            }
        },
        4 => {
            var start = true;
            for (a) |x| {
                if (start and x == 53) count += 1;
                start = x == 10;
            }
        },
        5 => {
            var i: usize = 0;
            while (i < n) {
                var j = i + 1;
                while (j < n and j - i < 255 and a[j] == a[i]) j += 1;
                out[count] = @intCast(j - i);
                out[count + 1] = a[i];
                count += 2;
                i = j;
            }
        },
        6 => {
            for (a, 0..) |x, i| out[i] = if (x >= 128) 255 else 0;
        },
        7 => {
            for (a) |v| {
                if (v & 192 != 128) count += 1;
            }
        },
        else => {
            var quoted = false;
            var escaped = false;
            for (a) |v| {
                if (quoted or v > 32) {
                    out[count] = v;
                    count += 1;
                }
                if (v == 34 and !escaped) quoted = !quoted;
                escaped = v == 92 and !escaped;
            }
        },
    }
    return count;
}
