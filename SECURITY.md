# Security

## Threat model

Malbolge programs and HTTP requests are untrusted. The interpreter performs no
I/O beyond explicit stdin bytes. Execution is isolated by `runtime.run_isolated`.
The API is for a single user on the local machine.

## Controls (status is stated per control; see docs/evidence for the evidence)

| Control | Status |
|---|---|
| Child process per run, own process group, minimal environment, temporary working directory removed afterwards | Verified |
| Wall-clock timeout; the whole process group is killed on expiry | Verified (tests) |
| Deterministic instruction budget and output cap, enforced in the worker | Verified (tests) |
| Resident memory limit, enforced by the parent polling `ps` every 100 ms; default 512 MiB; reports `memory_limit` | Verified enforcement path (test with a 1 MiB limit). **A watchdog, not a hard kernel limit.** |
| CPU-time limit (`RLIMIT_CPU` = timeout + 2 s, applied in the worker) | Settable on macOS (probed). A backstop only: for a CPU-bound program the wall-clock timeout fires first. **End-to-end enforcement not tested.** |
| Source ≤ 64 KiB, stdin ≤ 1 MiB, rejected before any process starts | Verified |
| Source validation identical to the original's rule for printable characters | Verified (exhaustive, Phase 1) |
| No shell: every subprocess is started from an argument list | Verified (source sweep) |
| No `eval`, `exec`, pickle, YAML loading, CORS | Verified (source sweep) |
| Library ids and file names validated by pattern; reads only inside the library directory | Verified (tests) |
| API bound to 127.0.0.1 (`python -m malbolge_lab.serve` refuses other hosts) | Verified (launcher refusal; socket listen check) |
| Host header allowlist (`127.0.0.1`, `localhost`, `[::1]`) against DNS rebinding | Verified (test; live probe returned 400 for `evil.example`) |
| POST/PUT/PATCH/DELETE require `application/json` (415 otherwise) | Verified (tests) |
| At most 4 concurrent isolated runs; a request waits 30 s, then 503 | Implemented. **503 path not tested.** |
| One benchmark at a time (lock, 2-minute wait) | Verified (overlap test; mutation check) |
| Benchmark records written only when complete | Verified (crash test) |
| Authentication and authorisation | **Not implemented.** The service must stay on loopback. |
| OS-level sandbox (seccomp, sandbox-exec, container) | **Not implemented.** |

## Platform notes (macOS)

- `RLIMIT_AS`, `RLIMIT_DATA` and `RLIMIT_RSS` cannot be set on this platform
  (Python raises `ValueError: current limit exceeds maximum limit`). That is
  why memory is limited by polling instead. The earlier version silently
  ignored the failure; the current runtime reports `memory_limit` when it kills
  a process, and `peak_rss_kb` is recorded for every run.
- `RLIMIT_CPU` can be set on macOS.
- Windows has no `resource` module: CPU limits are not applied there.

## Running the API

```bash
.venv/bin/python -m malbolge_lab.serve            # 127.0.0.1:8000 only
```

Do not put the service behind a proxy or bind it to a network interface. Doing
so would expose an unauthenticated API. An authenticated deployment would need
its own design and review.

## Data

Benchmarks and experiment notes are in `data/lab.sqlite3` (git-ignored). The
database runs in WAL mode with a 10-second busy timeout.

## Known residual risks
- A bug in the interpreter would not be contained at OS level.
- The memory watchdog can miss a short spike between polls.
- Concurrency across several server processes sharing one database is untested.
