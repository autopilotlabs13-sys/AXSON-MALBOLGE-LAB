# Changelog

## Unreleased (Phase 2 hardening)

### Interpreter
- Loader now matches the original reference loader: non-graphic bytes are stored unchecked and fault only when fetched. Fixes `copy.mal`, which failed to load.
- Text sources must be single-byte (latin-1).

### Runtime
- Fixed: text sources were UTF-8 encoded, corrupting bytes 128–255 in isolated runs.
- Memory limit now enforced by polling resident memory (macOS cannot set `RLIMIT_AS`). Previously the failure was silently ignored. New status `memory_limit`; `peak_rss_kb` recorded.
- CPU-time limit (`RLIMIT_CPU`) applied by the worker.
- No `preexec_fn`; safe from multiple threads.

### API and security
- Host header allowlist (127.0.0.1, localhost, [::1]); fixes a DNS-rebinding exposure.
- POST/PUT/PATCH/DELETE require `application/json` (415 otherwise).
- At most 4 concurrent isolated runs (503 after 30 s wait).
- One benchmark at a time (lock).
- `python -m malbolge_lab.serve` binds 127.0.0.1 only and refuses other hosts.

### Storage
- SQLite WAL mode, 10-second busy timeout, foreign keys on.
- Benchmarks written only when complete.

### Programs
- Added `answer_42`, `copy_scheffer`, `bottles_99` (sange.fi package), with expected outputs from the original interpreter.

### Research and tests
- `research/audit/`: reference fetch with checksums, instrumented original, differential audit.
- Evidence reports in `docs/evidence/`.
- Backend: 85 tests. Frontend: 13 tests (Vitest).

## 0.1.0
- Initial commit `7afe463`: interpreter, runtime, library, I/O lab, validator, benchmarks, SQLite store, FastAPI, React dashboard.
