# Benchmarks

## What is measured

Each benchmark runs one library test case `repeats` times (after `warmup`
unrecorded runs) through the isolated runtime. Every repeat is stored as a
sample with:

- `wall_time_s`: parent-measured wall-clock time around the child process (includes Python startup, so it is an end-to-end figure).
- `cpu_time_s`: user + system CPU time of the child, from `getrusage`. `null` where unavailable (Windows).
- `steps`: executed Malbolge instructions. Deterministic for a given program and input.
- `status`, `passed`, `exit_code`, `error`.

The summary reports min, median, mean and sample standard deviation of wall
time, median CPU time, and the step count if it is identical across samples.
Standard deviation is `null` with fewer than two samples. Nothing is estimated.

The record also stores the machine: Python version and implementation, platform
string, machine, processor (if reported), CPU count and the 1-minute load average.

## Reproducibility notes

- Use the same `repeats`, `warmup`, `timeout_s` and case to compare runs. The
  config is stored with each record.
- Wall time depends on machine load. The record captures load at the time of
  the run only; close other heavy work before measuring.
- Results from a MacBook are not comparable with other machines. Compare runs
  on the same host.

## Export

- JSON: `GET /api/benchmarks/{id}/export?fmt=json` (full record)
- CSV: `GET /api/benchmarks/{id}/export?fmt=csv` (one row per sample)

## Recorded results

No published numbers are included in this repository. Benchmark records are
created by running the tool on your own machine.
