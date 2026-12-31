# Testing

## Commands

```bash
.venv/bin/python -m pytest -q          # backend
cd web && npm test                      # dashboard (Vitest)
cd web && npm run build                 # typecheck (incl. tests) and production build
research/audit/run_audit.sh             # differential audit against the original C interpreter (needs network, gcc)
```

## Results (2026-12-31, macOS arm64, Python 3.15.2, pytest 9.2.0, Node 26, Vitest 2.1.9)

| Suite | Result |
|---|---|
| Backend `pytest` | **85 passed**, 0 failed. One deprecation warning from Starlette's TestClient. |
| Dashboard `vitest run` | **13 passed**, 0 failed |
| Dashboard `npm run build` | typecheck clean; build succeeded |
| Differential audit `run_audit.sh` | checksums OK; tables and rules equivalent; 5 fixed programs agree; 400 fuzzed programs (274 fault, 126 halt), **0 disagreements** |
| Launcher with `--host 0.0.0.0` | refused, exit 2 |

Full output of the audit is in `research/audit/run_audit.log`. Evidence reports: `docs/evidence/`.

## Coverage

- `test_core.py` (21): XLAT permutation; crazy operation against the Wikipedia example; non-commutativity; rotation as a 10-cycle; encipherment range; Hello World halts with its output; cat echoes input and then hits its step budget; whitespace ignored; short and non-latin-1 source rejected; non-graphic bytes load and fault only when fetched; exact step budget.
- `test_runtime.py` (14): isolated Hello World with metrics; malformed source rejected by the worker; timeout kills a runaway program; step and output limits; oversized source and stdin rejected; invalid limits raise; **memory monitor kills a process over a 1 MiB limit**; memory limit `None`; peak RSS measured; concurrent runs from threads; high-byte text sources run as the same bytes in-process and isolated.
- `test_library.py` (7): index loads (five programs); source byte-for-byte; provenance; unknown ids; invalid ids, path traversal, bad match modes.
- `test_validator.py` (6): every library case passes; wrong output and wrong status reported; prefix mode; independent inputs.
- `test_benchmark.py` (9): repeats recorded; summary statistics; no stdev with one sample; environment recorded; bad case and repeat bounds; JSON and CSV exports.
- `test_store.py` (4): benchmark round trip; unknown benchmark reference rejected; experiment round trip; blank title rejected.
- `test_api.py` (17): health; listing (five programs); detail with source; 404s; run from library and custom source; source-or-id rule; timeout bound; validate; benchmark create, list, get and export; experiments; JSON 404 for unknown API routes; **Host header rebinding rejected (400)**; loopback accepted; **POST/DELETE without JSON → 415**.
- `test_concurrency.py` (7): WAL, busy timeout, foreign keys; 8 threads × 25 concurrent experiment inserts (200 unique ids, integrity ok); identical experiments stored separately; simultaneous benchmark requests do not overlap; a crashing benchmark saves nothing and releases the lock; deterministic fields reproducible; integrity after mixed writes.
- Dashboard `App.test.tsx` (13): program library listing, source and switching; library run with stdin; custom source editing sent as `source`; loading state; timeout displayed as a warning; API error message; validation pass and mismatch; benchmark history list and detail with CPU unavailable and export links; running a benchmark; history error state; saving an experiment.

## Verified checks that are not automated tests
- Mutation: removing the benchmark lock makes the overlap test fail (`benchmarks overlapped`).
- Live socket: the launcher listens on `127.0.0.1` only (`lsof`).
- Live probe: `Host: evil.example` → 400.

## Not covered (see the evidence reports for detail)
- End-to-end CPU-limit enforcement.
- The 503 responses for run-slot and benchmark-lock waits over real HTTP.
- Multiple server processes sharing one database.
- Real browser end-to-end tests and accessibility audit.
- Equivalence with the original interpreter on invalid fetch (the original never terminates there).
- Platforms other than macOS arm64.
