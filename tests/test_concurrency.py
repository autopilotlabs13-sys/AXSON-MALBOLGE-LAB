"""Concurrency, SQLite integrity, failure recovery and reproducibility.

Policy under test: experiment records are append-only. Identical submissions
are stored as separate records (research notes may legitimately repeat), and
every insert gets a unique id. Benchmarks run one at a time.
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from malbolge_lab import benchmark, runtime
from malbolge_lab.api import create_app
from malbolge_lab.library import ProgramLibrary
from malbolge_lab.store import Store


def test_store_uses_wal_busy_timeout_and_foreign_keys(tmp_path: Path) -> None:
    with Store(tmp_path / "s.sqlite3") as s:
        mode = s._conn.execute("PRAGMA journal_mode").fetchone()[0]
        fk = s._conn.execute("PRAGMA foreign_keys").fetchone()[0]
        assert mode.lower() == "wal"
        assert fk == 1
        assert Store.BUSY_TIMEOUT_S >= 5


def test_concurrent_experiment_inserts_are_all_kept_with_unique_ids(tmp_path: Path) -> None:
    db = tmp_path / "c.sqlite3"
    Store(db).close()

    def writer(n: int) -> list[int]:
        with Store(db) as s:
            return [s.add_experiment(title=f"w{n}-{i}", program_id="cat", hypothesis="", observations="")
                    for i in range(25)]

    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = [i for batch in pool.map(writer, range(8)) for i in batch]
    assert len(ids) == 200
    assert len(set(ids)) == 200  # no lost or duplicated ids
    with Store(db) as s:
        assert len(s.list_experiments(limit=500)) == 200
        assert s.integrity_check() == "ok"


def test_identical_experiment_submissions_are_stored_separately(tmp_path: Path) -> None:
    with Store(tmp_path / "d.sqlite3") as s:
        a = s.add_experiment(title="same", program_id="cat", hypothesis="h", observations="o")
        b = s.add_experiment(title="same", program_id="cat", hypothesis="h", observations="o")
        assert a != b
        assert len(s.list_experiments()) == 2


@pytest.fixture()
def api(tmp_path: Path, library: ProgramLibrary):  # type: ignore[no-untyped-def]
    with TestClient(create_app(library, tmp_path / "api.sqlite3"), base_url="http://127.0.0.1") as c:
        yield c


BENCH = {"program_id": "hello_cooke", "case_name": "no_input", "repeats": 2, "warmup": 0}


def test_simultaneous_benchmark_requests_do_not_overlap(api: TestClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    intervals: list[tuple[float, float]] = []
    real = benchmark.run_benchmark

    def timed(*args, **kwargs):  # type: ignore[no-untyped-def]
        import time
        start = time.perf_counter()
        result = real(*args, **kwargs)
        intervals.append((start, time.perf_counter()))
        return result

    monkeypatch.setattr("malbolge_lab.api.benchmark.run_benchmark", timed)
    with ThreadPoolExecutor(max_workers=3) as pool:
        codes = list(pool.map(lambda _: api.post("/api/benchmarks", json=BENCH).status_code, range(3)))
    assert codes == [201, 201, 201]
    intervals.sort()
    for (s1, e1), (s2, _e2) in zip(intervals, intervals[1:]):
        assert s2 >= e1, "benchmarks overlapped"
    assert len(api.get("/api/benchmarks").json()) == 3


def test_failed_benchmark_saves_nothing_and_releases_the_lock(api: TestClient, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls = {"n": 0}
    real = runtime.run_isolated

    def flaky(*args, **kwargs):  # type: ignore[no-untyped-def]
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("simulated crash mid-benchmark")
        return real(*args, **kwargs)

    monkeypatch.setattr("malbolge_lab.benchmark.run_isolated", flaky)
    with pytest.raises(RuntimeError):
        api.post("/api/benchmarks", json=BENCH)
    assert api.get("/api/benchmarks").json() == []  # nothing partial was stored
    monkeypatch.setattr("malbolge_lab.benchmark.run_isolated", real)
    assert api.post("/api/benchmarks", json=BENCH).status_code == 201  # lock was released


def test_reproducibility_of_deterministic_fields(library: ProgramLibrary) -> None:
    cfg = benchmark.BenchmarkConfig("cat", "abc", repeats=3, warmup=0)
    a = benchmark.run_benchmark(library, cfg)
    b = benchmark.run_benchmark(library, cfg)
    det = lambda r: [(s.status, s.passed, s.steps, s.exit_code, s.error) for s in r.samples]  # noqa: E731
    assert det(a) == det(b)
    assert a.summary.steps == b.summary.steps == 20000
    assert a.config == b.config
    assert a.id != b.id  # records are distinct; timings are allowed to differ


def test_database_integrity_after_mixed_writes(tmp_path: Path, library: ProgramLibrary) -> None:
    db = tmp_path / "m.sqlite3"
    rec = benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=1, warmup=0))
    with Store(db) as s:
        s.save_benchmark(rec)
        s.add_experiment(title="t", program_id="hello_cooke", hypothesis="", observations="", benchmark_id=rec.id)
        with pytest.raises(ValueError):
            s.add_experiment(title="bad", program_id="cat", hypothesis="", observations="", benchmark_id="missing")
        assert s.integrity_check() == "ok"
        assert len(s.list_experiments()) == 1
