# Installation

Verified on macOS 26 (arm64) with Python 3.15.2 and Node 26. Other platforms are not tested.

## Backend and tests

```bash
cd axson-malbolge-lab
python3 -m venv .venv
.venv/bin/pip install -e ".[test,web]"
.venv/bin/python -m pytest -q
```

`web` installs FastAPI, uvicorn and httpx. `test` installs pytest.

## Dashboard

```bash
cd web
npm install
npm test          # Vitest suite (jsdom)
npm run build     # typechecks (including tests) and writes web/dist
```

## Run (loopback only)

```bash
cd axson-malbolge-lab
.venv/bin/python -m malbolge_lab.serve            # http://127.0.0.1:8000/
```

The launcher refuses any host other than 127.0.0.1. The database is created at
`data/lab.sqlite3` (override with `MALBOLGE_LAB_DB`). The service has no
authentication; see SECURITY.md.

For dashboard development with hot reload, run the API as above and `npm run dev` in `web/` (it proxies `/api` to port 8000).

## Reference audit (optional)

`research/audit/run_audit.sh` downloads the original C interpreter and sample programs into a git-ignored folder, verifies their SHA-256 checksums, compiles them with gcc, and runs the differential audit. It needs network access and gcc.
