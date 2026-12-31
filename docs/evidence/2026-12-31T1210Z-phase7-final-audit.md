# Phase 7 — Final acceptance audit

Timestamp: 2026-12-31T12:10Z (checks re-run at the end of the session)

## Commands executed (final run)
```
.venv/bin/python -m pytest -p no:cacheprovider -q        # 85 passed
cd web && npm test                                        # 13 passed
cd web && npm run build                                   # tsc --noEmit + vite build: ok
research/audit/run_audit.sh                               # exit 0; 0 disagreements
.venv/bin/python -m malbolge_lab.serve --host 0.0.0.0     # refused, exit 2
```

## Acceptance against the Phase 2 prompt

| Area | Verdict | Basis |
|---|---|---|
| Interpreter correctness | **Verified** for the audited behaviour | Phase 1 table audit; Phase 2 differential runs; Hello World and cat per spec |
| Security controls | **Partly verified.** Memory limit is a watchdog; CPU limit untested end-to-end; no OS sandbox | Phase 3 table |
| API behaviour | **Verified** for listed routes, host check, JSON-only, bounded inputs | 17 API tests; live probes |
| Frontend behaviour | **Verified** against a mocked API | 13 Vitest tests; build |
| Benchmark consistency | **Verified** for deterministic fields; timings not reproducible by design | Phase 4 reproducibility test; benchmark tests |
| Database integrity | **Verified** under 8×25 concurrent inserts and after mixed writes | `integrity_check = ok`; concurrency tests |
| Documentation accuracy | **Checked by hand** against the test output above | This audit; docs updated |

## Defects found during this phase (all fixed, each with a test or a probe)
1. Original-reference loader rejected non-graphic bytes; `copy.mal` could not run. (Phase 1)
2. Text sources corrupted in the isolated runtime (UTF-8 then latin-1). (Phase 2)
3. Memory limit silently not applied on macOS. (Phase 3)
4. DNS-rebinding exposure: foreign Host header accepted. (Phase 3)
5. Unbounded concurrent child processes and unbounded simultaneous benchmarks. (Phase 3–4)
6. Launcher could bind to any interface. (Phase 3)
7. SQLite not configured for concurrent use (no WAL, no busy timeout, foreign keys off). (Phase 4)

Harness defects found and corrected along the way (not product defects): table parser boundary; fuzzer generator; mock route matching; mutation check that patched `threading.Lock` globally.

## Not verified (must be stated, not claimed)
- End-to-end enforcement of the CPU-time limit.
- HTTP 503 responses for run-slot and benchmark-lock waits.
- Multi-process SQLite access.
- Real-browser end-to-end and accessibility.
- Behaviour of the original on invalid fetch (it never terminates).
- The official lscheffer.com distribution of the original was not obtained; provenance is from two consistent mirrors.
- Platforms other than macOS arm64.

## Experimental (not claims of correctness)
- The memory watchdog's behaviour under very short allocation spikes.

## Known limitations (carried into SECURITY.md and MALBOLGE_LANGUAGE_NOTES.md)
- No authentication. Loopback only.
- No OS-level sandbox.
- Undefined-behaviour cases of the original (self-written out-of-range values; programs under two characters) are handled by documented choices, not by the original's behaviour.
- The frontend does not validate response shapes; a malformed response throws during render.

## Remaining work
1. Commit the changes (nothing committed in this phase; see the hand-off message).
2. Add the untested checks listed above.
3. Obtain the official distribution of the original if it becomes available.
4. Add an authenticated design before any non-loopback use (out of scope here).

## Repository state
Changes are in the working tree on `main` above commit `7afe463`. No push, no remote changes, no release.
