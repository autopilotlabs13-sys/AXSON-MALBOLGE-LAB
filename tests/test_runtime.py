"""Isolated runtime: timeouts, limits, malformed input and reply handling."""

from malbolge_lab import core, runtime
from conftest import CAT_SOURCE, HELLO_SOURCE


def test_hello_runs_isolated_and_reports_metrics() -> None:
    outcome = runtime.run_isolated(HELLO_SOURCE)
    assert outcome.status == "halted"
    assert outcome.output == b"Hello, world."
    assert outcome.steps == 48
    assert outcome.exit_code == 0
    assert outcome.wall_time_s > 0


def test_malformed_source_is_rejected_by_worker() -> None:
    outcome = runtime.run_isolated("x" + HELLO_SOURCE[1:])
    assert outcome.status == "syntax_error"
    assert outcome.error and "valid Malbolge instruction" in outcome.error


def test_timeout_kills_runaway_program() -> None:
    # Huge step budget and no input: the cat loops emitting output forever.
    outcome = runtime.run_isolated(
        CAT_SOURCE, b"", timeout_s=1.0, max_steps=10**9, max_output=10**9
    )
    assert outcome.status in {"timeout", "output_limit", "step_limit"}
    if outcome.status == "timeout":
        assert outcome.wall_time_s >= 1.0
        assert outcome.steps is None  # unavailable, not zero


def test_step_budget_stops_runaway_program() -> None:
    outcome = runtime.run_isolated(CAT_SOURCE, b"", timeout_s=10, max_steps=500)
    assert outcome.status == "step_limit"
    assert outcome.steps == 500


def test_output_cap_stops_runaway_program() -> None:
    outcome = runtime.run_isolated(CAT_SOURCE, b"", timeout_s=10, max_steps=10**7, max_output=50)
    assert outcome.status == "output_limit"
    assert len(outcome.output) > 50


def test_oversized_source_is_rejected_without_running() -> None:
    outcome = runtime.run_isolated("(" * (runtime.MAX_SOURCE_BYTES + 1))
    assert outcome.status == "rejected"
    assert outcome.steps is None


def test_oversized_stdin_is_rejected_without_running() -> None:
    outcome = runtime.run_isolated(HELLO_SOURCE, b"a" * (runtime.MAX_STDIN_BYTES + 1))
    assert outcome.status == "rejected"


def test_invalid_limits_raise() -> None:
    import pytest

    with pytest.raises(ValueError):
        runtime.run_isolated(HELLO_SOURCE, timeout_s=0)


def test_text_source_with_high_bytes_runs_as_the_same_bytes() -> None:
    # Regression: str sources were UTF-8 encoded then latin-1 decoded, doubling bytes 128..255.
    from conftest import ROOT  # noqa: F401  (ensures tests run from project root)
    text = "(=BA#9\"=<;:3y7x54-21q/p-,+*)\"!h%B0/.\n~P<\n<:(8&\n66#\"!~}|{zyxwvu\ngJ%" + "\xbd" * 4
    in_process = core.run(text, b"abc", max_steps=2000)
    isolated = runtime.run_isolated(text, b"abc", timeout_s=10, max_steps=2000)
    assert isolated.status == in_process.stop_reason == "step_limit"
    assert isolated.output == in_process.output


def test_non_latin1_text_source_is_rejected_before_running() -> None:
    outcome = runtime.run_isolated("(=\u4e2d")
    assert outcome.status == "rejected"


def test_memory_monitor_kills_process_over_limit() -> None:
    # A 1 MiB resident limit is below the Python interpreter's own footprint,
    # so the parent must kill the worker. This checks the enforcement path only.
    outcome = runtime.run_isolated(HELLO_SOURCE, timeout_s=10, memory_limit_mb=1)
    assert outcome.status == "memory_limit"
    assert outcome.steps is None
    assert outcome.peak_rss_kb is not None


def test_memory_limit_none_is_reported_as_not_applied() -> None:
    outcome = runtime.run_isolated(HELLO_SOURCE, memory_limit_mb=None)
    assert outcome.status == "halted"
    assert outcome.memory_limit_mb is None


def test_peak_rss_is_measured_on_this_platform() -> None:
    outcome = runtime.run_isolated(HELLO_SOURCE, memory_limit_mb=512)
    assert outcome.status == "halted"
    assert outcome.peak_rss_kb is not None and outcome.peak_rss_kb > 0


def test_concurrent_isolated_runs_from_threads_are_independent() -> None:
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: runtime.run_isolated(HELLO_SOURCE, timeout_s=10), range(8)))
    assert all(r.status == "halted" and r.output == b"Hello, world." and r.steps == 48 for r in results)
