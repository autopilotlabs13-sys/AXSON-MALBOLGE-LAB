# Architecture

## Backend modules (`src/malbolge_lab/`)

- **`core`**: the Malbolge machine (tables, load/validate, run). Pure computation.
- **`worker`**: child-process entry point. JSON in on stdin, JSON out on stdout.
- **`runtime`**: the only place programs execute. Child process from an argument list (no shell), minimal environment, temporary working directory, parent-enforced wall-clock timeout, POSIX address-space limit where honoured.
- **`library`**: loads `programs/index.json`; validates ids, file names, match modes; reads sources only from inside the library directory.
- **`lab`**: runs test cases through `runtime` and validates outputs into `ValidationReport`s.
- **`benchmark`**: repeats a case, records samples and environment, summarises, and exports JSON/CSV. Never estimates values.
- **`store`**: SQLite persistence. Benchmarks are stored as full JSON documents plus indexed columns. Experiments reference a program and optionally a benchmark.
- **`api`**: FastAPI routes over the modules above. Request sizes and timeouts are bounded by Pydantic models. Serves `web/dist` when it exists and returns JSON 404 for unknown `/api/` paths.

## Frontend (`web/`)

React 18 + TypeScript, built with Vite. `src/api.ts` is the only module that
calls the server. `src/App.tsx` contains the six sections. Styling is a single
stylesheet with responsive breakpoints.

## Data flow

```
index.json -> ProgramLibrary.source() -> lab / benchmark -> runtime.run_isolated()
          -> subprocess(worker) -> core.run() -> RunOutcome -> judge() -> reports / records
                                                                      -> store (SQLite)
browser -> api.ts -> FastAPI routes -> the modules above
```

## Known structural limits

- `api.app` is created at import time and creates `data/lab.sqlite3` if missing. Use `create_app()` in tests and factories.
- Each request opens its own SQLite connection. This is simple and correct for a local tool, not tuned for concurrency.
- The runtime uses `preexec_fn` on POSIX, which is not thread-safe. Concurrent benchmark requests may interfere; the API does not serialise them yet.
