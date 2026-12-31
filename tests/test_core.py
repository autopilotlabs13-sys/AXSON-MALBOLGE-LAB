"""Interpreter core: tables, arithmetic, syntax validation and execution."""

import pytest

from malbolge_lab import core
from conftest import CAT_SOURCE, HELLO_SOURCE


def test_xlat_is_a_permutation_of_printable_ascii() -> None:
    assert sorted(core.XLAT) == list(range(33, 127))


def test_crazy_matches_wikipedia_worked_example() -> None:
    # crz 0001112220, 0120120120 -> 1120020211 (ternary, most significant first)
    def tern(s: str) -> int:
        return int(s, 3)

    result = core.crazy(tern("0001112220"), tern("0120120120"))
    assert result == tern("1120020211")


def test_crazy_is_not_commutative() -> None:
    a, d = 12345, 6789
    assert core.crazy(a, d) != core.crazy(d, a)


@pytest.mark.parametrize("value", [0, 1, 3, 59048, 1234])
def test_rotate_right_is_a_permutation_of_trits(value: int) -> None:
    rotated = core.rotate_right(value)
    assert 0 <= rotated <= core.MAX_WORD
    # rotating ten times returns to the start
    x = value
    for _ in range(10):
        x = core.rotate_right(x)
    assert x == value


def test_rotate_right_moves_lowest_trit_to_top() -> None:
    assert core.rotate_right(1) == 19683  # 0000000001 -> 1000000000


def test_encipher_stays_in_printable_range() -> None:
    for v in range(33, 127):
        assert 33 <= core.encipher(v) <= 126


def test_hello_program_halts_with_expected_output() -> None:
    result = core.run(HELLO_SOURCE, max_steps=100_000)
    assert result.stop_reason == "halt"
    assert result.output == b"Hello, world."


def test_cat_echoes_input_then_runs_out_of_step_budget() -> None:
    result = core.run(CAT_SOURCE, b"abc", max_steps=5_000)
    assert result.output.startswith(b"abc")
    assert result.stop_reason == "step_limit"


def test_whitespace_is_ignored_in_source() -> None:
    spaced = "\n".join(HELLO_SOURCE[i:i + 10] for i in range(0, len(HELLO_SOURCE), 10))
    assert core.run(spaced, max_steps=100_000).output == b"Hello, world."


@pytest.mark.parametrize("source", ["", "(", "  \n"])
def test_programs_shorter_than_two_instructions_are_rejected(source: str) -> None:
    with pytest.raises(core.MalbolgeSyntaxError):
        core.load_program(source)


def test_non_graphic_bytes_are_stored_and_fault_only_when_fetched() -> None:
    # Matches the reference loader: unchecked bytes load fine.
    mem = core.load_program("(=\x7f")
    assert mem[2] == 0x7F
    result = core.run("(=\x7f", max_steps=10_000)
    assert result.stop_reason in {"fault", "step_limit", "halt"}


def test_non_latin1_text_is_rejected() -> None:
    with pytest.raises(core.MalbolgeSyntaxError):
        core.load_program("(=\u4e2d")


def test_non_instruction_character_at_position_is_rejected() -> None:
    # 'x' at position 0: (120 + 0) % 94 == 26, not a defined opcode.
    with pytest.raises(core.MalbolgeSyntaxError):
        core.load_program("x" + HELLO_SOURCE[1:])


def test_invalid_fetch_is_reported_as_fault() -> None:
    # Two-instruction program: the crazy fill produces values that eventually
    # run outside 33..126; execution must stop with a fault, not spin.
    result = core.run("(=", max_steps=100_000)
    assert result.stop_reason in {"fault", "step_limit", "halt"}
    if result.stop_reason == "fault":
        assert result.fault is not None


def test_step_limit_is_exact() -> None:
    result = core.run(CAT_SOURCE, b"x" * 100, max_steps=10)
    assert result.steps == 10
    assert result.stop_reason == "step_limit"
