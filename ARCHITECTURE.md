# Architecture

## Backend (`src/malbolge_lab/`)

- **`core`**: the Malbolge machine (tables, load and validate, run). Pure computation.
- **`worker`**: child-process entry point. Applies the CPU-time limit to itself, reads one JSON request on stdin, runs `core.run`, writes one JSON reply.
- **`runtime`**: the only place programs execute. Starts the worker from an argument list in its own process group, with a minimal environment and a temporary working directory. The parent enforces the wall-clock timeout and polls resident memory every 100 ms with `ps`, killing the group on either limit. No `preexec_fn`, so it is safe from several threads.
- **`library`**: loads `programs/index.json`; validates ids, file names and match modes; reads sources only from inside the library directory.
- **`lab`**: runs test cases through `runtime`, compares output (`exact` or `prefix`), and returns a `ValidationReport`.
- **`benchmark`**: repeats a case, records samples and the environment, summarises, and exports JSON and CSV. Never estimates values.
- **`store`**: SQLite (WAL, 10-second busy timeout, foreign keys on). Benchmarks are stored as full JSON documents plus indexed columns, written in one insert after all samples complete. Experiments are append-only.
- **`api`**: FastAPI routes over the modules above. Enforces a Host allowlist, JSON-only request bodies, at most 4 concurrent isolated runs, and one benchmark at a time. Serves `web/dist` when present; unknown `/api/` paths return a JSON 404.
- **`serve`**: launches the API on 127.0.0.1 only.

## Frontend (`web/`)

React 18 and TypeScript, built with Vite. `src/api.ts` is the only module that calls the server. `src/App.tsx` contains the six sections. `src/App.test.tsx` covers them with a mocked `fetch`.

## Data flow

```
index.json -> ProgramLibrary.source() -> lab / benchmark -> runtime.run_isolated()
          -> subprocess(worker) -> core.run() -> RunOutcome -> judge() -> reports / records
                                                                       -> store (SQLite)
browser -> api.ts -> FastAPI (Host check, JSON check, run slots / benchmark lock) -> modules above
```

## Known structural limits

- `api.app` is created at import and creates `data/lab.sqlite3` if missing. Tests and factories use `create_app()`.
- Each request opens its own SQLite connection.
- Concurrency has been tested with threads in one process only.
