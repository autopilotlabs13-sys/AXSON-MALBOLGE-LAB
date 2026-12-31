"""I/O laboratory, validator and mismatch reporting."""

from malbolge_lab import lab
from malbolge_lab.library import ProgramLibrary, ProgramCase


def _case(**overrides: object) -> ProgramCase:
    base = dict(name="c", stdin_text="", expected_output="Hello, world.", match="exact",
                expected_status="halted", max_steps=100_000)
    base.update(overrides)
    return ProgramCase(**base)  # type: ignore[arg-type]


def test_all_declared_cases_pass(library: ProgramLibrary) -> None:
    for pid in library.ids():
        reports = lab.run_program(library, pid, timeout_s=10)
        assert reports, pid
        for report in reports:
            assert report.passed, (pid, report.case_name, report.mismatch)


def test_wrong_expected_output_is_reported_as_mismatch(library: ProgramLibrary) -> None:
    report = lab.run_case(library, "hello_cooke", _case(expected_output="Goodbye"), timeout_s=10)
    assert not report.passed
    assert report.mismatch is not None and "expected" in report.mismatch
    assert report.actual_output == "Hello, world."


def test_wrong_expected_status_is_reported(library: ProgramLibrary) -> None:
    report = lab.run_case(library, "hello_cooke", _case(expected_status="timeout"), timeout_s=10)
    assert not report.passed
    assert "expected status" in (report.mismatch or "")


def test_prefix_mode_accepts_longer_output(library: ProgramLibrary) -> None:
    report = lab.run_case(library, "cat", _case(stdin_text="abc", expected_output="ab",
                                                match="prefix", expected_status="step_limit",
                                                max_steps=2000), timeout_s=10)
    assert report.passed


def test_multiple_inputs_are_independent(library: ProgramLibrary) -> None:
    results = [
        lab.run_case(library, "cat", _case(name=s, stdin_text=s, expected_output=s,
                                           match="prefix", expected_status="step_limit",
                                           max_steps=2000), timeout_s=10)
        for s in ["a", "bc", "xyz"]
    ]
    assert all(r.passed for r in results)
    assert [r.actual_output[:3] for r in results] == ["a\xa8\xa8", "bc\xa8", "xyz"]


def test_compare_output_rejects_unknown_mode() -> None:
    import pytest

    with pytest.raises(ValueError):
        lab.compare_output("x", b"x", "regex")
