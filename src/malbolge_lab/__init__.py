"""AXSON MALBOLGE LAB: a Malbolge interpreter, runtime and research tools."""

from malbolge_lab.core import MalbolgeError, MalbolgeSyntaxError, run
from malbolge_lab.runtime import RunOutcome, run_isolated

__all__ = ["MalbolgeError", "MalbolgeSyntaxError", "RunOutcome", "run", "run_isolated"]
__version__ = "0.1.0"
