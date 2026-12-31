"""Isolated execution of untrusted Malbolge programs.

Every program runs in a fresh child Python process (``malbolge_lab.worker``)
started from an argument list (never a shell), with:

* a wall-clock timeout enforced by the parent; the child's whole process group
  is killed on expiry;
* a resident-memory limit enforced by the parent, which polls the child's RSS
  with ``ps`` and kills it when the limit is exceeded. This works on macOS,
  where ``RLIMIT_AS`` / ``RLIMIT_DATA`` cannot be set;
* a CPU-time limit (``RLIMIT_CPU``) applied by the worker to itself;
* a deterministic instruction budget and an output-size cap inside the worker;
* a minimal environment, a fresh temporary working directory, and no stdin
  other than the JSON payload.

No ``preexec_fn`` is used, so the runtime is safe to call from several threads.
Metrics the platform cannot supply are reported as ``None``, never as zero.
"""

from __future__ import annotations

import base64
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

PACKAGE_ROOT: Path = Path(__file__).resolve().parent.parent  # the src/ directory

MAX_SOURCE_BYTES = 64 * 1024
MAX_STDIN_BYTES = 1024 * 1024
DEFAULT_TIMEOUT_S = 5.0
DEFAULT_MAX_STEPS = 50_000_000
DEFAULT_MAX_OUTPUT = 1024 * 1024
DEFAULT_MEMORY_LIMIT_MB = 512
POLL_INTERVAL_S = 0.05
MEMORY_CHECK_INTERVAL_S = 0.1

Status = Literal[
    "halted",
    "step_limit",
    "output_limit",
    "fault",
    "syntax_error",
    "timeout",
    "memory_limit",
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
    peak_rss_kb: int | None = None
    memory_limit_mb: int | None = None

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["output"] = base64.b64encode(self.output).decode("ascii")
        data["output_text"] = self.output.decode("latin-1")
        return data


def _rss_kb(pid: int) -> int | None:
    """Resident set size of a process in KiB via ``ps`` (argument list, no shell)."""
    try:
        done = subprocess.run(
            ["ps", "-o", "rss=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    text = done.stdout.strip()
    return int(text) if text.isdigit() else None


def _kill_group(proc: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    proc.wait()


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
    if isinstance(source, str):
        try:
            src_bytes = source.encode("latin-1")  # one byte per character, as the loader reads files
        except UnicodeEncodeError:
            return RunOutcome("rejected", b"", None, 0.0, None, None, "source must be single-byte (latin-1) text")
    else:
        src_bytes = source
    if len(src_bytes) > MAX_SOURCE_BYTES:
        return RunOutcome("rejected", b"", None, 0.0, None, None, f"source exceeds {MAX_SOURCE_BYTES} bytes")
    if len(stdin) > MAX_STDIN_BYTES:
        return RunOutcome("rejected", b"", None, 0.0, None, None, f"stdin exceeds {MAX_STDIN_BYTES} bytes")
    if timeout_s <= 0 or max_steps <= 0 or max_output <= 0:
        raise ValueError("timeout_s, max_steps and max_output must be positive")
    if memory_limit_mb is not None and memory_limit_mb <= 0:
        raise ValueError("memory_limit_mb must be positive or None")

    payload = json.dumps(
        {
            "source": src_bytes.decode("latin-1"),
            "stdin_b64": base64.b64encode(stdin).decode("ascii"),
            "max_steps": max_steps,
            "max_output": max_output,
            "cpu_limit_s": int(timeout_s) + 2,
        }
    ).encode("utf-8")

    env = {
        "PYTHONPATH": str(PACKAGE_ROOT),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "PATH": os.defpath,
    }
    limit_kb = None if memory_limit_mb is None else memory_limit_mb * 1024
    peak_kb: int | None = None
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="malbolge-run-") as workdir:
        proc = subprocess.Popen(
            [sys.executable, "-s", "-m", "malbolge_lab.worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=workdir,
            env=env,
            start_new_session=True,  # own process group, so the whole group can be killed
        )
        assert proc.stdin is not None
        proc.stdin.write(payload)
        proc.stdin.close()
        stdout = stderr = b""
        killed: str | None = None
        next_mem_check = 0.0
        try:
            while True:
                elapsed = time.perf_counter() - started
                if elapsed >= timeout_s:
                    killed = "timeout"
                    break
                try:
                    # communicate() may be retried after a timeout without losing output.
                    stdout, stderr = proc.communicate(timeout=POLL_INTERVAL_S)
                    break
                except subprocess.TimeoutExpired:
                    pass
                if limit_kb is not None and elapsed >= next_mem_check:
                    next_mem_check = elapsed + MEMORY_CHECK_INTERVAL_S
                    rss = _rss_kb(proc.pid)
                    if rss is not None:
                        peak_kb = rss if peak_kb is None else max(peak_kb, rss)
                        if rss > limit_kb:
                            killed = "memory_limit"
                            break
        finally:
            if killed is not None or proc.poll() is None:
                if proc.poll() is None:
                    _kill_group(proc)
                if killed is not None:
                    stdout, stderr = proc.communicate()
        wall = time.perf_counter() - started

    stderr_tail = stderr.decode("utf-8", errors="replace")[-2000:]
    if killed == "timeout":
        return RunOutcome("timeout", b"", None, wall, None, proc.returncode,
                          f"exceeded {timeout_s}s", stderr_tail, peak_kb, memory_limit_mb)
    if killed == "memory_limit":
        return RunOutcome("memory_limit", b"", None, wall, None, proc.returncode,
                          f"resident memory exceeded {memory_limit_mb} MiB", stderr_tail,
                          peak_kb, memory_limit_mb)
    if proc.returncode != 0:
        status_msg = "CPU time limit exceeded" if proc.returncode == -signal.SIGXCPU else "worker exited abnormally"
        status: Status = "timeout" if proc.returncode == -signal.SIGXCPU else "crash"
        return RunOutcome(status, b"", None, wall, None, proc.returncode, status_msg, stderr_tail,
                          peak_kb, memory_limit_mb)
    try:
        reply = json.loads(stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return RunOutcome("crash", b"", None, wall, None, proc.returncode,
                          "unreadable worker reply", stderr_tail, peak_kb, memory_limit_mb)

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
        peak_rss_kb=peak_kb,
        memory_limit_mb=memory_limit_mb,
    )
