"""Malbolge virtual machine (interpreter core).

Implements the Malbolge machine as documented in Ben Olmstead's 1998
specification (preserved at esolangs.org/wiki/Malbolge) and cross-checked
against the Wikipedia article's worked examples. See
``docs``-level notes in MALBOLGE_LANGUAGE_NOTES.md for provenance.

Machine summary
---------------
* Memory: 3**10 = 59049 cells, each holds a 10-trit value in 0..59048.
* Registers: ``a`` (accumulator), ``c`` (code pointer), ``d`` (data pointer).
* Instruction fetch: value at ``[c]`` must be in 33..126. The opcode is
  ``([c] + c) % 94`` and only 4 (jump), 5 (output), 23 (input), 39 (rotate),
  40 (data jump), 62 (crazy), 68 (no-op) and 81 (halt) are defined.
* After each non-halting instruction the cell at ``c`` is enciphered, then
  ``c`` and ``d`` are incremented modulo 59049.

Deliberate, documented deviations from the reference loader are listed in
MALBOLGE_LANGUAGE_NOTES.md (strict source validation, explicit faults
instead of spinning on an invalid fetch).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

MEM_SIZE: Final[int] = 59049  # 3 ** 10
MAX_WORD: Final[int] = 59048  # 2222222222 in ternary
ROTATE_DIVISOR: Final[int] = 19683  # 3 ** 9

# Opcode values, i.e. ([c] + c) % 94 for each defined instruction.
OP_JUMP: Final[int] = 4  # c = [d]              (spec letter 'i')
OP_OUTPUT: Final[int] = 5  # print a % 256        (spec letter '<')
OP_INPUT: Final[int] = 23  # a = getchar()        (spec letter '/')
OP_ROTATE: Final[int] = 39  # [d] = a = rotr([d])  (spec letter '*')
OP_DATA_JUMP: Final[int] = 40  # d = [d]              (spec letter 'j')
OP_CRAZY: Final[int] = 62  # [d] = a = crz(a, [d]) (spec letter 'p')
OP_NOP: Final[int] = 68  # no operation         (spec letter 'o')
OP_HALT: Final[int] = 81  # stop                 (spec letter 'v')

DEFINED_OPS: Final[frozenset[int]] = frozenset(
    {OP_JUMP, OP_OUTPUT, OP_INPUT, OP_ROTATE, OP_DATA_JUMP, OP_CRAZY, OP_NOP, OP_HALT}
)

# Encipherment table, indexed by (value - 33). From the specification.
_XLAT_ORIGINAL: Final[str] = "".join(chr(c) for c in range(33, 127))
_XLAT_TRANSLATED: Final[str] = (
    "5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@"
)
XLAT: Final[tuple[int, ...]] = tuple(ord(ch) for ch in _XLAT_TRANSLATED)

# Tritwise crazy table: _CRAZY_TRIT[second_trit][first_trit] (Wikipedia table,
# which reproduces its worked example crz(0001112220, 0120120120) = 1120020211).
_CRAZY_TRIT: Final[tuple[tuple[int, int, int], ...]] = (
    (1, 0, 0),
    (1, 0, 2),
    (2, 2, 1),
)


def _build_half_crazy() -> tuple[int, ...]:
    """Precompute crazy op on 5-trit halves: index = first*243 + second."""
    table = [0] * (243 * 243)
    for first in range(243):
        for second in range(243):
            f, s, result, weight = first, second, 0, 1
            for _ in range(5):
                result += _CRAZY_TRIT[s % 3][f % 3] * weight
                f //= 3
                s //= 3
                weight *= 3
            table[first * 243 + second] = result
    return tuple(table)


_HALF_CRAZY: Final[tuple[int, ...]] = _build_half_crazy()


def crazy(first: int, second: int) -> int:
    """Tritwise 'crazy' operation on two 10-trit words, order significant.

    The words are split into high and low 5-trit halves; each half pair is
    looked up in a precomputed 243 x 243 table.
    """
    hi = _HALF_CRAZY[(first // 243) * 243 + (second // 243)]
    lo = _HALF_CRAZY[(first % 243) * 243 + (second % 243)]
    return hi * 243 + lo


def rotate_right(value: int) -> int:
    """Tritwise rotate right: the least significant trit moves to the top."""
    return value // 3 + (value % 3) * ROTATE_DIVISOR


def encipher(value: int) -> int:
    """Specification encipherment of a cell after execution.

    Values in 33..126 map through the table at index ``value - 33``. Values
    outside that range can only arise when an instruction writes into its own
    cell; the reference behaviour there is undefined C, so we reduce the index
    modulo 94 and document it.
    """
    return XLAT[(value - 33) % 94]


class MalbolgeError(Exception):
    """Base class for Malbolge errors."""


class MalbolgeSyntaxError(MalbolgeError):
    """The source is not a valid Malbolge program."""


class MalbolgeFault(MalbolgeError):
    """The program reached an invalid state at run time."""


class StepLimitExceeded(MalbolgeError):
    """The deterministic instruction budget was exhausted."""


@dataclass(frozen=True)
class ExecutionResult:
    """Outcome of one interpreter run."""

    output: bytes
    steps: int
    halted: bool
    final_a: int
    final_c: int
    final_d: int
    stop_reason: str  # "halt" | "step_limit" | "fault"
    fault: str | None = None
    input_consumed: int = 0
    warnings: list[str] = field(default_factory=list)


def _ascii_whitespace(ch: str) -> bool:
    return ch in " \t\r\n\x0b\x0c"


def load_program(source: str | bytes) -> list[int]:
    """Validate a source program and build its initial memory image.

    Matches the original reference loader (research/audit): whitespace is
    skipped; every character in 33..126 must be a valid instruction at its
    position; other bytes are stored unchecked and fault only if fetched.
    Text must be single-byte (latin-1). Programs with fewer than two
    instruction characters are rejected because the specification leaves
    that case undefined and the reference reads out of bounds.
    """
    if isinstance(source, bytes):
        text = source.decode("latin-1")
    else:
        if any(ord(ch) > 255 for ch in source):
            raise MalbolgeSyntaxError("source must contain single-byte (latin-1) characters only")
        text = source
    chars = [ch for ch in text if not _ascii_whitespace(ch)]
    n = len(chars)
    if n < 2:
        raise MalbolgeSyntaxError("a Malbolge program needs at least two instruction characters")
    if n > MEM_SIZE:
        raise MalbolgeSyntaxError(f"program has {n} instructions; memory holds {MEM_SIZE}")

    mem = [0] * MEM_SIZE
    for i, ch in enumerate(chars):
        code = ord(ch)
        if 33 <= code <= 126 and (code + i) % 94 not in DEFINED_OPS:
            raise MalbolgeSyntaxError(
                f"character {ch!r} at position {i} is not a valid Malbolge instruction there"
            )
        mem[i] = code

    for i in range(n, MEM_SIZE):
        mem[i] = crazy(mem[i - 1], mem[i - 2])
    return mem


def run(
    source: str | bytes,
    stdin: bytes = b"",
    *,
    max_steps: int | None = None,
    max_output: int | None = None,
) -> ExecutionResult:
    """Execute a Malbolge program deterministically.

    ``max_steps`` bounds executed instructions; ``max_output`` bounds output
    bytes. Wall-clock limits are enforced by the runtime layer, which runs this
    function in an isolated subprocess.
    """
    mem = load_program(source)
    a = c = d = 0
    out = bytearray()
    in_pos = 0
    steps = 0

    def result(reason: str, halted: bool, fault: str | None = None) -> ExecutionResult:
        return ExecutionResult(
            output=bytes(out),
            steps=steps,
            halted=halted,
            final_a=a,
            final_c=c,
            final_d=d,
            stop_reason=reason,
            fault=fault,
            input_consumed=in_pos,
        )

    while True:
        if max_steps is not None and steps >= max_steps:
            return result("step_limit", halted=False)
        if max_output is not None and len(out) > max_output:
            return result("output_limit", halted=False, fault="output limit exceeded")

        word = mem[c]
        if not 33 <= word <= 126:
            return result("fault", halted=False, fault=f"invalid instruction value {word} at c={c}")
        op = (word + c) % 94
        steps += 1

        if op == OP_JUMP:
            c = mem[d]
        elif op == OP_OUTPUT:
            out.append(a % 256)
        elif op == OP_INPUT:
            if in_pos < len(stdin):
                a = stdin[in_pos]
                in_pos += 1
            else:
                a = MAX_WORD
        elif op == OP_ROTATE:
            mem[d] = rotate_right(mem[d])
            a = mem[d]
        elif op == OP_DATA_JUMP:
            d = mem[d]
        elif op == OP_CRAZY:
            mem[d] = crazy(a, mem[d])
            a = mem[d]
        elif op == OP_HALT:
            return result("halt", halted=True)
        # OP_NOP and any other value: no operation.

        mem[c] = encipher(mem[c])
        c = (c + 1) % MEM_SIZE
        d = (d + 1) % MEM_SIZE
