# Phase 3 — Security hardening

Timestamp: 2026-12-31T12:10Z

## Objective
Audit process isolation, timeouts, step and output limits, memory and CPU limits on macOS, filesystem access, shell use, path traversal, API exposure, and localhost security. Keep the API on 127.0.0.1 and do not expose it without authentication.

## Source files inspected
`src/malbolge_lab/runtime.py`, `worker.py`, `api.py`, `library.py`, `lab.py`, `store.py`, `serve.py`; the whole `src/` tree for shell and file access.

## Commands executed
```
grep -rn "shell=True|os.system|eval(|exec(|pickle|yaml.load" src/   # none
grep -rn "open(|read_text|write_text|Path(" src/                     # fixed or validated paths only
grep -rn "subprocess\.|Popen(" src/                                  # runtime.py and ps helper only
python -m malbolge_lab.serve --host 0.0.0.0                          # refused, exit 2
python -m malbolge_lab.serve --port 8766 &  ; lsof -nP -iTCP:8766 -sTCP:LISTEN
curl -H "host: evil.example" localhost:8766/api/health               # 400
```
Probes that changed the design:
- `resource.setrlimit(RLIMIT_AS, …)` on this Mac: `ValueError: current limit exceeds maximum limit`, even though the hard limit is infinity. `RLIMIT_DATA` and `RLIMIT_RSS` fail the same way. `RLIMIT_CPU` succeeds.
- A 2 GiB allocation succeeded in a process that had attempted a 512 MiB address-space limit (the limit had not applied).

## Findings and changes

| # | Finding | Evidence | Status |
|---|---|---|---|
| 1 | Memory limit silently not applied on macOS. The runtime caught the `ValueError` and continued. | probe above | **Fixed.** Parent now polls the child's RSS every 100 ms with `ps` (argument list, no shell) and kills the process group above the limit. Status `memory_limit`. Peak RSS is reported. |
| 2 | `preexec_fn` used for rlimits, which is not thread-safe (documented by Python). | code review | **Fixed.** Removed. CPU limit (`RLIMIT_CPU`) is applied by the worker to itself. |
| 3 | **DNS rebinding.** `Host: evil.example` was accepted (HTTP 200). A page on a domain that resolves to 127.0.0.1 could read the API. | `TestClient` and live curl | **Fixed.** `TrustedHostMiddleware` allows only `127.0.0.1`, `localhost`, `[::1]` (400 otherwise). |
| 4 | POST bodies with other content types were parsed. A `text/plain` body was rejected with 422, but not by design. | probe | **Fixed.** Non-JSON POST/PUT/PATCH/DELETE return 415. |
| 5 | Unbounded concurrent child processes (a request flood could spawn many). | code review | **Fixed.** At most 4 concurrent isolated runs; a request waits 30 s for a slot, then receives 503. |
| 6 | The launcher could bind to any interface. | code review | **Fixed.** `python -m malbolge_lab.serve` only binds to 127.0.0.1 and refuses any other `--host` (exit 2). |

## Tests added or changed
- `test_api.py`: rebinding Host is rejected (400); loopback Host accepted; POST with `text/plain` → 415; DELETE without JSON → 415.
- `test_runtime.py`: memory monitor kills a process over a 1 MiB limit (status `memory_limit`); `memory_limit_mb=None` disables the monitor; peak RSS is measured; 8 concurrent runs from 4 threads are all correct.
- Existing tests updated: the test client now uses a loopback base URL, and the validate call sends JSON.

## Results (verified)
- Launcher with `--host 0.0.0.0`: refused, exit 2.
- Live server bound to `127.0.0.1:8766` only (`lsof`). Rebinding Host header → 400. Health with loopback Host → 200.
- Source sweep: no `shell=True`, `os.system`, `eval`, `exec`, pickle, or YAML loading. No CORS middleware.
- Path traversal: `/%2e%2e/%2e%2e/pyproject.toml` returns the SPA `index.html`, not the file. Library ids and file names are validated by pattern and tested.

## Controls and their status
| Control | Status | Evidence |
|---|---|---|
| Process isolation (child process, own process group, minimal env, temp cwd) | Verified | runtime tests; `start_new_session=True` |
| Wall-clock timeout (parent kills process group) | Verified | `test_timeout_kills_runaway_program` |
| Step budget (deterministic, in worker) | Verified | `test_step_budget_stops_runaway_program` |
| Output cap (in worker) | Verified | `test_output_cap_stops_runaway_program` |
| Resident memory limit (parent polling) | Verified for enforcement path; **not a hard limit** | `test_memory_monitor_kills_process_over_limit` |
| CPU limit (`RLIMIT_CPU` = timeout + 2 s in worker) | Settable on macOS (probe). For a CPU-bound program the wall-clock timeout fires first, so this is a backstop. **Enforcement not tested end-to-end.** | unverified |
| Source and stdin size limits | Verified | oversized tests |
| Shell injection | None found (no shell; `ps` called with an argument list) | grep |
| Filesystem access | Worker opens no files; library reads only validated paths | grep and tests |
| Path traversal (library, SPA) | Verified | library tests; live probe |
| API exposure (loopback only, Host allowlist, JSON-only, no CORS) | Verified | live listen check; tests |
| Authentication | **Not implemented**, so the service must stay on loopback. | — |
| Concurrency cap (4 run slots, 503 on wait) | Implemented; **503 path not tested** | unverified |

## Limitations
- The memory monitor polls every 100 ms. A process can exceed the limit briefly between polls, and `ps` can miss a short spike. It is a watchdog, not a hard kernel limit.
- Memory limits on macOS therefore rely on polling. On Windows the `resource` module is absent, so CPU limits are not applied; the memory monitor still works via `ps` only where `ps` exists (macOS and Linux).
- The interpreter itself uses fixed memory (59,049 cells), so the realistic risk is low. Output and stdin are capped.
- No OS-level sandbox (seccomp, sandbox-exec, containers) is used. Malbolge programs cannot make system calls through this interpreter, but a bug in the interpreter would not be contained at OS level.
- The rebinding and content-type protections were checked in tests and by live probes on loopback, not against a real browser cross-site attack.

## Remaining work
- Test the 503 slot-exhaustion path and the CPU-limit path end to end.
- Consider OS-level sandboxing (for example, running the worker under `sandbox-exec` on macOS) if the service is ever used with untrusted users.
- Authentication is required before any non-loopback deployment; it is out of scope for this phase.
