"""SQLite store: benchmarks and experiment records."""

import pytest

from malbolge_lab import benchmark
from malbolge_lab.library import ProgramLibrary
from malbolge_lab.store import Store


@pytest.fixture()
def store(tmp_path):  # type: ignore[no-untyped-def]
    s = Store(tmp_path / "t.sqlite3")
    yield s
    s.close()


def test_benchmark_round_trip(store: Store, library: ProgramLibrary) -> None:
    rec = benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=2, warmup=0))
    store.save_benchmark(rec)
    listed = store.list_benchmarks()
    assert listed[0]["id"] == rec.id and listed[0]["all_passed"] is True
    assert store.get_benchmark(rec.id)["id"] == rec.id
    assert store.get_benchmark("missing") is None


def test_experiment_must_reference_known_benchmark(store: Store) -> None:
    with pytest.raises(ValueError):
        store.add_experiment(title="t", program_id="cat", hypothesis="", observations="", benchmark_id="nope")


def test_experiment_round_trip(store: Store) -> None:
    eid = store.add_experiment(title="Cat timing", program_id="cat", hypothesis="h", observations="o")
    rows = store.list_experiments()
    assert rows[0]["id"] == eid and rows[0]["title"] == "Cat timing"


def test_blank_title_is_rejected(store: Store) -> None:
    with pytest.raises(ValueError):
        store.add_experiment(title="   ", program_id="cat", hypothesis="", observations="")
