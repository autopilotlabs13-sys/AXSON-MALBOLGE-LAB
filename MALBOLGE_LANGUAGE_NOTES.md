# Malbolge language notes

## Sources

- **Original interpreter**: Ben Olmstead, 1998, `malbolge.c`. Obtained from two
  mirrors that agree (TryItOnline/malbolge on GitHub and the sange.fi 2004 package).
  The header states a public-domain dedication. The official lscheffer.com copy
  could not be fetched (HTTP 429). Checksums: `research/audit/SOURCES.sha256`.
- **Specification**: Olmstead's 1998 specification as preserved at esolangs.org.
- **Crazy-operation table**: checked against the Wikipedia article's worked example and against the original source.
- **Programs**: `hello_cooke.mb` (Wikipedia-linked gist), `cat.mb` (specification
  examples), and `answer_42.mb`, `copy_scheffer.mb`, `bottles_99.mb` (sange.fi
  package). Provenance for each is in `programs/index.json`.
- **Project licence**: MIT (see LICENSE). The interpreter is written for this project from the specification and checked against the original's behaviour. It does not copy the original's code.

## Machine model (as implemented, verified against the original source)

- 59,049 cells, each a 10-trit value 0..59048. Registers `a`, `c`, `d`.
- Fetch requires `[c]` in 33..126. Opcode dispatch is `xlat1[([c]-33+c) % 94]`, equivalent to the numeric form `([c]+c) % 94` used in the code.
- Defined operations: `i` jump (`c = [d]`), `<` output (`a % 256`), `/` input (next byte, or 59048 at end of input), `*` rotate right (`[d] = a = rotr([d])`), `j` data jump (`d = [d]`), `p` crazy (`[d] = a = crz(a, [d])`), `o` no-op, `v` halt. Any other value is a no-op.
- After a non-halting instruction the cell at `c` is enciphered; then `c` and `d` each advance modulo 59049.
- Memory after the program is `mem[i] = crz(mem[i-1], mem[i-2])`.
- Source characters 33..126 must be valid at their position. Other bytes (outside 33..126, not whitespace) are stored unchecked, as the original does.

## Resolved (previously open)

- **Memory-fill operand order.** The original does `mem[i] = op(mem[i-1], mem[i-2])`. The implementation matches. Wikipedia's `crz [m-2],[m-1]` notation uses the opposite convention.
- **Crazy operand order for `p`.** The original does `a = mem[d] = op(a, mem[d])`. The implementation matches, and reversing it breaks the test programs.
- **Non-graphic source bytes.** The original accepts them. The implementation now does too (an earlier version rejected them, which broke `copy.mal`).

## Unresolved, and how the implementation behaves

These are the places where the specification and the original are silent, undefined, or in conflict. None was resolved by inventing a rule.

1. **Invalid instruction fetch** (`[c]` outside 33..126). The original spins forever (its `continue` never advances). The implementation returns `fault` with the value and position. **Deliberate deviation.**
2. **Fewer than two instruction characters.** The original reads `mem[-1]`, which is undefined. The implementation rejects such programs.
3. **Self-written out-of-range value.** If an instruction writes a value outside 33..126 into its own cell, the original's `xlat2[value-33]` is undefined behaviour. The implementation uses `(value-33) mod 94`. **Deliberate, documented extension.** No fuzzed program triggered a difference.
4. **Input at end of file** is 59048 (spec and original agree).
5. **Input/output direction in the prose.** The esolangs copy of the specification says its prose reverses the direction of `<` and `/` relative to its own table, and that the table follows the reference interpreter. The implementation follows the reference (`<` outputs, `/` inputs), which the test programs exercise.

## Known language facts

- The original's source notes that it assumes `short` is 16 bits. The implementation uses Python integers, so that assumption does not arise.
- Malbolge programs are very hard to write by hand; every program in the library is a published example, not one written for this project.
