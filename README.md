# AXSON MALBOLGE LAB

<p align="center">
  <img src="docs/assets/logo.webp" alt="AXSON MALBOLGE LAB logo" width="360" />
</p>

**Engineering Intelligence Through the World's Most Unconventional Programming Language.**

Malbolge, created by Ben Olmstead in 1998, is widely regarded as one of the most
difficult programming languages ever designed. Its instructions are encrypted
after every step, and its memory is filled with the output of a non-trivial
function, so programs are very hard to write by hand.

This project treats Malbolge as a research subject rather than a joke. It
provides a faithful interpreter checked against the original C source, an
isolated runtime with timeouts and limits, a program library of published
Malbolge programs, input/output and validation tools, a benchmark laboratory
with JSON/CSV export, experiment records, and a React dashboard served by
FastAPI.

It is useful for studying how a language with an unusual execution model
behaves, for testing interpreters against a reference, and for teaching how
sandboxed execution of untrusted code can be built. It is a research tool for
a single user on a local machine, not a production service.

## Screenshots

The dashboard runs locally on `127.0.0.1` (see [Quick start](#quick-start)). The
screenshots below were captured from the build in this repository.

| Overview | Program library |
| --- | --- |
| ![Overview](docs/screenshots/01-overview.png) | ![Program library](docs/screenshots/02-program-library.png) |
| **Execution console** | **Validation** |
| ![Execution console](docs/screenshots/03-execution-console.png) | ![Validation](docs/screenshots/04-validation.png) |
| **Benchmarks** | **Experiments** |
| ![Benchmarks](docs/screenshots/05-benchmarks.png) | ![Experiments](docs/screenshots/06-experiments.png) |

## Status

| Area | Status |
| --- | --- |
| Interpreter core (`malbolge_lab.core`) | Implemented, tested |
| Isolated runtime, timeouts, limits (`runtime`, `worker`) | Implemented, tested |
| Program library (`library`) | Implemented, tested (2 programs) |
| I/O lab and validator (`lab`) | Implemented, tested |
| Benchmark lab with JSON/CSV export (`benchmark`) | Implemented, tested |
| SQLite experiment and benchmark store (`store`) | Implemented, tested |
| FastAPI service (`api`) | Implemented, tested |
| React + TypeScript dashboard (`web/`) | Implemented, typechecked, built, checked in a browser |
| Automated tests | 85 backend + 13 dashboard passing (see TESTING.md) |
| Authentication, multi-user, user program uploads, OS-level sandbox | Not implemented |
| Differential check against the original C interpreter | Done for the listed programs and 400 fuzzed programs; see docs/evidence |
| Memory limit | Watchdog polling resident memory (not a hard limit); see SECURITY.md |

## Quick start

See [INSTALLATION.md](INSTALLATION.md). In short:

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[test,web]"
.venv/bin/python -m pytest -q
(cd web && npm install && npm test && npm run build)
.venv/bin/python -m malbolge_lab.serve   # 127.0.0.1:8000 only
```

## Documents

- [INSTALLATION.md](INSTALLATION.md), [USER_GUIDE.md](USER_GUIDE.md)
- [ARCHITECTURE.md](ARCHITECTURE.md), [MALBOLGE_LANGUAGE_NOTES.md](MALBOLGE_LANGUAGE_NOTES.md)
- [SECURITY.md](SECURITY.md), [TESTING.md](TESTING.md), [BENCHMARKS.md](BENCHMARKS.md)
- [docs/evidence/](docs/evidence/README.md): phase evidence reports
- [CHANGELOG.md](CHANGELOG.md), [LICENSE](LICENSE) (MIT)

