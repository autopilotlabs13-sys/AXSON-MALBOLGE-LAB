# AXSON MALBOLGE LAB

Engineering research tooling for **Malbolge**, the esoteric language designed to
be almost impossible to program. The lab provides a Malbolge interpreter, an
isolated runtime with timeouts and limits, a program library with genuine `.mb`
sources, an I/O and validation harness, a benchmark laboratory with JSON/CSV
export, experiment records, and a React dashboard served by FastAPI.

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

