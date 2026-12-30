#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .bench
output=${1:-.bench/repeat}
bash build.sh
python3 build_times.py 2>.bench/compiler.log || { tail -30 .bench/compiler.log >&2; exit 1; }
python3 execute.py "$output" 30
python3 report_suite.py "$output"
python3 audit.py "$output"
