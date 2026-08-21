# FRD — CLI Developer Utility

**Status:** P0 developer utility

**Audience:** Developers and maintainers diagnosing the local pipeline.

## 1. System Overview

The CLI is a thin local surface over the existing Scripting, Animator, and System aggregates. It supports inspection, fixture diagnosis, manifest generation, and manual local pipeline runs. The CLI must not introduce alternate business logic or a second render controller.

## 2. Supported Commands

The executable entrypoint is `python modules/root_cli_main_entry.py` or the installed `psd-timelapse` script.

| Command | Purpose |
|---|---|
| `--help` | Print the complete usage block. |
| `scripting parse <file.psd>` | Print ordered parsed layer names. |
| `scripting classify <file.psd>` | Print layer classifications and reveal styles. |
| `scripting validate <file.psd>` | Print PSD dimensions and layer count. |
| `scripting run-pipeline <file.psd>` | Run Scripting manifest generation. |
| `animator <file.psd\|manifest.json>` | Generate an Animator manifest from a PSD or an existing Scripting manifest. |
| `compositor compose <file.psd> [--output path]` | Invoke the System controller for a complete local PSD-to-MP4 render. |
| `system run <file.psd> [--output path]` | Start and wait for one local sequential render. |
| `system status` | Print local System state and current progress. |
| `system progress [run-id]` | Print one run's progress snapshot. |
| `system cancel [run-id]` | Cancel the active run. |
| `system result [run-id]` | Print terminal run evidence. |
| `system retry [run-id]` | Retry the latest terminal run. |
| `system config` | Print validated local configuration. |
| `<file.psd>` | Use the default System render shorthand. |

The former queue-oriented `system config get|load|save`, `system jobs`, and stale Compositor `load`, `info`, and timeline commands are removed as part of the non-backward-compatible migration. No dead compatibility surface is retained.

## 3. Functional Requirements

### FR-001: Parse and validate arguments

The CLI shall show the actual usage block for help and missing command input, reject unknown commands and malformed subcommands with exit code `2`, verify regular input files before invoking an aggregate, and return a non-zero status for execution failures.

### FR-002: Delegate business operations

The CLI shall call Scripting, Animator, or System aggregates. It shall not duplicate parsing, classification, duration, sequencing, compositing, state-machine, or encoding logic. Complete PSD-to-MP4 execution shall use the already-implemented System controller.

### FR-003: Format diagnostic output

The CLI shall print human-readable diagnostics for Scripting and Animator operations and structured JSON for System state, progress, result, and configuration. Errors shall identify the operation category and preserve the underlying actionable message.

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
