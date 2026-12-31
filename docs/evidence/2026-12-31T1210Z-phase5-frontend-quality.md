# Phase 5 — Frontend quality

Timestamp: 2026-12-31T12:10Z

## Objective
Add automated dashboard tests covering the program library, code editing, execution requests, input/output, validation results, benchmark history, API error states, and loading and timeout states. Run the frontend build and tests.

## Source files inspected
`web/src/App.tsx`, `web/src/api.ts`, `web/src/types.ts`, `web/vite.config.ts`, `web/tsconfig.json`.

## Tooling added
Vitest 2.1.9, jsdom 24, `@testing-library/react` 16, `@testing-library/user-event` 14, `@testing-library/jest-dom` 6, `@testing-library/dom` 10. Tests run in jsdom with `fetch` replaced by a route-based mock (`src/App.test.tsx`).

## Commands executed
```
npm install -D vitest@2 jsdom@24 @testing-library/react@16 @testing-library/user-event@14 @testing-library/jest-dom@6 @testing-library/dom@10
npx vitest run                      # 13 passed
npm run build                       # tsc --noEmit (includes tests) + vite build: succeeded
```

## Results (verified)
`src/App.test.tsx`: **13 passed, 0 failed.**

| Area | Tests | What is checked |
|---|---|---|
| Program library | 2 | list, read-only source and provenance, switching programs |
| Code editing and execution | 5 | library run sends `program_id` and `stdin_text`; output and steps shown; custom source is editable and sent as `source`; loading state (button disabled, "Running…"); timeout outcome shown as a warning with its error and "Steps: unavailable" |
| API error state | 1 | a 503 from `/api/run` shows the server's detail message |
| Validation results | 2 | pass table with per-case steps; mismatch shows the explanation and "mismatch found" |
| Benchmark history | 3 | list then detail (samples, environment, CPU "unavailable", export links with correct `fmt`); a new benchmark posts the chosen repeats and refreshes; history load failure shown |
| Experiments | 1 | saving a record posts title, program, and `benchmark_id: null` |

Build: `tsc --noEmit` clean, `vite build` produced `dist/`.

## Failures and corrections
- Route matching in the test mock used the first key that was a prefix of the URL. `/api/programs/cat` matched before `/api/programs/cat/validate`, and `/api/benchmarks` before `/api/benchmarks/<id>`. This produced three test errors (`Cannot read properties of undefined`). The defect was in the test harness, not the app. Fixed by choosing the longest matching prefix.
- The app itself crashes the React tree if a response has an unexpected shape (for example, a validation response without `reports`). The tests exercise only well-formed responses. This is a known robustness gap; see Limitations.

## Limitations (unverified)
- Tests use a mocked `fetch`. They do not exercise the real server or a real browser. The browser check in the earlier phase was manual and happened before the Phase 3–4 changes; it was **not repeated** in this phase.
- No accessibility audit (axe or similar) was run.
- No visual or layout tests.
- Malformed API responses are not handled gracefully; a shape mismatch throws during render.
- A real timeout (the 30 s client-side wait) was not tested; the timeout test uses a server-reported `timeout` status.

## Remaining work
- Add a React error boundary and validate response shapes before rendering.
- Add an end-to-end test against a running server.
- Run an accessibility audit.
