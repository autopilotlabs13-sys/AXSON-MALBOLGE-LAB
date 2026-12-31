"""Input/output laboratory, execution analyzer and validator.

``run_case`` executes one test case of a library program in isolation,
compares the actual output with the expected output, and returns a structured
report. Metrics that the platform cannot provide are ``None``.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

from malbolge_lab.library import ProgramLibrary, ProgramCase
from malbolge_lab.runtime import RunOutcome, run_isolated


@dataclass(frozen=True)
class ValidationReport:
    program_id: str
    case_name: str
    passed: bool
    status: str
    expected_status: str
    match_mode: str
    expected_output: str
    actual_output: str
    mismatch: str | None
    steps: int | None
    wall_time_s: float
    cpu_time_s: float | None
    exit_code: int | None
    error: str | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compare_output(expected: str, actual: bytes, mode: str) -> str | None:
    """Return a mismatch description, or None when the output matches."""
    actual_text = actual.decode("latin-1")
    if mode == "exact":
        if actual_text == expected:
            return None
        return f"expected {expected!r}, got {actual_text!r}"
    if mode == "prefix":
        if actual_text.startswith(expected):
            return None
        return f"expected output to start with {expected!r}, got {actual_text[:80]!r}"
    raise ValueError(f"unknown match mode {mode!r}")


def judge(case: ProgramCase, outcome: RunOutcome) -> ValidationReport:
    """Validate one run against its test case."""
    mismatch: str | None = None
    if outcome.status != case.expected_status:
        mismatch = f"expected status {case.expected_status!r}, got {outcome.status!r}"
        if outcome.error:
            mismatch += f" ({outcome.error})"
    else:
        mismatch = compare_output(case.expected_output, outcome.output, case.match)
    return ValidationReport(
        program_id="",
        case_name=case.name,
        passed=mismatch is None,
        status=outcome.status,
        expected_status=case.expected_status,
        match_mode=case.match,
        expected_output=case.expected_output,
        actual_output=outcome.output.decode("latin-1"),
        mismatch=mismatch,
        steps=outcome.steps,
        wall_time_s=outcome.wall_time_s,
        cpu_time_s=outcome.cpu_time_s,
        exit_code=outcome.exit_code,
        error=outcome.error,
    )


def run_case(
    library: ProgramLibrary,
    program_id: str,
    case: ProgramCase,
    *,
    timeout_s: float = 5.0,
) -> ValidationReport:
    """Execute one library test case in isolation and validate it."""
    source = library.source(program_id)
    outcome = run_isolated(
        source,
        case.stdin_text.encode("utf-8"),
        timeout_s=timeout_s,
        max_steps=case.max_steps,
    )
    report = judge(case, outcome)
    return ValidationReport(**{**report.to_dict(), "program_id": program_id})


def run_program(library: ProgramLibrary, program_id: str, *, timeout_s: float = 5.0) -> list[ValidationReport]:
    """Run every declared test case of a program."""
    entry = library.entry(program_id)
    return [run_case(library, program_id, case, timeout_s=timeout_s) for case in entry.cases]
