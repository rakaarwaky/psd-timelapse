# FRD — CLI Developer Utility

**Audience:** Developers and maintainers diagnosing the local pipeline.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## References

[1]: ../../PRD.md "Product scope and local CLI surface"

[2]: ../../modules/root_cli_main_entry.py "Actual CLI dispatcher and usage block"

[3]: ../../README.md "Developer onboarding and command examples"

## 1. System Overview

The CLI is a thin local surface over the existing Scripting, Animator, and System aggregates. It supports inspection, fixture diagnosis, manifest generation, and manual local pipeline runs. The CLI must not introduce alternate business logic or a second render controller.

### 2. Supported Commands
The executable entrypoint is `python modules/root_cli_main_entry.py` or the installed `psd-timelapse` console script.

Format: `psd-timelapse <command> [args] [--flags]`

| Command | Purpose | Flags / Options |
|---|---|---|
| `--help`, `-h` | Print the complete usage block. | — |
| `render <file.psd>` | Full pipeline render (PSD -> MP4) through System controller. | `-o, --output <path>`, `--config <path>` (JSON render config; default is auto-discover) |
| `inspect <file.psd>` | Inspect PSD structure, layer list, classification, and geometry. | `-l, --layers`, `-c, --classify`, `-g, --geometry`, `-j, --json` |
| `manifest <file.psd>` | Generate Scripting and Animator manifests. | `-s, --stage <all\|scripting\|animator>`, `-o, --output <path>` |
| `debug mockup <file.psd>` | Render safe-area mockup audit frames. | `-f, --frame <int>`, `-o, --output-dir <dir>`, `--contact-sheet` |
| `debug ui <file.psd>` | Render transparent Photoshop UI shell frame. | `-f, --frame <int>`, `-o, --output <path>` |
| `debug cursor <file.psd>` | Render cursor trail and brush ring frame. | `-f, --frame <int>`, `-o, --output-dir <dir>` |
| `debug inspect <file.psd>` | Print 2.5D scene geometry metrics. | `-j, --json` |
| `job status` | Print local controller state and current progress. | — |
| `job progress [run-id]` | Print one run's progress snapshot. | — |
| `job cancel [run-id]` | Cancel the active run. | — |
| `job result [run-id]` | Print terminal run evidence. | — |
| `job retry [run-id]` | Retry the latest terminal run. | — |
| `job config` | Print validated local configuration. | — |
| `init [target-dir]` | Point `.psdtimelapse` and `.venv` in the target at the XDG directories (FR-005). | — |
| `studio` | Launch interactive terminal studio (TUI) (FR-006). | — |

Legacy module-prefixed commands (`system run`, `scripting parse`, `compositor compose`) are forwarded to the new verbs for backward compatibility.

The output dimensions, fps, codec, CRF, and pixel format are the certified locked output spec (PRD § 2.4). No CLI flag moves them.

## 3. Functional Requirements

### FR-CLI-001: Parse and validate arguments

- **Description**: The CLI shall show the actual usage block for help and missing command input, reject unknown commands and malformed subcommands with exit code `2`, verify regular input files before invoking an aggregate, and return a non-zero status for execution failures.
- **Input**: Command line arguments, optional flags.
- **Output**: Exit code, stdout diagnostics.
- **Business Rules**: The usage block shown is the real one from the dispatcher; unknown commands are rejected before any aggregate is constructed.
- **Edge Cases**: Empty argument list, unknown verb, missing required positional, malformed flag value.
- **Error Handling**: Exit code `2` for usage and input errors, `1` for execution failures; a message names the failing verb or flag.

The CLI shall show the actual usage block for help and missing command input, reject unknown commands and malformed subcommands with exit code `2`, verify regular input files before invoking an aggregate, and return a non-zero status for execution failures.

### FR-CLI-002: Delegate business operations

- **Description**: The CLI shall call Scripting, Animator, or System aggregates. It shall not duplicate parsing, classification, duration, sequencing, compositing, state-machine, or encoding logic.
- **Input**: User command verb plus arguments.
- **Output**: Delegate to the matching aggregate; no domain logic in the CLI.
- **Business Rules**: Full PSD-to-MP4 runs through the System controller; the `debug` verbs consume Compositor typed debug protocols, which keeps the CLI-to-Compositor direction auditable.
- **Edge Cases**: A verb that has no matching aggregate is a usage error, not an unhandled exception.
- **Error Handling**: Unknown-verb usage error, exit `2`, before any pipeline work.

The CLI shall call Scripting, Animator, or System aggregates. It shall not duplicate parsing, classification, duration, sequencing, compositing, state-machine, or encoding logic. Complete PSD-to-MP4 execution shall use the already-implemented System controller. The `debug` surface consumes Compositor capabilities through the typed debug protocols `DesignMockupProtocol`, `PhotoshopUIProtocol`, `InteractionUIProtocol`, and `CompositorDebugProtocol`; naming the protocols here keeps the CLI-to-Compositor dependency direction auditable.

### FR-CLI-003: Format diagnostic output

- **Description**: The CLI shall print human-readable diagnostics for Scripting and Animator operations and structured JSON for System state, progress, result, and configuration.
- **Input**: Operation category (Scripting, Animator, System, or Compositor debug).
- **Output**: Prose diagnostic line, or a JSON object for System and Compositor debug verbs.
- **Business Rules**: Error messages identify the operation category and preserve the underlying actionable text.
- **Edge Cases**: A zero-layer PSD, an unsupported extension, a missing config file.
- **Error Handling**: A non-zero exit code with an actionable error message; no silent success.

The CLI shall print human-readable diagnostics for Scripting and Animator operations and structured JSON for System state, progress, result, and configuration. Errors shall identify the operation category and preserve the underlying actionable message.

### FR-CLI-004: Emit the machine-readable error envelope in JSON mode

- **Description**: A JSON-emitting failure shall print exactly one envelope object to stdout and exit non-zero.
- **Input**: The JSON object `{ok, error: {code, message, stage}}` and the matching non-zero exit code.
- **Output**: The envelope is the single output on failure; the prose mode is unchanged on success.
- **Business Rules**: `code` comes from the domain error type, never a bare literal; `stage` is set only when the error carries one.
- **Edge Cases**: A failure before a run starts, a failure with no run, a failure that carries a `PipelineStage`.
- **Error Handling**: Exit non-zero, one envelope on stdout, no second JSON object, no added `ok: true` key on the success path.

When an invocation requests machine-readable output (`-j`/`--json`, or any `job`
subcommand), a failure shall print exactly one JSON envelope to stdout instead of the prose
`Error: …` line, and shall exit non-zero:

```json
{"ok": false, "error": {"code": "missing-file", "message": "/path/in.psd", "stage": null}}
```

`code` is drawn from `CliErrorCode` or `SystemErrorCode` — never a bare string literal at a
raise site — and `stage` is populated only when the failing error carries a
`PipelineStage`. Prose mode is unchanged, and success payloads stay byte-identical (no
`"ok": true` key is appended) so deterministic-output acceptance and existing consumers do
not regress. Exceptions raised before or around a run (including a `job cancel` with no
active run and a `job result` with no terminal evidence) produce the envelope; a run that
reaches a terminal state reports through the FR-007 result shape instead.

The envelope differs from the Web API failure body on purpose. The API returns
`{"error": {"code", "message", "stage"}}` with no `ok` key, because its HTTP status code already
carries the outcome; a CLI process has only an exit code plus stdout, so it states the outcome in
the body. See `modules/api/FRD.md` § 8. Each surface keeps its own shape and neither adopts the
other's.

### FR-CLI-005: Initialize the local workspace

- **Description**: `init [target-dir]` shall point the target workspace at the XDG data and virtualenv directories and record the two link names in the target .gitignore.
- **Input**: The target directory (defaults to the current working directory) and the XDG data/virtualenv locations.
- **Output**: Two symbolic link names written to the target .gitignore plus a JSON result object.
- **Business Rules**: The command delegates layout to the System controller; it never copies render data and never removes a real pre-existing directory.
- **Edge Cases**: An existing directory is reused; more than one positional argument is a usage error.
- **Error Handling**: Usage error naming `init [target-dir]` with exit `2`; the controller JSON result is printed verbatim.

`init [target-dir]` shall point one local workspace at the XDG directories: it links
`.psdtimelapse` to the XDG data directory and `.venv` to the XDG virtualenv when that virtualenv
exists, then lists both link names in the target's `.gitignore`. The target defaults to the current
working directory. The command delegates the layout to the System controller and prints the
controller's JSON result. It shall not copy render data and shall not remove a real pre-existing
directory: an existing directory is reused. More than one positional argument is a usage error
naming `init [target-dir]`, exit `2`.

### FR-CLI-006: Launch the interactive studio

- **Description**: `studio` shall open the menu loop that dispatches to the same typed command surfaces the classic verbs use.
- **Input**: Each menu pass and the current PSD path.
- **Output**: One numbered choice per pass, and the loop ends on `0`, `q`, or an empty answer.
- **Business Rules**: The studio reaches the System controller through the same command surfaces the classic verbs use; it adds no parsing, classification, timeline, compositing, or encoding behavior of its own.
- **Edge Cases**: An unknown choice re-prompts without losing the current PSD.
- **Error Handling**: An unknown choice is reported and the loop continues; the entrypoint with no arguments launches the studio.

`studio` shall open the menu loop. Each pass prints the current PSD, the output layout in force,
and the choice list, then dispatches one numbered choice to the same typed command surfaces the
classic verbs use: full render, Scripting manifest, Animator manifest, validate, classify, and
help. `0`, `q`, or an empty answer ends the loop; an unknown choice reports and re-prompts without
losing the current PSD. Running the entrypoint with no arguments launches the studio, so the guided
path and the scripted path reach one System controller. The studio shall not implement parsing,
classification, timeline, compositing, or encoding behavior of its own.

### FR-CLI-007: Publish the success payload shape

- **Description**: A JSON-emitting success command shall print a fixed top-level key set that a consumer can predict.
- **Input**: The pinned key set for each command listed in the FR-CLI-007 table.
- **Output**: A success payload that carries exactly the pinned keys, no more.
- **Business Rules**: The pinned sets are listed in the table above; `tests/unit_cli_error_envelope.py` pins every set and fails on any added, dropped, or renamed top-level key.
- **Edge Cases**: A command that has no JSON success payload (e.g. `manifest`).
- **Error Handling**: The command stays in prose mode; no JSON success payload is appended.

A JSON-emitting success command shall print a fixed top-level key set that a consumer can predict,
distinct from the FR-004 failure envelope (`ok`/`error`) and with no `"ok": true` key appended. The
pinned sets are:

| Command | Top-level keys |
| --- | --- |
| `inspect -j` | `file`, `canvas`, `layers_count`, and `layers`/`classifications` per the `-l`/`-c`/`-g`/default selection |
| `debug inspect -j` | `file`, `scene_size`, `scene_origin`, `document_rect`, `output_size` |
| `job status` / `system status` | `state`, `percent`, `stage`, `message` |
| `job progress` / `system progress` | `run_id`, `stage`, `current`, `total`, `percent`, `message` |
| `job cancel` / `system cancel` | `cancelled` |
| `job config` | `width`, `height`, `fps`, `codec`, `crf`, `preset`, `pixel_format`, `output_dir`, `workspace_dir` |
| `init` | The System controller's `init_workspace` result object (key set pinned by test) |
| `render` / `job result` | `run_id`, `state`, `input_path`, `video_path`, `scripting_manifest_path`, `animator_manifest_path`, `total_frames`, `fps`, `error` |

`manifest` writes files and prints human-readable progress, so it has no JSON success payload; a
rejected `-j` on it is an FR-004 usage failure. The legacy `scripting`/`animator` aliases keep prose
on success (FR-003) and emit the FR-004 envelope on failure; the CLI-02 deviation is surfaced with a
one-line stderr notice when `-j` is passed to an alias. `tests/unit_cli_error_envelope.py` pins every
set above and fails if a command adds, drops, or renames a top-level key.

## 4. Non-functional Requirements

The CLI must work locally without a remote account, JWT, SaaS service, or cloud storage. It must remain compatible with the repository's AES surface/root separation and must not become a second product controller.

### 5. Error Handling
| Scenario | Required behavior |
|---|---|
| `--help` | Print the usage block and exit `0`. |
| No arguments | Launch the interactive studio (FR-006); exit `0` on normal exit. |
| Missing input | Print `missing-file` and exit `2` before constructing an expensive pipeline. |
| Unknown command or subcommand | Print `unknown-command` and valid usage context; exit `2`. |
| PSD validation failure (zero layers, bad structure) | Print `validation-failed` with the underlying actionable error; exit `2`. |
| Malformed flag value | Print `execution-failed` with the underlying actionable error; exit `1`. |
| `job cancel` with no active run | Print `{"cancelled": false}`; exit `1`. |
| `--config` file missing | Print `missing-file` and exit `2`. |
| Config sets a locked field | Print a `usage-error` naming the field and the certified output spec; exit `2`. |
| SIGINT or SIGTERM during a render | Cancel the active run, record a `CANCELLED` result; exit `130`. A second signal force-exits. |
| Orchestrator failure | Print `execution-failed` with the underlying actionable error; exit `1`. |

The identifiers above (`missing-file`, `validation-failed`, `unknown-command`,
`execution-failed`, plus the `usage-error` log token) are the values of `CliErrorCode`
and are what FR-004 puts in `error.code`; `SystemControllerError` failures emit their
`SystemErrorCode` value instead.

### 6. Acceptance Criteria
| ID | Acceptance criterion |
|---|---|
| AC-001 | `--help` prints the actual usage block and exits `0`; a bare entrypoint launches the interactive studio (FR-006). The installed `psd-timelapse` entrypoint resolves to the local root entry. |
| AC-002 | Every supported command dispatches to the corresponding current aggregate contract; removed legacy commands fail explicitly. |
| AC-003 | Invalid files fail before expensive pipeline work starts and return a deterministic non-zero code. |
| AC-004 | CLI surfaces remain thin typed delegates with no duplicate product controller or remote-service initialization. |

### 7. Testing Strategy
Unit tests cover usage, command validation, error mapping, and typed surface formatting. Contract tests verify each surface accepts the current aggregate protocol. Integration tests boot the installed entrypoint and exercise diagnostic commands with the checked-in PSD fixture. The System real-fixture acceptance test remains the end-to-end render gate.

## References

[1]: ../../PRD.md "Product scope and local CLI surface"

[2]: ../../modules/root_cli_main_entry.py "Actual CLI dispatcher and usage block"

[3]: ../../README.md "Developer onboarding and command examples"

## API Contract

{...}

## Integration Points

{...}

## Test Scenarios

{...}

## Assumptions & Constraints

{...}

## Glossary

{...}
