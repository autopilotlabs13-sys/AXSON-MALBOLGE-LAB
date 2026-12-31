# Phase 0 — Preservation

Timestamp: 2026-12-31T12:10Z (local 17:40 +05:30)

## Objective
Confirm the starting state, take a backup outside the repository, and make no change that discards user work.

## Source files inspected
- Whole repository tree (`git ls-files`, `git status`).

## Commands executed
```
git status --short            # clean at start
git rev-parse --short HEAD   # 7afe463
git branch --show-current    # main
rsync -a --exclude .venv --exclude web/node_modules <repo>/ ../backups/axson-malbolge-lab-20261231T115721Z/
```

## Results (verified)
- HEAD is `7afe463 Initial commit: Malbolge interpreter, runtime, benchmarks, dashboard` on `main`. Working tree was clean.
- Backup created at `../backups/axson-malbolge-lab-20261231T115721Z` (784 KB, excludes `.venv` and `node_modules`). It is outside the repository.
- No reset, force-push, or discard was performed. No remote was contacted to push.

## Changes made
None to project files in this phase.

## Failures
None.

## Limitations
- The backup excludes `.venv` and `web/node_modules`, which are reproducible from `pyproject.toml` and `package.json`.
- The earlier scratch-level `research/` folder (outside the repository) was left in place.

## Remaining work
Commit the Phase 1–7 changes after review. Nothing was committed in this phase.
