# DESIGN — CLI Surface

## Design Overview

The CLI surface is the local operator boundary for PSD Timelapse. A human or a script invokes `psd-timelapse` with one command and optional flags; the process constructs a fresh container, executes exactly one command, and exits. All subcommands share the same dispatch shape — parse argv, validate the requested file, run the typed aggregate, print a deterministic result — so a script can call any command the same way and a human gets the same answer from the classic form, the compatibility aliases, and the interactive studio. Results print to stdout as indented JSON for machine consumption and human-readable text for terminal reading; the two views agree because both come from the same typed response VOs. The surface owns only presentation: it builds request VOs, prints response VOs, and maps failures to a stable exit code plus a shared error envelope. Business logic and controller state live in the feature aggregates.

## Design Requirements

### DS-CLI-001: Entry-point and dispatch contract

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Default command | Classic path (`render`, `inspect`, `manifest`, `debug`, `job`, `init`, `studio`, `account`) | `entry.command` | One positional command plus flags; each dispatch handler owns its argument list |
| Unknown command | Unrecognized first positional | `entry.unknown` | `CliErrorCode.UNKNOWN_COMMAND` envelope, exit `2` |
| Compatibility aliases | `system <sub>`, `scripting <sub>`, `animator <file>`, `compositor compose <file>` map onto the classic handlers | `entry.alias` | Alias validation precedes dispatch; missing or extra positionals emit the classic usage string for the mapped handler |
| Help flag | `-h` or `--help` at top level | `entry.help` | Print the full `USAGE` block listing commands and flags, exit `0` |
| No arguments | Bare invocation | `entry.studio` | Launch the interactive studio (DS-CLI-005) |
| Extra positional | Second positional where one is expected | `entry.extra-positional` | `CliUsageError` naming the offending argument and the command's usage line, exit `2` |

### DS-CLI-002: Flag parsing and precedence

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Output flag | Destination path override | `flag.output` | `-o` / `--output <path>`; applies to `render`, `manifest`, `debug ui`, `debug cursor` |
| Inspect flags | Layer, classification, geometry views | `flag.inspect` | `-l` / `-c` / `-g` as independent booleans; `-j` for JSON form |
| Manifest stage | Select pipeline stage | `flag.stage` | `-s all\|scripting\|animator` (default `all`) |
| Debug frame | Target frame for debug renders | `flag.frame` | `-f <int>` (default `0`) |
| Config path | Render configuration file | `flag.config` | `--config <path>` or `--config=<path>`; precedence: explicit flag over `$PSD_TIMELAPSE_CONFIG`; absent value is `CliUsageError` |
| JSON mode | Machine-readable stdout | `flag.json` | `-j` / `--json`; implicitly on for `job` subcommands and `system` alias subcommands other than `run` |
| Unknown flag | Unrecognized `-` prefixed token | `flag.unknown` | `CliUsageError` naming the flag and the command usage, exit `2` |

### DS-CLI-003: Result envelope and exit codes

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Success | Command completes | `envelope.ok` | Exit `0`; human path prints summary text, JSON path prints `{"ok": true, ...}` |
| Render terminal | Render finishes but `result.completed` is false | `envelope.render-failed` | Exit `1`; JSON body still carries run evidence |
| Usage / validation | Bad arguments or missing file | `envelope.usage` | `CliUsageError` / `CliMissingFileError` → exit `2`; JSON body carries `error.code` |
| Controller failure | `SystemControllerError` raised by aggregate | `envelope.controller` | `DiagnosticsCommand` resolves taxonomy code, message, and stage; exit follows `CliExecutionError` mapping (`execution-failed`) |
| Unexpected failure | Any other exception | `envelope.generic` | Wrapped as `CliErrorCode.EXECUTION_FAILED`, exit `1` |
| Interactive error | Studio menu action raises a caught exception | `envelope.studio` | Print taxonomy code plus remediation hint; exit `1`, menu re-prompts |

### DS-CLI-004: Error taxonomy and remediation

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Usage error | Malformed arguments | `error.usage-error` | Message names the expected usage; remediation hint in studio path |
| Unknown command | First positional is not a dispatch key | `error.unknown-command` | Message names the unknown command; studio path prints hint |
| Missing file | Path operand does not exist or is not a file | `error.missing-file` | Message shows the path exactly as the CLI received it |
| Validation failed | Aggregate rejects the input | `error.validation-failed` | Wrapped from `PsdValidationError`; no stage field |
| Execution failed | Generic aggregate or pipeline failure | `error.execution-failed` | Stage populated when available (e.g. `PipelineStateError.stage`) |
| Active job conflict | Render already in progress | `error.ACTIVE_JOB_CONFLICT` | Studio hint directs the user to cancel first |

### DS-CLI-005: Interactive studio shell

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Banner | Studio header | `studio.banner` | Title "PSD Timelapse Interactive" framed with `=` rule; collapses to single line below 40 cols |
| Menu rows | Seven numbered actions plus exit | `studio.menu` | Row format: `N) LETTER description`; current PSD shown in row 2 and 3 subtitles |
| Session state | Current PSD retained across actions | `studio.session` | `SessionState.current_psd`; `_ensure_psd` reuses or re-asks |
| Progress bar | Live render progress | `studio.progress` | `rich.Progress` with bar, stage label, percent, elapsed; owned by studio (callback suppresses inline `\r` line) |
| Path completion | Readline tab completion | `studio.completion` | Directories and `*.psd` always complete; other files complete only once a dot is typed |
| Error display | Menu action failure | `studio.error` | `! {code}: {message}` plus dim `→ hint` line keyed on taxonomy enum |
| Cancellation | User declines confirmation | `studio.cancel` | `i Render cancelled.` and exit `0`; `q`/`quit`/`cancel`/`back` exit the studio |

### DS-CLI-006: Per-PSD output layout

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Default root | Workspace init | `output.xdg-root` | `~/.local/share/psd-timelapse/` (XDG data home) |
| Per-PSD dir | Render outputs for one PSD | `output.psd-dir` | `<psd-name>/` under the XDG root |
| Manifest | Scripting or animator manifests | `output.manifest` | `<psd-name>/manifest/` |
| Log | Run log | `output.log` | `<psd-name>/log/` |
| Video | Final MP4 | `output.video` | `<psd-name>/<name>.mp4` |
| Override | Explicit `-o` path | `output.override` | User path replaces the automatic location; studio confirms with green `→ label: path` |
| Workspace init | `.psdtimelapse` direct symlink | `output.workspace-init` | `init [target-dir]` creates the XDG layout plus a `.psdtimelapse` symlink and `.gitignore` entry |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
