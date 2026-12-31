# User guide

The dashboard has six sections.

- **Overview**: counts and the build's implemented and unimplemented features.
- **Program library**: the stored programs, their description, provenance and read-only source.
- **Execution console**: run a library program or your own source with optional standard input. Each run is isolated, with a timeout (1 to 30 seconds). The output shows status, steps, wall and CPU time, and the output text.
- **Validation**: runs every declared test case of a program and marks each pass or fail, with the mismatch explanation.
- **Benchmarks**: choose a program and case, set the number of repeats, and run. The history lists earlier records; click one to see its samples, environment, and JSON/CSV export links.
- **Experiments**: free-text research records (title, program, hypothesis, observations).

Status values: `halted` (the program stopped via its halt instruction), `step_limit`
(the instruction budget ran out, which is normal for programs such as cat that never
halt), `output_limit`, `fault` (invalid state, e.g. an out-of-range instruction),
`syntax_error` (rejected before running), `timeout`, `crash`, `rejected` (input too large).

Metrics shown as "unavailable" were not measured on this platform. They are not zero.
