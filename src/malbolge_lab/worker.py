"""Child-process entry point: runs one Malbolge program and prints a JSON reply.

Invoked as ``python -s -m malbolge_lab.worker`` by ``runtime.run_isolated``.
Reads one JSON object from stdin and writes one JSON object to stdout.
"""

from __future__ import annotations

import base64
import json
import sys
import time

from malbolge_lab import core


def _cpu_seconds() -> float | None:
    try:
        import resource
    except ImportError:  # Windows
        return None
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return round(usage.ru_utime + usage.ru_stime, 6)


def _apply_cpu_limit(seconds: int) -> bool:
    """Cap this process's CPU time. RLIMIT_CPU is settable on macOS, unlike RLIMIT_AS."""
    try:
        import resource
    except ImportError:  # Windows
        return False
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds))
    except (ValueError, OSError):
        return False
    return True


def main() -> int:
    request = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    _apply_cpu_limit(int(request.get("cpu_limit_s", 0)) or 0)
    source: str = request["source"]
    stdin = base64.b64decode(request["stdin_b64"])
    max_steps = int(request["max_steps"])
    max_output = int(request["max_output"])

    reply: dict[str, object]
    started = time.perf_counter()
    try:
        result = core.run(source, stdin, max_steps=max_steps, max_output=max_output)
        reply = {
            "status": {
                "halt": "halted",
                "step_limit": "step_limit",
                "output_limit": "output_limit",
                "fault": "fault",
            }[result.stop_reason],
            "output_b64": base64.b64encode(result.output).decode("ascii"),
            "steps": result.steps,
            "error": result.fault,
        }
    except core.MalbolgeSyntaxError as exc:
        reply = {"status": "syntax_error", "output_b64": "", "steps": None, "error": str(exc)}
    reply["wall_time_s"] = round(time.perf_counter() - started, 6)
    reply["cpu_time_s"] = _cpu_seconds()
    sys.stdout.write(json.dumps(reply))
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
