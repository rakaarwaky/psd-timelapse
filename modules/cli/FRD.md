# FRD — CLI Developer Utility

**Status:** P0 developer utility

**Audience:** Developers and maintainers diagnosing the local pipeline.

## 1. System Overview

The CLI is a thin local surface over the existing Scripting, Animator, and System aggregates. It supports inspection, fixture diagnosis, manifest generation, and manual local pipeline runs. The CLI must not introduce alternate business logic or a second render controller.

## 2. Supported Commands

The executable entrypoint is `python modules/root_cli_main_entry.py` or the installed `psd-timelapse` console script.

Format: `psd-timelapse <command> [args] [--flags]`

| Command | Purpose | Flags / Options |
|---|---|---|
| `--help`, `-h` | Print the complete usage block. | — |
| `render <file.psd>` | Full pipeline render (PSD -> MP4) through System controller. | `-o, --output <path>`, `--fps <int>`, `--crf <int>` |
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
| `init [target-dir]` | Initialize `.psdtimelapse` direct symlink to XDG data directory. | — |
| `studio` | Launch interactive terminal studio (TUI). | — |

Legacy module-prefixed commands (`system run`, `scripting parse`, `compositor compose`) are forwarded to the new verbs for backward compatibility.

## 3. Functional Requirements

### FR-001: Parse and validate arguments

The CLI shall show the actual usage block for help and missing command input, reject unknown commands and malformed subcommands with exit code `2`, verify regular input files before invoking an aggregate, and return a non-zero status for execution failures.

### FR-002: Delegate business operations

The CLI shall call Scripting, Animator, or System aggregates. It shall not duplicate parsing, classification, duration, sequencing, compositing, state-machine, or encoding logic. Complete PSD-to-MP4 execution shall use the already-implemented System controller.

### FR-003: Format diagnostic output

The CLI shall print human-readable diagnostics for Scripting and Animator operations and structured JSON for System state, progress, result, and configuration. Errors shall identify the operation category and preserve the underlying actionable message.

### FR-004: Emit the machine-readable error envelope in JSON mode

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
not regress. `docs/cli-automation.md` is the authority for the full per-command contract.

## 4. Non-functional Requirements

The CLI must work locally without a remote account, JWT, SaaS service, or cloud storage. It must remain compatible with the repository's AES surface/root separation and must not become a second product controller.

## 5. Error Handling

| Scenario | Required behavior |
|---|---|
| `--help` | Print the usage block and exit `0`. |
| Missing command | Print the usage block and exit `2`. |
| Missing input | Print `missing-file` and exit `2` before constructing an expensive pipeline. |
| Unknown command or subcommand | Print `unknown-command` and valid usage context; exit `2`. |
| Orchestrator failure | Print `execution-failed` with the underlying actionable error; exit `1`. |

The identifiers above (`missing-file`, `unknown-command`, `execution-failed`, plus the
`usage-error` log token) are the values of `CliErrorCode` and are what FR-004 puts in
`error.code`; `SystemControllerError` failures emit their `SystemErrorCode` value instead.

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | `--help` and missing command show the actual usage block; the installed `psd-timelapse` entrypoint resolves to the local root entry. |
| AC-002 | Every supported command dispatches to the corresponding current aggregate contract; removed legacy commands fail explicitly. |
| AC-003 | Invalid files fail before expensive pipeline work starts and return a deterministic non-zero code. |
| AC-004 | CLI surfaces remain thin typed delegates with no duplicate product controller or remote-service initialization. |

## 7. Testing Strategy

Unit tests cover usage, command validation, error mapping, and typed surface formatting. Contract tests verify each surface accepts the current aggregate protocol. Integration tests boot the installed entrypoint and exercise diagnostic commands with the checked-in PSD fixture. The System real-fixture acceptance test remains the end-to-end render gate.

## References

[1]: ../../PRD.md "Product scope and local CLI surface"

[2]: ../../modules/root_cli_main_entry.py "Actual CLI dispatcher and usage block"

[3]: ../../README.md "Developer onboarding and command examples"
