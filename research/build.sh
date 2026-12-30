#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .bench
(cd blood
blood check
blood test
blood lint
BLOOD_CPU=native blood build --release --opt 3 --emit cdylib --emit-header ../.bench/api.h -o ../.bench/blood.so)
zig fmt --check zig
zig build-lib zig/suite.zig -lc -dynamic -fstrip -O ReleaseFast -mcpu=native -fllvm -femit-bin=.bench/zig.so
gcc -O2 -Wall -Wextra -fno-builtin -rdynamic runner.c -o .bench/runner -ldl -pthread -lz
