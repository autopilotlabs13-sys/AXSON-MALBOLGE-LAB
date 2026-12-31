# Changelog

## 0.1.0 (unreleased)

- Malbolge interpreter core following the public specification. The crazy-operation table matches Wikipedia's worked example. Operand order of the crazy opcode is confirmed by running the cat and Hello World programs.
- Isolated runtime: child process, wall-clock timeout, step and output limits, minimal environment, metrics reported as `None` when unavailable.
- Program library with two genuine programs (`hello_cooke.mb`, `cat.mb`) and validated metadata.
- I/O laboratory, validator and structured reports.
- Benchmark laboratory: repeats, warm-up, environment capture, summary statistics, JSON and CSV export.
- SQLite store for benchmarks and experiment records.
- FastAPI service, serving the dashboard from the same origin.
- React + TypeScript dashboard with six sections.
- 67 pytest tests.
- Documentation: README, INSTALLATION, USER_GUIDE, ARCHITECTURE, MALBOLGE_LANGUAGE_NOTES, SECURITY, TESTING, BENCHMARKS, CHANGELOG.
