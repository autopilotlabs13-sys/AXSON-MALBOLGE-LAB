# Malbolge language notes

## Sources and provenance

- **Machine specification**: Ben Olmstead, *Malbolge* (1998), as preserved at
  https://esolangs.org/wiki/Malbolge. Used for the opcode table, the encipherment
  table and the crazy-operation definition.
- **Crazy operation table and worked example**: https://en.wikipedia.org/wiki/Malbolge.
  The implemented table reproduces the Wikipedia example
  `crz 0001112220, 0120120120 = 1120020211`, which is covered by a test.
- **Original reference interpreter**: Ben Olmstead's interpreter is referenced
  but was not available for this check (the page returned HTTP 429), so this
  implementation has **not** been compared against the original code line by line.
- **Programs**: `programs/cat.mb` (from the specification examples) and
  `programs/hello_cooke.mb` (linked from the Wikipedia article). See
  `programs/index.json` for each file's provenance.
- **Interpreter license**: the interpreter in `src/malbolge_lab/core.py` was
  written for this project from the public specification above. It does not
  copy any third-party interpreter source. The project is licensed under the MIT License (see LICENSE).

## Machine model (as implemented)

- 59049 cells (3^10), each a 10-trit value 0..59048. Registers `a`, `c`, `d`.
- Instruction fetch requires `[c]` in 33..126; opcode = `([c] + c) % 94`.
- Defined opcodes: 4 jump (`c = [d]`), 5 output (`a % 256`), 23 input
  (`a = next byte`, or 59048 at end of input), 39 rotate right (`[d] = a = rotr([d])`),
  40 data jump (`d = [d]`), 62 crazy (`[d] = a = crz(a, [d])`), 68 no-op,
  81 halt. All other opcode values are no-ops.
- After a non-halting instruction: cell `c` is enciphered, then `c` and `d` advance modulo 59049.
- Memory after the source is filled with `crz` of the two preceding cells.

## Verified behaviour

- `hello_cooke.mb` halts after 48 instructions and prints `Hello, world.`.
- `cat.mb` echoes its input and then emits byte 168 forever at end of input,
  as the specification describes. It never halts, so its tests use a step budget.
- Reversing the operand order of opcode 62 breaks both programs. The
  implemented order (`a` first, `[d]` second) is therefore confirmed by these
  programs.
- Reversing the memory-fill order does **not** change either program's output.
  The implementation follows the specification's wording (previous cell first,
  then the cell before it). **This choice is not confirmed by the test programs.**
  Wikipedia writes the fill as `crz [m-2],[m-1]`, which reads the other way.

## Deliberate deviations from the reference behaviour

1. **Strict source validation.** Only whitespace and characters that are valid
   instructions at their position are accepted. Other input is rejected with
   `MalbolgeSyntaxError`. The reference loader accepts out-of-range bytes and
   fails later.
2. **Two-instruction minimum.** Programs with fewer than two instruction
   characters are rejected. The specification leaves that case undefined.
3. **Invalid fetch is a fault.** When the instruction at `c` is outside 33..126,
   the interpreter reports `fault` instead of spinning, as the reference
   interpreter does.
4. **Out-of-range encipherment.** If an instruction writes its own cell to a
   value outside 33..126, the enciphering index is `(value - 33) mod 94`. The
   reference behaviour there is undefined C.

## Known language facts

- The original specification and the reference interpreter disagree in places
  (Wikipedia notes this for the data-outside-33..126 case).
- Malbolge programs are very hard to write by hand; the only programs in this
  library are published examples, not programs written for this project.
