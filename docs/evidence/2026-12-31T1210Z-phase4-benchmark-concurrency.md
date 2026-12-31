# Phase 4 — Benchmark concurrency and database integrity

Timestamp: 2026-12-31T12:10Z

## Objective
Serialise benchmarks safely, configure SQLite for concurrent use, test duplicate handling, failure recovery and reproducibility.

## Source files inspected
`src/malbolge_lab/api.py`, `store.py`, `benchmark.py`, `tests/test_concurrency.py`.

## Design decisions (documented policy)
- **Benchmarks run one at a time** per server process, using a lock with a 2-minute wait. Timings from overlapping benchmarks would be unreliable.
- **Experiment records are append-only.** Identical submissions are stored as separate records with unique ids. Research notes may legitimately repeat; deduplicating would silently drop data.
- **Benchmark records are written only after all samples complete**, in one insert. A crash mid-run leaves nothing partial behind.
- SQLite: WAL journal mode (readers do not block the writer), busy timeout of 10 s, foreign keys on, autocommit single-statement writes.

## Commands executed
```
pytest tests/test_concurrency.py                       # 7 passed
mutation: copy of src with benchmark_lock replaced by a no-op lock
pytest -k overlap                                      # 1 failed: "benchmarks overlapped"
```

## Changes made
- `api.py`: benchmark lock; run slots (4) and wait limit for isolated runs.
- `store.py`: `isolation_level=None`, `journal_mode=WAL`, `foreign_keys=ON`, `busy timeout = 10 s`, `integrity_check()` helper. The explicit `commit()` calls were removed because each write is a single autocommitted statement.
- `tests/test_concurrency.py`: new file (7 tests).

## Results (verified)
| Test | Result |
|---|---|
| WAL, foreign keys and busy timeout are set | pass |
| 8 threads × 25 concurrent experiment inserts | 200 rows, 200 unique ids, `integrity_check = ok` |
| Identical experiment submissions | stored as two records with different ids |
| 3 simultaneous `POST /api/benchmarks` | all 201, intervals do not overlap |
| **Mutation**: lock removed | overlap test **fails** (`benchmarks overlapped`), so the test detects the defect |
| Crash on sample 2 of 2 | no benchmark saved; lock released; next request returns 201 |
| Reproducibility: same config twice | identical status, pass, steps, exit code, error per sample; distinct record ids |
| Mixed writes followed by `integrity_check` | `ok`; foreign reference to a missing benchmark rejected |

## Failures and corrections
- The first version of the mutation check patched `threading.Lock` globally, which broke unrelated internals (`'NoLock' object has no attribute 'locked'`). It was replaced with a mutant copy of the source tree that changes only the lock line. The reported result above is from the corrected mutant.
- Under the test client, a crashing benchmark re-raises the exception (the client's default). In a real server it becomes an HTTP 500. The test asserts the stored state and lock release, not the HTTP code.

## Limitations (unverified)
- Concurrency was tested with threads inside one process. Multiple server processes sharing one SQLite file were **not** tested.
- The 503 path for a lock wait timeout was not exercised.
- The run-slot limit (4) is implemented but not directly tested (see Phase 3).
- No load test. The benchmark lock makes benchmarks sequential by design, so throughput is not a goal.
- Reproducibility is verified for deterministic fields only. Timings vary by design and are not compared.

## Remaining work
- Test the 503 paths over real HTTP with uvicorn.
- Add a multi-process test if more than one server process is ever supported.
