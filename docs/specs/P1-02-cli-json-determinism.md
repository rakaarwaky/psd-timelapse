# SPEC — P1-02: CLI Automation JSON Diagnostics

**Priority:** P1
**Task ID:** P1-02
**Branch:** `p1/cli-json-determinism`
**Module:** `modules/cli/`, root CLI entry

## Objective (PRD P1.2)

Make CLI diagnostics usable by machines: `scripting parse/classify`, `manifest`,
`animator`, `inspect`, and `job status/progress/result/config` must emit
**deterministic, structured JSON** with stable keys and machine-readable error
codes, so CI runners and automation can parse them without scraping prose.

## Verified state (orchestrator, 2026-09-14)

- `inspect -j`, `manifest` output: **already deterministic** (double-run diff empty,
  no timestamps in manifests). Happy path needs no work.
- **GAP:** error paths ignore JSON mode —
  `inspect /nonexistent.psd -j` prints `Error: missing-file - ...` (prose, exit 2);
  `job result badid -j` prints `Error: execution-failed - ...` (exit 1).
  So the real scope = error envelope + machine contract doc + regression tests.

## Acceptance criteria

- AC-1: Every JSON-emitting CLI command produces byte-stable output for a fixed
  input+fixture (run twice, diff empty). No timestamps, no set-iteration order,
  no absolute paths that vary per machine (use the given/derived path verbatim).
- AC-2: A shared, documented error envelope on failure:
  `{"ok": false, "error": {"code": "...", "message": "...", "stage": "..."}}`
  with the code drawn from the existing taxonomy enums (`SystemErrorCode`,
  `ScriptingError`, `AnimatorError`, `CompositorError`, `RendererError`, `CliError`)
  — never a bare traceback on stdout when `-j`/JSON mode was requested.
- AC-3: Non-zero exit code accompanies `ok:false`; `ok:true` implies exit 0.
- AC-4: A short machine-contract doc: `docs/cli-automation.md` listing each
  command, its JSON schema (top-level keys), and possible error codes.
- AC-5: Regression tests assert determinism + envelope for at least
  `inspect -j`, `manifest`, and one error case (missing file).

## Scope constraints

- Surface layer only: format and delegate; do not reimplement pipeline logic.
- Do not change human-readable output defaults — JSON is opt-in (`-j`/`--json`)
  except for `job` subcommands which already print JSON.
- Do not add new dependencies.
- No `type: ignore` / `noqa`.
- Leave changes uncommitted.

## Validation

```bash
.venv/bin/python modules/root_cli_main_entry.py inspect fixtures/sycan-pants.psd -j > /tmp/a.json
.venv/bin/python modules/root_cli_main_entry.py inspect fixtures/sycan-pants.psd -j > /tmp/b.json
diff /tmp/a.json /tmp/b.json   # must be empty
.venv/bin/python -m pytest modules/cli -q
ruff check modules/cli
```
