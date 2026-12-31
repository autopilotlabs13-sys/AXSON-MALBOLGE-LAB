# Security

## Threat model

Malbolge programs and HTTP requests are untrusted input. The interpreter does no
I/O beyond explicit stdin bytes. Program execution is isolated by
`runtime.run_isolated`.

## Controls in place

- Each run is a new child process started from an argument list (`shell=False`), with a minimal environment and a fresh temporary working directory removed afterwards.
- Wall-clock timeout enforced by the parent; the child is killed on expiry.
- Deterministic step budget and output cap enforced in the child.
- Source capped at 64 KiB and stdin at 1 MiB, rejected before any process starts.
- Source validation rejects non-graphic and non-instruction characters before execution.
- Library ids and file names validated by pattern; sources read only from the library directory (path traversal tested).
- API: request bodies and timeouts bounded by Pydantic models; benchmark repeats and warm-ups bounded; SPA fallback only serves files that resolve inside `web/dist` (checked with encoded traversal attempts); unknown `/api/` paths return JSON 404.
- Experiment and benchmark ids are validated by lookup; unknown references are rejected.

## Platform limits (honest)

- **Memory**: `RLIMIT_AS` is applied on POSIX where the OS honours it. macOS largely ignores it, so memory is not strictly bounded on the development machine. Use a container or VM for hostile input.
- **Filesystem and network**: the worker is not sandboxed at the OS level. The current interpreter does not open files or sockets.
- **CPU**: only the wall-clock timeout is enforced; no CPU quota.
- **Windows**: `resource` is unavailable; memory limits and CPU metrics are not applied and are reported as unavailable.
- **Threads**: `preexec_fn` is not thread-safe. The API does not serialise concurrent runs.

## API exposure

- **No authentication, no authorisation, no rate limiting, no CORS policy.** The documented command binds to `127.0.0.1`. Do not expose the service to a network without adding these controls.
- The dashboard is served from the same origin, so no cross-origin access is enabled.
- Stored data (benchmarks, experiments) is in a local SQLite file, `data/lab.sqlite3`, which is git-ignored.
