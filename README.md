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
| Automated tests | 67 passing (see TESTING.md) |
| Authentication, multi-user, user program uploads | Not implemented |
| Memory limits on macOS | Not enforced (see SECURITY.md) |

## Quick start

See [INSTALLATION.md](INSTALLATION.md). In short:

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[test,web]"
.venv/bin/python -m pytest -q
(cd web && npm install && npm run build)
PYTHONPATH=src .venv/bin/uvicorn malbolge_lab.api:app --host 127.0.0.1 --port 8000
```

## Documents

- [INSTALLATION.md](INSTALLATION.md), [USER_GUIDE.md](USER_GUIDE.md)
- [ARCHITECTURE.md](ARCHITECTURE.md), [MALBOLGE_LANGUAGE_NOTES.md](MALBOLGE_LANGUAGE_NOTES.md)
- [SECURITY.md](SECURITY.md), [TESTING.md](TESTING.md), [BENCHMARKS.md](BENCHMARKS.md)
- [CHANGELOG.md](CHANGELOG.md), [LICENSE](LICENSE)

Not written yet: an evidence report per implementation phase.
