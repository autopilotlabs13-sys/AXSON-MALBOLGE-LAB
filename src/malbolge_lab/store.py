"""SQLite persistence for validation runs, benchmarks and experiment records.

Each benchmark is stored as its full JSON document plus indexed columns for
listing. Experiment records are free-text research notes that reference a
program and optionally a benchmark. The store never runs programs itself.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from malbolge_lab.benchmark import BenchmarkRecord

SCHEMA = """
CREATE TABLE IF NOT EXISTS benchmarks (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    program_id TEXT NOT NULL,
    case_name TEXT NOT NULL,
    all_passed INTEGER NOT NULL,
    wall_median_s REAL,
    document TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    title TEXT NOT NULL,
    program_id TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    observations TEXT NOT NULL,
    benchmark_id TEXT REFERENCES benchmarks(id)
);
"""


class Store:
    BUSY_TIMEOUT_S = 10.0

    def __init__(self, path: Path | str) -> None:
        self.path = str(path)
        # timeout: wait for locks held by other connections instead of failing at once.
        self._conn = sqlite3.connect(self.path, timeout=self.BUSY_TIMEOUT_S, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")  # readers do not block the writer
        self._conn.executescript(SCHEMA)

    def integrity_check(self) -> str:
        return str(self._conn.execute("PRAGMA integrity_check").fetchone()[0])

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def save_benchmark(self, record: BenchmarkRecord) -> None:
        """Insert one complete benchmark record in a single transaction."""
        self._conn.execute(
            "INSERT INTO benchmarks (id, created_at, program_id, case_name, all_passed, wall_median_s, document)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                record.id,
                record.created_at,
                record.config["program_id"],
                record.config["case_name"],
                int(record.summary.all_passed),
                record.summary.wall_median_s,
                json.dumps(record.to_dict(), sort_keys=True),
            ),
        )

    def list_benchmarks(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, created_at, program_id, case_name, all_passed, wall_median_s"
            " FROM benchmarks ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (max(1, min(limit, 500)),),
        ).fetchall()
        return [
            {**dict(r), "all_passed": bool(r["all_passed"])} for r in rows
        ]

    def get_benchmark(self, benchmark_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT document FROM benchmarks WHERE id = ?", (benchmark_id,)).fetchone()
        return json.loads(row["document"]) if row else None

    def add_experiment(
        self,
        *,
        title: str,
        program_id: str,
        hypothesis: str,
        observations: str,
        benchmark_id: str | None = None,
    ) -> int:
        if not title.strip():
            raise ValueError("title is required")
        if benchmark_id is not None and self.get_benchmark(benchmark_id) is None:
            raise ValueError(f"unknown benchmark id {benchmark_id!r}")
        cur = self._conn.execute(
            "INSERT INTO experiments (created_at, title, program_id, hypothesis, observations, benchmark_id)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                title.strip(),
                program_id,
                hypothesis.strip(),
                observations.strip(),
                benchmark_id,
            ),
        )
        return int(cur.lastrowid or 0)

    def list_experiments(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM experiments ORDER BY id DESC LIMIT ?", (max(1, min(limit, 500)),)
        ).fetchall()
        return [dict(r) for r in rows]
