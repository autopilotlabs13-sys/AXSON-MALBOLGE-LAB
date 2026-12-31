# Installation

Tested on macOS 26 (arm64) with Python 3.15.2 and Node 26. Other platforms are not tested.

## Backend and tests

```bash
cd axson-malbolge-lab
python3 -m venv .venv
.venv/bin/pip install -e ".[test,web]"
.venv/bin/python -m pytest -q
```

## Dashboard

```bash
cd web
npm install
npm run build          # typechecks and writes web/dist
```

## Run

```bash
cd axson-malbolge-lab
PYTHONPATH=src .venv/bin/uvicorn malbolge_lab.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/. The SQLite database is created at `data/lab.sqlite3`
(override with `MALBOLGE_LAB_DB`). Bind to `127.0.0.1` only: the service has no authentication.

For development with hot reload, run `npm run dev` in `web/` (proxies `/api` to port 8000).
