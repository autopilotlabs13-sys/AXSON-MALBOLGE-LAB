"""Launch the API on loopback only.

    python -m malbolge_lab.serve [--port 8000]

The host is fixed to 127.0.0.1. The service has no authentication, so it must
not listen on a network interface (see SECURITY.md).
"""

from __future__ import annotations

import argparse
import sys

LOOPBACK = "127.0.0.1"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve AXSON MALBOLGE LAB on localhost.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default=LOOPBACK, help=f"must be {LOOPBACK}")
    args = parser.parse_args(argv)
    if args.host != LOOPBACK:
        print(f"refusing to bind to {args.host!r}: only {LOOPBACK} is allowed", file=sys.stderr)
        return 2
    import uvicorn

    uvicorn.run("malbolge_lab.api:app", host=LOOPBACK, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
