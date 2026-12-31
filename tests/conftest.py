"""Shared fixtures and sample programs for the test suite."""

from pathlib import Path

import pytest

from malbolge_lab.library import ProgramLibrary

HELLO_SOURCE = "(=<`#9]~6ZY327Uv4-QsqpMn&+Ij\"'E%e{Ab~w=_:]Kw%o44Uqp0/Q?xNvL:`H%c#DD2^WV>gY;dts76qKJImZ"
CAT_SOURCE = "(=BA#9\"=<;:3y7x54-21q/p-,+*)\"!h%B0/.\n~P<\n<:(8&\n66#\"!~}|{zyxwvu\ngJ%"
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def library() -> ProgramLibrary:
    return ProgramLibrary()
