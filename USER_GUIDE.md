# User guide

The dashboard has six sections.

- **Overview**: counts and the build's implemented and unimplemented features.
- **Program library**: the stored programs, their description, provenance and read-only source.
- **Execution console**: run a library program, or your own source (choose "Custom source" to edit it), with optional standard input. Each run is isolated, with a timeout of 0.5 to 30 seconds.
- **Validation**: runs every declared test case of a program and marks each pass or fail, with the explanation of any mismatch.
- **Benchmarks**: choose a program and case, set the repeats, and run. Benchmarks run one at a time; a second request waits for the first to finish. Click a row in the history to see its samples, environment, and JSON or CSV export links.
- **Experiments**: free-text research records (title, program, hypothesis, observations). Records are never merged or deduplicated.

Status values:
- `halted`: the program stopped with its halt instruction.
- `step_limit`: the instruction budget ran out. This is normal for programs such as cat that never halt.
- `output_limit`: the output cap was reached.
- `fault`: an invalid state, such as an instruction value outside 33..126.
- `syntax_error`: rejected before running.
- `timeout`: the wall-clock limit was exceeded, or the CPU-time limit was reached.
- `memory_limit`: the process exceeded the resident-memory limit (512 MiB by default) and was killed.
- `crash`: the worker exited abnormally.
- `rejected`: input too large, or not single-byte text.

Metrics shown as "unavailable" were not measured on this platform. They are not zero.
