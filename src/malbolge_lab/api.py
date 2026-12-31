"""FastAPI service for the research dashboard.

Run locally with::

    .venv/bin/uvicorn malbolge_lab.api:app --host 127.0.0.1 --port 8000

The service binds to loopback by default in the documented command. It has no
authentication, so do not expose it to a network (see SECURITY.md).
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from malbolge_lab import __version__, benchmark, lab
from malbolge_lab.library import LibraryError, ProgramLibrary
from malbolge_lab.runtime import MAX_SOURCE_BYTES, MAX_STDIN_BYTES, run_isolated
from malbolge_lab.store import Store

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = Path(os.environ.get("MALBOLGE_LAB_DB", PROJECT_ROOT / "data" / "lab.sqlite3"))
DIST_DIR = PROJECT_ROOT / "web" / "dist"

MAX_API_TIMEOUT_S = 30.0
MAX_API_STEPS = 10_000_000
MAX_CONCURRENT_RUNS = 4          # isolated child processes running at once
RUN_SLOT_WAIT_S = 30.0           # how long a request waits for a free slot
LOOPBACK_HOSTS = ["127.0.0.1", "localhost", "[::1]"]
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]"]  # Host header allowlist (DNS-rebinding defence)


class RunRequest(BaseModel):
    source: str | None = Field(default=None, max_length=MAX_SOURCE_BYTES)
    program_id: str | None = None
    stdin_text: str = Field(default="", max_length=MAX_STDIN_BYTES)
    timeout_s: float = Field(default=5.0, gt=0, le=MAX_API_TIMEOUT_S)
    max_steps: int = Field(default=5_000_000, gt=0, le=MAX_API_STEPS)


class BenchmarkRequest(BaseModel):
    program_id: str
    case_name: str
    repeats: int = Field(default=5, ge=1, le=benchmark.MAX_REPEATS)
    warmup: int = Field(default=1, ge=0, le=benchmark.MAX_WARMUP)
    timeout_s: float = Field(default=10.0, gt=0, le=MAX_API_TIMEOUT_S)


class ExperimentRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    program_id: str
    hypothesis: str = Field(default="", max_length=4000)
    observations: str = Field(default="", max_length=8000)
    benchmark_id: str | None = None


def create_app(library: ProgramLibrary | None = None, db_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="AXSON MALBOLGE LAB", version=__version__)
    lib = library or ProgramLibrary()
    db = db_path or DB_PATH
    db.parent.mkdir(parents=True, exist_ok=True)
    # Create the schema once at startup so later requests only open connections.
    Store(db).close()

    run_slots = threading.BoundedSemaphore(MAX_CONCURRENT_RUNS)
    benchmark_lock = threading.Lock()  # one benchmark at a time keeps timings comparable

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

    @app.middleware("http")
    async def require_json_body(request: Request, call_next: Any) -> Response:
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
            if ctype != "application/json":
                return JSONResponse({"detail": "Content-Type must be application/json"}, status_code=415)
        return await call_next(request)

    def store() -> Store:
        return Store(db)

    def acquire_run_slot() -> None:
        if not run_slots.acquire(timeout=RUN_SLOT_WAIT_S):
            raise HTTPException(status_code=503, detail="too many concurrent runs; try again")

    def program_or_404(pid: str) -> None:
        try:
            lib.entry(pid)
        except LibraryError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__}

    @app.get("/api/programs")
    def list_programs() -> list[dict[str, Any]]:
        return [
            {"id": pid, "title": lib.entry(pid).title, "cases": [c.name for c in lib.entry(pid).cases]}
            for pid in lib.ids()
        ]

    @app.get("/api/programs/{pid}")
    def get_program(pid: str) -> dict[str, Any]:
        program_or_404(pid)
        return lib.describe(pid)

    @app.post("/api/run")
    def run_program(req: RunRequest) -> dict[str, Any]:
        if (req.source is None) == (req.program_id is None):
            raise HTTPException(status_code=422, detail="provide exactly one of source or program_id")
        if req.program_id is not None:
            program_or_404(req.program_id)
            source = lib.source(req.program_id)
        else:
            source = req.source or ""
        acquire_run_slot()
        try:
            outcome = run_isolated(
                source,
                req.stdin_text.encode("utf-8"),
                timeout_s=req.timeout_s,
                max_steps=req.max_steps,
            )
        finally:
            run_slots.release()
        return outcome.to_dict()

    @app.post("/api/programs/{pid}/validate")
    def validate_program(pid: str, timeout_s: float = Query(default=5.0, gt=0, le=MAX_API_TIMEOUT_S)) -> dict[str, Any]:
        program_or_404(pid)
        acquire_run_slot()
        try:
            reports = lab.run_program(lib, pid, timeout_s=timeout_s)
        finally:
            run_slots.release()
        return {
            "program_id": pid,
            "passed": all(r.passed for r in reports),
            "reports": [r.to_dict() for r in reports],
        }

    @app.post("/api/benchmarks", status_code=201)
    def create_benchmark(req: BenchmarkRequest) -> dict[str, Any]:
        program_or_404(req.program_id)
        if not benchmark_lock.acquire(timeout=RUN_SLOT_WAIT_S * 4):
            raise HTTPException(status_code=503, detail="another benchmark is running; try again")
        try:
            record = benchmark.run_benchmark(
                lib,
                benchmark.BenchmarkConfig(
                    program_id=req.program_id,
                    case_name=req.case_name,
                    repeats=req.repeats,
                    warmup=req.warmup,
                    timeout_s=req.timeout_s,
                ),
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        finally:
            benchmark_lock.release()
        with store() as s:
            s.save_benchmark(record)
        return record.to_dict()

    @app.get("/api/benchmarks")
    def list_benchmarks(limit: int = Query(default=50, ge=1, le=500)) -> list[dict[str, Any]]:
        with store() as s:
            return s.list_benchmarks(limit)

    def _benchmark_or_404(bid: str) -> dict[str, Any]:
        with store() as s:
            doc = s.get_benchmark(bid)
        if doc is None:
            raise HTTPException(status_code=404, detail="unknown benchmark id")
        return doc

    @app.get("/api/benchmarks/{bid}")
    def get_benchmark(bid: str) -> dict[str, Any]:
        return _benchmark_or_404(bid)

    @app.get("/api/benchmarks/{bid}/export", response_class=PlainTextResponse)
    def export_benchmark(bid: str, fmt: Literal["json", "csv"] = "json") -> PlainTextResponse:
        doc = _benchmark_or_404(bid)
        record = _record_from_doc(doc)
        if fmt == "csv":
            return PlainTextResponse(
                benchmark.to_csv(record),
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="benchmark-{bid}.csv"'},
            )
        return PlainTextResponse(
            benchmark.to_json(record),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="benchmark-{bid}.json"'},
        )

    @app.get("/api/experiments")
    def list_experiments(limit: int = Query(default=100, ge=1, le=500)) -> list[dict[str, Any]]:
        with store() as s:
            return s.list_experiments(limit)

    @app.post("/api/experiments", status_code=201)
    def create_experiment(req: ExperimentRequest) -> dict[str, Any]:
        program_or_404(req.program_id)
        with store() as s:
            try:
                eid = s.add_experiment(
                    title=req.title,
                    program_id=req.program_id,
                    hypothesis=req.hypothesis,
                    observations=req.observations,
                    benchmark_id=req.benchmark_id,
                )
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"id": eid}

    if DIST_DIR.is_dir():
        assets = DIST_DIR / "assets"
        if assets.is_dir():
            app.mount("/assets", StaticFiles(directory=assets), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            if path == "api" or path.startswith("api/"):
                raise HTTPException(status_code=404, detail="unknown API route")
            candidate = (DIST_DIR / path).resolve()
            if path and candidate.is_file() and DIST_DIR.resolve() in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(DIST_DIR / "index.html")

    return app


def _record_from_doc(doc: dict[str, Any]) -> benchmark.BenchmarkRecord:
    return benchmark.BenchmarkRecord(
        id=doc["id"],
        created_at=doc["created_at"],
        config=doc["config"],
        environment=doc["environment"],
        samples=[benchmark.Sample(**s) for s in doc["samples"]],
        summary=benchmark.Summary(**doc["summary"]),
        notes=doc.get("notes", []),
    )


app = create_app()
