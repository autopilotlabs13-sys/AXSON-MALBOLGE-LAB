# Benchmarks

## What is measured

Each benchmark runs one library test case `repeats` times (after `warmup` unrecorded runs) through the isolated runtime. Each repeat is stored as a sample with:

- `wall_time_s`: parent-measured wall-clock time around the child process. Includes Python start-up, so it is an end-to-end figure.
- `cpu_time_s`: user and system CPU time of the child, from `getrusage`. `null` where unavailable (Windows).
- `steps`: executed Malbolge instructions. Deterministic for a given program and input.
- `status`, `passed`, `exit_code`, `error`.
- `peak_rss_kb` and `memory_limit_mb` on individual runs (see the runtime notes in SECURITY.md).

The summary gives the minimum, median, mean and sample standard deviation of wall time, the median CPU time, and the step count if it is identical across samples. Standard deviation is `null` with fewer than two samples. Nothing is estimated.

The record also stores the machine: Python version and implementation, platform, machine, processor (if reported), CPU count and the 1-minute load average.

## Reproducibility and comparison

- Deterministic fields (status, pass, steps, exit code, error) are reproducible and were checked to repeat across runs (Phase 4 evidence).
- Timings vary with load and are **not** reproducible in the strict sense. Compare runs only on the same host, with similar background load. The load average is recorded at the time of the run.
- Benchmarks run one at a time by design, so a benchmark never competes with another benchmark in the same server.
- Results from one machine are not comparable with another machine.

## Export

- JSON: `GET /api/benchmarks/{id}/export?fmt=json` (the full record)
- CSV: `GET /api/benchmarks/{id}/export?fmt=csv` (one row per sample)

## Recorded results

No performance numbers are published in this repository. Records are created by running the tool on your own machine.
