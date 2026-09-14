# CLI Automation Contract — Machine-Readable Output

**Applies to:** `psd` / `psd-timelapse` (`modules/root_cli_main_entry.py`), task P1-02.
**Audience:** CI runners and automation. Parse this contract; never scrape prose.

## 1. Output channels

- **stdout** — every payload a machine consumes: success JSON and the error envelope.
- **stderr** — nothing owned by the CLI. Logs go to the XDG state log file, never to stdout.
- Prose diagnostics (`Manifest written to: …`, `Error: …`) are human-only and are never
  emitted when JSON mode is active for that invocation.

## 2. JSON mode

JSON mode is active for an invocation when either:

1. `-j` / `--json` appears anywhere in the arguments (`inspect`, `debug inspect`), or
2. the command is `job` (every subcommand already prints JSON), or the `system` alias is
   used for a `job` subcommand (`system status` ≡ `job status`). `system run` forwards to
   `render`, so it is not JSON mode unless `-j` is also passed.

## 3. Decision rule: errors get the envelope, successes are frozen

Failures in JSON mode print the shared envelope (§4). **Success payloads are not
reshaped**: no `"ok": true` key is appended to any existing command output, because adding
a key changes the byte-for-byte output that AC-1 determinism and current consumers already
depend on. A consumer decides success by `exit code == 0`, and treats a parseable
`{"ok": false, …}` document on stdout as the failure signal.

Consequences worth stating plainly:

- `exit 0` and a JSON document without an `ok` key = success (legacy payload shape).
- `exit != 0` in JSON mode = the last stdout document is the error envelope.
- Three commands exit non-zero while printing a legacy payload rather than an envelope,
  because they report an *absence* rather than a raised error: `job result` and `job cancel`
  print `{"result": null}` and `{"cancelled": false}` (exit `1`) respectively when there is
  nothing to report. `job retry` always prints a result object (exit 0 on success, exit 1 on
  failure or when retrying a non-terminal run), or emits the error envelope if an exception
  is raised during retry initialization.

## 4. Error envelope

Exactly one document on stdout, `indent=2`, key order fixed:

```json
{
  "ok": false,
  "error": {
    "code": "missing-file",
    "message": "/path/to/input.psd",
    "stage": null
  }
}
```

| Key | Type | Contract |
|---|---|---|
| `ok` | `false` | Constant on failure. Always present. |
| `error.code` | string | Taxonomy identifier; see §5. Stable across releases. |
| `error.message` | string | Actionable detail (path, invalid flag, underlying error text). Not stable — do not branch on it. |
| `error.stage` | string \| `null` | `PipelineStage` value when the failing error carries one, else `null`. |

The envelope's `error` object deliberately matches the per-run `error` object already
emitted inside `job result` / `render` payloads (`code`, `message`, `stage`).

## 5. Error codes

Codes come from taxonomy enums only — never a bare string at a raise site.

| Code | Source enum | Meaning | Exit |
|---|---|---|---|
| `usage-error` | `CliErrorCode.USAGE_ERROR` | Malformed arguments, missing operand, invalid `--stage`. | `2` |
| `unknown-command` | `CliErrorCode.UNKNOWN_COMMAND` | Unknown verb or subcommand. | `2` |
| `missing-file` | `CliErrorCode.MISSING_FILE` | Input path is not an existing regular file (CLI check or a `FileNotFoundError` from a surface). | `2` |
| `execution-failed` | `CliErrorCode.EXECUTION_FAILED` | Generic orchestrator/domain failure with no more specific CLI identifier. | `1` |
| `CONFIG_INVALID`, `INPUT_MISSING`, `INPUT_UNSUPPORTED`, `ACTIVE_JOB_CONFLICT`, `VALIDATION_FAILED`, `PLANNING_FAILED`, `ANIMATION_FAILED`, `COMPOSITING_FAILED`, `ENCODING_FAILED`, `CANCELED_BY_C[...]

`ScriptingError`, `AnimatorError`, `CompositorError`, `RendererError` and
`PipelineStateError` subclasses carry no code of their own, so they map to
`execution-failed`; a `PipelineStateError` that records a stage still populates
`error.stage`.

## 6. Per-command contract

| Command | JSON mode flag | Success keys (top level, stdout) | Error envelope | Possible error codes | Exit codes |
|---|---|---|---|---|---|
| `inspect <file.psd>` | `-j`, `--json` | `file`, `canvas`, `layers_count`, `layers`*, `classifications`* (*present per `-l`/`-c`/`-g`; no flag = both) | yes | `usage-error`, `missing-file`, `execution-failed` | `0`, `2`, `1` |
| `inspect … -g` (no `-j`) | — | prose (`debug inspect` prose geometry) | no | `usage-error`, `missing-file`, `execution-failed` | `0`, `2`, `1` |
| `manifest <file.psd>` | none (prose on stdout; JSON goes to files) | prose `Manifest written to: <path>` | no | `usage-error`, `unknown-command`, `missing-file`, `execution-failed` | `0`, `2`, `1` |
| `debug inspect <file.psd>` | `-j`, `--json` | `file`, `scene_size`, `scene_origin`, `document_rect`, `output_size` | yes | `usage-error`, `missing-file`, `execution-failed` | `0`, `2`, `1` |
| `debug mockup\|ui\|cursor` | none | prose frame paths | no | `usage-error`, `unknown-command`, `missing-file`, `execution-failed` | `0`, `2`, `1` |
| `render <file.psd>` | none (`-j` accepted only as the JSON-mode marker for errors) | `run_id`, `state`, `input_path`, `video_path`, `scripting_manifest_path`, `animator_manifest_path`, `total_frames`, `fps`, `error` | yes (on failure) | `usage-error`, `missing-file`, `execution-failed`, `SystemErrorCode.*` | `0`, `2`, `1` |
| `job status` | always | `state`, `percent`, `stage`, `message` | yes | `usage-error`, `unknown-command`, `execution-failed`, `SystemErrorCode.*` | `0`, `2`, `1` |
| `job progress [run-id]` | always | `run_id`, `stage`, `current`, `total`, `percent`, `message` | yes | `usage-error`, `unknown-command`, `execution-failed`, `SystemErrorCode.*` | `0`, `2`, `1` |
| `job result [run-id]` | always | result keys above, or `result: null` when no evidence exists | yes | `usage-error`, `unknown-command`, `execution-failed`, `SystemErrorCode.*` | `0`, `2`, `1` |
| `job retry [run-id]` | always | result keys above (same shape as `job result` on success) | yes | `usage-error`, `unknown-command`, `execution-failed`, `ACTIVE_JOB_CONFLICT`, `SystemErrorCode.*` | `0`, `2`, `1` |
| `job cancel [run-id]` | always | `cancelled` (compact JSON, single line) | yes | `usage-error`, `unknown-command`, `execution-failed` | `0`, `2`, `1` |
| `job config` | always | `width`, `height`, `fps`, `codec`, `crf`, `preset`, `pixel_format`, `output_dir`, `workspace_dir` | yes | `usage-error`, `unknown-command`, `execution-failed`, `CONFIG_INVALID`, `SystemErrorCode.*` | `0`, `2`, `1` |
| `init [target-dir]` | `-j` (success output is already JSON) | workspace-init result document from `run_init` | yes (with `-j`) | `usage-error`, `missing-file`, `execution-failed` | `0`, `2`, `1` |
| `bogus-command` | any | — | yes | `unknown-command`, `usage-error` | `2` |

Legacy aliases `system …`, `scripting parse|classify|validate|run-pipeline`,
`animator <file.psd>`, `compositor compose …` inherit the contract of the verb they
forward to; `system` is JSON mode except for `system run`. **Note:** `scripting` and `animator`
aliases drop `-j` on success (see §6.3 below), so they emit prose even when `-j` is passed.
Their failure paths do honour JSON mode because the mode is read from raw argv before aliasing.

### 6.3. Known deviation: alias success paths ignore `-j`

`scripting parse|classify|validate|run-pipeline` and `animator <file.psd>` drop the `-j` flag
before dispatch, so successful output is prose (e.g., `Parsed 1 layers from …`) even if the user
passed `-j`. Their failure paths honour JSON mode and emit the error envelope. Fixing this requires
preserving `-j` through alias dispatch, which is beyond the scope of P1-02.

## 7. Determinism guarantees (AC-1)

For a fixed input and fixture, repeated runs of a JSON-emitting command produce
byte-identical stdout:

- `json.dumps(..., indent=2)` with insertion-ordered dict literals — no set iteration.
- No timestamps, no run-local temp paths in `inspect -j`, `debug inspect -j`, `manifest`,
  `job status`, `job config`, `job result`.
- Paths echo the argument exactly as supplied (relative stays relative).

Regression coverage lives in `modules/cli/tests/` (`unit_cli_error_envelope.py`,
`unit_cli_entrypoint.py`, `integration_cli.py`).
