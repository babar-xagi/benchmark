#!/usr/bin/env python3
"""Capture small, reproducible excerpts from the matching native libraries."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

folder = Path(sys.argv[1] if len(sys.argv)>1 else "results")
info = json.loads((folder / "machine.json").read_text())
lines = ["# Generated instructions", "",
         "Selected instructions in the exported functions, from GNU objdump. "
         "These are static excerpts. Calls to helpers and runtime paths can contain other instructions.", ""]
for name, expected in info["libraries"].items():
    lib = Path(f".bench/{name}.so")
    if hashlib.sha256(lib.read_bytes()).hexdigest() != expected:
        raise ValueError(f"{name} has been rebuilt since this run")
    lines += [f"## {name}", "", "```asm"]
    for kernel in ("mix", "lanes", "select", "sum", "matrix", "triad"):
        listing = subprocess.check_output(
            ["objdump", "-d", "--no-show-raw-insn", "--disassemble=bench_"+kernel, lib], text=True)
        lines.append("bench_" + kernel)
        seen = set()
        for s in listing.splitlines():
            match = re.search(r"\s(imul|xor|shr|cmov\w+|v?pmul\w+|v?paddq|v?mul[ps]d|v?add[ps]d|vfm\w+|add)\s", s)
            if not match:
                continue
            op = match.group(1)
            if op in seen or (op == "add" and (kernel != "sum" or "(" not in s)):
                continue
            seen.add(op)
            lines.append("  " + s.strip().replace("\t","  "))
    lines += ["```", ""]
(folder / "instructions.md").write_text("\n".join(lines))
