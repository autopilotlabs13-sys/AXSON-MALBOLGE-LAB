#!/usr/bin/env bash
# Full differential audit: fetch + verify references, compile both C builds, run the comparison.
# Requires: gcc, python3 with the project venv at ../../.venv (PYTHONPATH is set below).
set -euo pipefail
cd "$(dirname "$0")"
./fetch_reference.sh
rm -rf work && mkdir -p work/shim
: > work/shim/malloc.h   # macOS has no malloc.h; the C source only uses it for MSVC's _halloc
cp reference/orig_malbolge.c work/orig_malbolge.c
cp reference/sange/*.mal work/
cp ../../programs/hello_cooke.mb work/hello.mb
cp ../../programs/cat.mb work/cat.mb
(cd work && gcc -std=gnu99 -O2 -Ishim -o orig_malbolge orig_malbolge.c 2>/dev/null)
cp make_instrumented.py diff_verify.py work/
(cd work && python3 make_instrumented.py && gcc -std=gnu99 -O2 -Ishim -o instr_malbolge instr_malbolge.c 2>/dev/null)
(cd work && PYTHONPATH="../../../src" ../../../.venv/bin/python diff_verify.py)
