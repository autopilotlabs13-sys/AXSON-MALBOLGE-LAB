"""Benchmark laboratory: repeats, summaries, unavailable metrics and exports."""

import csv
import io
import json

import pytest

from malbolge_lab import benchmark
from malbolge_lab.library import ProgramLibrary


def test_benchmark_records_every_repeat(library: ProgramLibrary) -> None:
    rec = benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=3, warmup=1))
    assert len(rec.samples) == 3
    assert all(s.passed and s.status == "halted" and s.steps == 48 for s in rec.samples)
    assert rec.summary.samples == 3 and rec.summary.all_passed
    assert rec.summary.steps == 48
    assert rec.summary.wall_median_s is not None and rec.summary.wall_min_s <= rec.summary.wall_median_s


def test_single_repeat_has_no_standard_deviation(library: ProgramLibrary) -> None:
    rec = benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=1, warmup=0))
    assert rec.summary.wall_stdev_s is None


def test_environment_is_recorded(library: ProgramLibrary) -> None:
    rec = benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=1, warmup=0))
    assert rec.environment["python_version"]
    assert "platform" in rec.environment


def test_unknown_case_is_rejected(library: ProgramLibrary) -> None:
    with pytest.raises(ValueError):
        benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "nope", repeats=1, warmup=0))


@pytest.mark.parametrize("repeats", [0, 101])
def test_repeat_bounds_are_enforced(library: ProgramLibrary, repeats: int) -> None:
    with pytest.raises(ValueError):
        benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=repeats, warmup=0))


def test_json_export_round_trips(library: ProgramLibrary) -> None:
    rec = benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=2, warmup=0))
    doc = json.loads(benchmark.to_json(rec))
    assert doc["id"] == rec.id
    assert len(doc["samples"]) == 2


def test_csv_export_has_one_row_per_sample(library: ProgramLibrary) -> None:
    rec = benchmark.run_benchmark(library, benchmark.BenchmarkConfig("hello_cooke", "no_input", repeats=4, warmup=0))
    rows = list(csv.DictReader(io.StringIO(benchmark.to_csv(rec))))
    assert len(rows) == 4
    assert rows[0]["benchmark_id"] == rec.id
    assert rows[0]["cpu_time_s"] != "" or rec.samples[0].cpu_time_s is None


def test_summarise_empty_is_none() -> None:
    s = benchmark.summarise([])
    assert s.samples == 0 and s.wall_median_s is None and s.all_passed is False
