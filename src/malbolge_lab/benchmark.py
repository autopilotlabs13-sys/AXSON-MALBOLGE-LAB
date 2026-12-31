"""Benchmark laboratory.

Runs one library test case several times through the isolated runtime,
records every measurement, summarises them, and exports JSON and CSV.
Only measured values are reported. A metric the platform cannot provide is
``None``, and summary statistics are ``None`` when there are too few samples.
Nothing here estimates or fabricates a number.
"""

from __future__ import annotations

import csv
import io
import json
import os
import platform
import statistics
import sys
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

from malbolge_lab.library import ProgramLibrary
from malbolge_lab.lab import judge
from malbolge_lab.runtime import run_isolated

MAX_REPEATS = 100
MAX_WARMUP = 10


@dataclass(frozen=True)
class BenchmarkConfig:
    program_id: str
    case_name: str
    repeats: int = 5
    warmup: int = 1
    timeout_s: float = 10.0


@dataclass(frozen=True)
class Sample:
    index: int
    status: str
    passed: bool
    wall_time_s: float
    cpu_time_s: float | None
    steps: int | None
    exit_code: int | None
    error: str | None


@dataclass(frozen=True)
class Summary:
    samples: int
    all_passed: bool
    wall_min_s: float | None
    wall_median_s: float | None
    wall_mean_s: float | None
    wall_stdev_s: float | None
    cpu_median_s: float | None
    steps: int | None


@dataclass(frozen=True)
class BenchmarkRecord:
    id: str
    created_at: str
    config: dict[str, Any]
    environment: dict[str, Any]
    samples: list[Sample]
    summary: Summary
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def capture_environment() -> dict[str, Any]:
    """Describe the machine. Missing fields are None, never guessed."""
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "executable": os.path.basename(sys.executable),
        "platform": platform.platform(),
        "machine": platform.machine() or None,
        "processor": platform.processor() or None,
        "cpu_count": os.cpu_count(),
        "load_average_1m": os.getloadavg()[0] if hasattr(os, "getloadavg") else None,
    }


def _median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def summarise(samples: list[Sample]) -> Summary:
    walls = [s.wall_time_s for s in samples]
    cpus = [s.cpu_time_s for s in samples if s.cpu_time_s is not None]
    steps = {s.steps for s in samples}
    return Summary(
        samples=len(samples),
        all_passed=bool(samples) and all(s.passed for s in samples),
        wall_min_s=min(walls) if walls else None,
        wall_median_s=_median(walls),
        wall_mean_s=statistics.fmean(walls) if walls else None,
        wall_stdev_s=statistics.stdev(walls) if len(walls) >= 2 else None,
        cpu_median_s=_median(cpus),
        steps=steps.pop() if len(steps) == 1 else None,
    )


def run_benchmark(library: ProgramLibrary, config: BenchmarkConfig) -> BenchmarkRecord:
    """Execute a benchmark. Warm-up runs are executed but not recorded."""
    if not 1 <= config.repeats <= MAX_REPEATS:
        raise ValueError(f"repeats must be between 1 and {MAX_REPEATS}")
    if not 0 <= config.warmup <= MAX_WARMUP:
        raise ValueError(f"warmup must be between 0 and {MAX_WARMUP}")
    entry = library.entry(config.program_id)
    case = next((c for c in entry.cases if c.name == config.case_name), None)
    if case is None:
        raise ValueError(f"program {config.program_id!r} has no case {config.case_name!r}")

    source = library.source(config.program_id)
    stdin = case.stdin_text.encode("utf-8")

    def once() -> Any:
        return run_isolated(source, stdin, timeout_s=config.timeout_s, max_steps=case.max_steps)

    for _ in range(config.warmup):
        once()

    samples: list[Sample] = []
    notes: list[str] = []
    for i in range(config.repeats):
        outcome = once()
        report = judge(case, outcome)
        samples.append(
            Sample(
                index=i,
                status=outcome.status,
                passed=report.passed,
                wall_time_s=outcome.wall_time_s,
                cpu_time_s=outcome.cpu_time_s,
                steps=outcome.steps,
                exit_code=outcome.exit_code,
                error=outcome.error,
            )
        )
    if not all(s.passed for s in samples):
        notes.append("at least one repeat did not match its expected result; timings are still recorded")
    if any(s.cpu_time_s is None for s in samples):
        notes.append("CPU time unavailable on this platform for some samples")

    return BenchmarkRecord(
        id=str(uuid.uuid4()),
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        config={
            "program_id": config.program_id,
            "case_name": config.case_name,
            "repeats": config.repeats,
            "warmup": config.warmup,
            "timeout_s": config.timeout_s,
            "max_steps": case.max_steps,
        },
        environment=capture_environment(),
        samples=samples,
        summary=summarise(samples),
        notes=notes,
    )


CSV_FIELDS = [
    "benchmark_id", "program_id", "case_name", "sample_index", "status", "passed",
    "wall_time_s", "cpu_time_s", "steps", "exit_code", "error",
]


def to_json(record: BenchmarkRecord) -> str:
    return json.dumps(record.to_dict(), indent=2, sort_keys=True)


def to_csv(record: BenchmarkRecord) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for s in record.samples:
        writer.writerow({
            "benchmark_id": record.id,
            "program_id": record.config["program_id"],
            "case_name": record.config["case_name"],
            "sample_index": s.index,
            "status": s.status,
            "passed": s.passed,
            "wall_time_s": s.wall_time_s,
            "cpu_time_s": "" if s.cpu_time_s is None else s.cpu_time_s,
            "steps": "" if s.steps is None else s.steps,
            "exit_code": "" if s.exit_code is None else s.exit_code,
            "error": s.error or "",
        })
    return buf.getvalue()
