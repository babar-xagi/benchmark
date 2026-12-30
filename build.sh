#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .bench
(
    cd bloodlang
    blood check
    blood test
    blood lint
    BLOOD_CPU=native blood build --release --opt 3 --emit cdylib --emit-header ../.bench/api.h -o ../.bench/blood.so
)
zig fmt --check ziglang/src/kernels.zig
zig test ziglang/src/kernels.zig
for mode in ReleaseSafe ReleaseFast; do
    zig build-lib ziglang/src/kernels.zig -dynamic -fllvm -mcpu=native -O "$mode" -femit-bin=".bench/$mode.so"
done
