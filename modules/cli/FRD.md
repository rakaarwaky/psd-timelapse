# FRD — CLI Developer Utility

**Status:** P0 developer utility

**Audience:** Developers and maintainers diagnosing the local pipeline.

## 1. System Overview

The CLI is a thin local surface over existing module orchestrators. It is useful for inspection, fixture diagnosis, and manual pipeline runs, but the product's primary user surface is the local dashboard. CLI commands must delegate to existing contracts and must not introduce alternate business logic.

## 2. Supported Commands

The executable entrypoint is `python modules/root_cli_main_entry.py` or the installed `psd-timelapse` script.

| Command | Purpose |
|---|---|
| `scripting parse <file.psd>` | Print parsed layer names |
| `scripting classify <file.psd>` | Print layer classifications and reveal styles |
| `scripting validate <file.psd>` | Print PSD dimensions and layer count |
| `scripting run-pipeline <file.psd>` | Run scripting manifest generation |
| `animator <file.psd\|manifest.json>` | Generate or inspect animator manifest |
| `compositor compose <file.psd> [--output path] [--gpu]` | Invoke compositor surface |
| `compositor load <file.psd>` | Load compositor input for diagnosis |
| `compositor info <file.psd>` | Print compositor information |
| `system config get\|load\|save` | Inspect or update local configuration |
| `system status` | Print local system status |
| `system jobs` | Print currently exposed system job information; not a batch contract |
| `<file.psd>` | Use the default PSD shorthand path |

## 3. Functional Requirements

### FR-001: Parse and validate arguments

The CLI shall show usage for missing or invalid commands, verify input paths before invoking an orchestrator, and return a non-zero exit status for execution failures.

### FR-002: Delegate business operations

The CLI shall call Scripting, Animator, Compositor, or System orchestrators. It shall not duplicate classification, duration, compositing, state-machine, or encoding logic.

### FR-003: Format diagnostic output

The CLI shall print human-readable status or JSON where the command currently defines JSON output. Errors shall identify the failed operation and preserve the underlying actionable message.

## 4. Non-functional Requirements

The CLI must work locally without a remote account, JWT, SaaS service, or cloud storage. It must remain compatible with the repository's AES surface/agent separation and must not become a second product controller.

## 5. Error Handling

| Scenario | Required behavior |
|---|---|
| Missing command | Print usage and exit successfully for help, otherwise non-zero |
| Missing input | Print a file-not-found error and exit non-zero |
| Unknown subcommand | Print valid subcommands and exit non-zero |
| Orchestrator failure | Print operation context and the underlying error |

## 6. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | `--help` and missing command show the actual usage block |
| AC-002 | Each documented subcommand dispatches to the corresponding orchestrator |
| AC-003 | Invalid files fail before expensive pipeline work starts |
| AC-004 | CLI remains a thin developer surface and does not create parallel product logic |

## 7. Testing Strategy

Unit tests cover argument validation and formatting. Integration tests may invoke fixture commands, but the P0 product acceptance gate is the sequential controller integration test rather than a CLI-only test.

## References

[1]: ../../PRD.md "Product scope and primary local dashboard surface"

[2]: ../../modules/root_cli_main_entry.py "Actual CLI dispatcher and usage block"

[3]: ../../README.md "Developer onboarding"
