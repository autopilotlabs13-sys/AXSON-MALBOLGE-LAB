"""Isolated execution of untrusted Malbolge programs.

Every program runs in a fresh child Python process (``malbolge_lab.worker``)
started from an argument list (never a shell), with:

* a wall-clock timeout enforced by the parent (the child is killed on expiry);
* a deterministic instruction budget and an output-size cap inside the child;
* a minimal environment, a fresh temporary working directory, and no stdin
  other than the JSON payload;
* on POSIX systems, an address-space limit via ``RLIMIT_AS`` where the OS
  honours it (macOS largely ignores it; see SECURITY.md).

Metrics that cannot be measured on the current platform are reported as
``None``, never as zero.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Literal

try:  # POSIX only
    import resource
except ImportError:  # pragma: no cover - Windows
    resource = None  # type: ignore[assignment]

PACKAGE_ROOT: Path = Path(__file__).resolve().parent.parent  # the src/ directory

MAX_SOURCE_BYTES = 64 * 1024
MAX_STDIN_BYTES = 1024 * 1024
DEFAULT_TIMEOUT_S = 5.0
DEFAULT_MAX_STEPS = 50_000_000
DEFAULT_MAX_OUTPUT = 1024 * 1024
DEFAULT_MEMORY_LIMIT_MB = 512

Status = Literal[
    "halted",
    "step_limit",
    "output_limit",
    "fault",
    "syntax_error",
    "timeout",
    "crash",
    "rejected",
]


@dataclass(frozen=True)
class RunOutcome:
    """Structured result of one isolated run."""

    status: Status
    output: bytes
    steps: int | None
    wall_time_s: float
    cpu_time_s: float | None
    exit_code: int | None
    error: str | None = None
    stderr_tail: str = ""

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["output"] = base64.b64encode(self.output).decode("ascii")
        data["output_text"] = self.output.decode("utf-8", errors="replace")
        return data


def _child_limits(memory_limit_mb: int | None) -> object:
    """Return a preexec function applying POSIX resource limits, if any."""
    if resource is None or memory_limit_mb is None:
        return None

    def apply() -> None:  # runs in the child before exec
        limit = memory_limit_mb * 1024 * 1024
        try:
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        except (ValueError, OSError):
            pass  # platform does not enforce it; reported in SECURITY.md

    return apply


def run_isolated(
    source: str | bytes,
    stdin: bytes = b"",
    *,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    max_steps: int = DEFAULT_MAX_STEPS,
    max_output: int = DEFAULT_MAX_OUTPUT,
    memory_limit_mb: int | None = DEFAULT_MEMORY_LIMIT_MB,
) -> RunOutcome:
    """Run a Malbolge program in an isolated child process."""
    src_bytes = source.encode("utf-8") if isinstance(source, str) else source
    if len(src_bytes) > MAX_SOURCE_BYTES:
        return RunOutcome("rejected", b"", None, 0.0, None, None, f"source exceeds {MAX_SOURCE_BYTES} bytes")
    if len(stdin) > MAX_STDIN_BYTES:
        return RunOutcome("rejected", b"", None, 0.0, None, None, f"stdin exceeds {MAX_STDIN_BYTES} bytes")
    if timeout_s <= 0 or max_steps <= 0 or max_output <= 0:
        raise ValueError("timeout_s, max_steps and max_output must be positive")

    payload = json.dumps(
        {
            "source": src_bytes.decode("latin-1"),
            "stdin_b64": base64.b64encode(stdin).decode("ascii"),
            "max_steps": max_steps,
            "max_output": max_output,
        }
    ).encode("utf-8")

    env = {
        "PYTHONPATH": str(PACKAGE_ROOT),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "PATH": os.defpath,
    }
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="malbolge-run-") as workdir:
        try:
            proc = subprocess.run(
                [sys.executable, "-s", "-m", "malbolge_lab.worker"],
                input=payload,
                capture_output=True,
                timeout=timeout_s,
                cwd=workdir,
                env=env,
                preexec_fn=_child_limits(memory_limit_mb),  # type: ignore[arg-type]
                check=False,
            )
        except subprocess.TimeoutExpired:
            wall = time.perf_counter() - started
            return RunOutcome("timeout", b"", None, wall, None, None, f"exceeded {timeout_s}s")
    wall = time.perf_counter() - started
    stderr_tail = proc.stderr.decode("utf-8", errors="replace")[-2000:]

    if proc.returncode != 0:
        return RunOutcome("crash", b"", None, wall, None, proc.returncode, "worker exited abnormally", stderr_tail)
    try:
        reply = json.loads(proc.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return RunOutcome("crash", b"", None, wall, None, proc.returncode, "unreadable worker reply", stderr_tail)

    output = base64.b64decode(reply.get("output_b64", ""))
    return RunOutcome(
        status=reply["status"],
        output=output,
        steps=reply.get("steps"),
        wall_time_s=wall,
        cpu_time_s=reply.get("cpu_time_s"),
        exit_code=proc.returncode,
        error=reply.get("error"),
        stderr_tail=stderr_tail,
    )
