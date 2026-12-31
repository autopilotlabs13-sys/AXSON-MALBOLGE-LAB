"""Isolated runtime: timeouts, limits, malformed input and reply handling."""

from malbolge_lab import runtime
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
