# Testing

## Run

```bash
.venv/bin/python -m pytest -q
(cd web && npm run build)   # typecheck and production build of the dashboard
```

## Last recorded results (2026-12-31, macOS arm64, Python 3.15.2, pytest 9.2.0)

- Backend: **67 passed**, 0 failed. One deprecation warning from Starlette's
  `TestClient` (it asks for `httpx2`); it does not affect results.
- Dashboard: `tsc --noEmit` clean; `vite build` succeeded.
- Browser check (built-in browser, served by uvicorn on 127.0.0.1): overview loads live counts; validation runs both programs and shows all cases passing; a benchmark run records samples and environment and shows export links.

## Coverage

- `test_core.py`: XLAT permutation; crazy operation against Wikipedia's example; non-commutativity; rotation as a 10-cycle; encipherment range; Hello World halts with its output; cat echoes input then hits its step budget; whitespace ignored; short, non-graphic and non-instruction source rejected; exact step budget.
- `test_runtime.py`: isolated Hello World with metrics; malformed source rejected by the worker; timeout kills a runaway program; step and output limits; oversized source and stdin rejected; invalid limits raise.
- `test_library.py`: index loads; source byte-for-byte; provenance exposed; unknown ids; invalid ids, path traversal and bad match modes rejected.
- `test_validator.py`: every library case passes; wrong output and wrong status reported; prefix mode; independent inputs.
- `test_benchmark.py`: every repeat recorded; summary statistics; no stdev with one sample; environment recorded; bad case and repeat bounds rejected; JSON and CSV exports.
- `test_store.py`: benchmark round trip; unknown benchmark reference rejected; experiment round trip; blank title rejected.
- `test_api.py`: health and listing; detail with source; 404s; run from library and custom source; source-or-id rule; timeout bound; validate; benchmark create, list, get and export; experiment create and list; JSON 404 for unknown API routes.

## Not covered

- Equivalence with the original Olmstead interpreter (not checked; see MALBOLGE_LANGUAGE_NOTES.md).
- Memory limits on macOS (not enforced there; see SECURITY.md).
- Concurrent API requests.
- Dashboard components have no automated tests; they were exercised manually in the browser.
- Benchmarks are not compared against any baseline; no performance claims are made.
