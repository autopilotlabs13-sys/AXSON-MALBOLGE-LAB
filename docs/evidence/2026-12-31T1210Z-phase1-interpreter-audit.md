# Phase 1 — Interpreter correctness audit

Timestamp: 2026-12-31T12:10Z

## Objective
Audit `malbolge_lab.core` against the original Olmstead interpreter source, resolve the open memory-fill question, and document ambiguities that remain.

## Source files inspected
- `research/ref/tio_malbolge.c`, a copy of the original C interpreter (TryItOnline/malbolge on GitHub). Its header is `'98 Ben Olmstead … I hereby place it in the public domain`. Verified by checksum against the sange.fi copy (see Phase 2).
- `src/malbolge_lab/core.py` (interpreter).
- Spec text from esolangs.org (Malbolge page) and the Wikipedia article.

## Commands executed
```
gcc -std=gnu99 -O2 -Ishim -o orig_malbolge orig_malbolge.c   # with an empty malloc.h shim (macOS lacks it)
./orig_malbolge hello.mb                                       # -> "Hello, world." exit 0
printf abc | ./orig_malbolge cat.mb                             # echoes abc, then byte 168 forever
research/audit/run_audit.sh                                      # table/op/validation audit + differential runs
```

## Results (verified against the original C source)
- **Memory fill order is resolved.** The original does `mem[i] = op(mem[i-1], mem[i-2])`. The implementation uses `crazy(mem[i-1], mem[i-2])`, which matches. The Wikipedia notation `crz [m-2],[m-1]` used the opposite convention. Earlier this was listed as unresolved.
- **Crazy operation.** The original's `o[9][9]` table computed with base-9 digits matches `core.crazy` on 20,000 random pairs (0 mismatches). The operand order `op(a, mem[d])` matches the implementation.
- **Encipherment table** `xlat2` matches `core._XLAT_TRANSLATED` exactly; `xlat1` is a permutation of printable ASCII.
- **Opcode dispatch.** The original switches on `xlat1[(c-33+i) % 94]`. The implementation's numeric opcodes {4,5,23,39,40,62,68,81} map to `i < / * j p o v` under this table. This is checked for all 94 values.
- **Source validation.** For every printable character and every position mod 94, the original's `strchr("ji*p</vo", …)` check and the implementation's check accept exactly the same characters.
- **Execution semantics** (`a`, `c`, `d` updates, `c`/`d` wrap at 59049, enciphering after non-halting instructions, `c = [d]` followed by enciphering the new `c`, input EOF = 59048, output `a % 256`) match the original's code.

## Changes made (`src/malbolge_lab/core.py`, `tests/test_core.py`)
- **Bug fixed.** The loader rejected any non-graphic byte. The original stores them unchecked and faults only when fetched. This made Scheffer's `copy.mal` fail to load. The loader now validates only bytes 33–126 (exactly as the original does), stores other bytes, and faults on fetch. Text input must be latin-1; characters above 255 are rejected.
- Test updated: non-graphic bytes load and fault only when fetched; non-latin-1 text is rejected.

## Failures and corrections during this phase
1. First version of the loader was stricter than the reference and rejected `copy.mal`. Found by the differential run, fixed as above.
2. My first table parser stopped at the first `;`, which occurs inside the `xlat1` string literal. The parser was corrected; no implementation change.

## Unresolved specification ambiguities (not invented; documented)
- Invalid instruction fetch: the original **spins forever** (`continue` without advancing). The implementation reports `fault`. Deliberate deviation.
- Programs with fewer than two instruction characters: undefined in the spec; the original reads `mem[-1]`. The implementation rejects them.
- Enciphering a value outside 33–126: undefined C behaviour in the original (`xlat2[value-33]` out of range). The implementation uses `(value-33) mod 94`. Deliberate, documented.
- EOF input value 59048 is taken from the spec page and the original source (`a = 59048`).

## Limitations
- The original was compiled and run only on macOS arm64 (Apple clang via `gcc`).
- The original's behaviour on invalid fetch cannot be observed (it never terminates), so that deviation is verified only by the fault path of the implementation, not by comparison with the original.

## Remaining work
None blocking. The out-of-range encipherment case could be compared only if a program is found that writes to its own cell with an out-of-range value; none of the fuzzed programs did so in a way the comparison distinguished.
