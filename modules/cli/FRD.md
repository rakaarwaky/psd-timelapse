# FRD — CLI Transport Module

**Audience:** Engineers building the command-line surface over the scripting, system, animator, compositor, and renderer aggregates.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The CLI is a thin local surface over the existing Scripting, Animator, System, Compositor, and Renderer aggregates. It supports inspection, fixture diagnosis, manifest generation, and manual local pipeline runs. The CLI must not introduce alternate business logic or a second render controller.

## Functional Requirements

### FR-CLI-001: Parse and validate arguments

**Description:** The CLI entrypoint parses command-line arguments, validates them, and either dispatches a supported subcommand or exits with a structured error.

#### Business Logic

- Unknown subcommand → exit non-zero with an error message.
- Missing required argument → exit non-zero with the offending flag named.
- Valid argument set → dispatch to the matching agent method.

#### Edge Cases

- No arguments → print usage and exit non-zero.
- `-j` alias → write JSON to stderr as a notice.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Input | Command-line arguments (string array) |
| Output | Dispatched subcommand result |
| Error | Exit non-zero with offending flag named |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Unknown subcommand | `cli --bogus` run | Exits non-zero with error message |
| Missing required argument | `cli render` without `--input` | Exits non-zero with flag named |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Unknown-subcommand exits non-zero | 100% |

### FR-CLI-002: Render entrypoint

**Description:** The render subcommand dispatches one render run through the System controller and streams progress to stdout.

#### Business Logic

- SIGINT/SIGTERM cancels an active render.
- The non-daemon worker is joined before exit.
- The request id is released after cancellation.

#### Edge Cases

- Render already active → exit non-zero (refused).
- Cancel fired at t0 after terminal observed → accepted.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Input | Render arguments (input path, output path, fps, preset) |
| Output | Render progress streamed to stdout |
| Error | Exit non-zero when render already active |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| SIGINT during render | Worker joined | Request id released |
| Cancel after terminal observed | Retry fired | Accepted |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Active render jobs at cancel | 1 |

### FR-CLI-003: Inspect PSD

**Description:** The debug subcommand inspects a PSD file and reports document metadata without starting a render.

#### Business Logic

- Missing input path → rejected before any work.
- Unsupported extension → rejected.
- Document metadata → printed on success.

#### Edge Cases

- Corrupt document → stop with validation error.
- Empty PSD (zero layers) → stop with validation error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Input | PSD input path |
| Output | Document metadata |
| Error | Validation error for corrupt or empty documents |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `cli debug --input /missing.psd` | Debug run | Rejected before any render planning |
| `cli debug --input x.psb` | Debug run | Unsupported extension rejected |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Corrupt-document inspection errors | 0 silent |

### FR-CLI-004: Manifest generation

**Description:** The manifest subcommand writes the scripting manifest for a given PSD input.

#### Business Logic

- Output path must resolve inside configured directories.
- Manifest is written atomically (no partial file on failure).

#### Edge Cases

- Unwritable output dir → OSError, no partial file.
- Invalid input → rejected before manifest write.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Input | PSD input path, output path |
| Output | Scripting manifest file |
| Error | OSError for unwritable output dir, no partial file |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `cli manifest --input x.psd` | Manifest run | Manifest written atomically |
| `cli manifest --output /no/where` | Manifest run | OSError, no partial file |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Partial manifest files on failure | 0 |

### FR-CLI-005: Debug mockup frame

**Description:** The debug subcommand renders a mockup frame for inspection.

#### Business Logic

- Frame is composited from design planes.
- Output is a single image file.

#### Edge Cases

- Missing design plane → degraded blank frame.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Input | Mockup frame request |
| Output | Mockup frame image file |
| Error | Degraded blank frame for missing design plane |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `cli debug --mockup` | Debug run | Mockup frame image file written |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Missing design-plane debug frames | 0 |

### FR-CLI-006: Debug UI shell frame

**Description:** The debug subcommand renders a UI shell frame for inspection.

#### Business Logic

- Frame is composited from shell planes.
- Output is a single image file.

#### Edge Cases

- Missing shell plane → degraded blank frame.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Input | UI shell frame request |
| Output | UI shell frame image file |
| Error | Degraded blank frame for missing shell plane |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `cli debug --shell` | Debug run | UI shell frame image file written |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Missing shell-plane debug frames | 0 |

### FR-CLI-007: Success-payload key sets + alias `-j` stderr notice

**Description:** The CLI reports success-payload key sets per subcommand and writes the `-j` alias notice to stderr.

#### Business Logic

- Success-payload key sets are pinned per subcommand.
- `-j` writes JSON to stderr as a notice (not to stdout).

#### Edge Cases

- No success payload → empty key set reported.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Input | Subcommand name |
| Output | Success-payload key sets |
| Error | Empty key set when no payload |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `cli render -j ...` | Run with JSON alias | JSON notice written to stderr |
| `cli render ...` | Run with success payload | Success-payload key sets reported |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Success-payload key set reports | 100% of subcommands |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `CLIOperator` |
| Aggregate | `CLIAggregate` |
| Method | `execute` |
| Request | `CLIRequestVO` |
| Response | `CLIResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| DESIGN.md | UI and component layout | [DESIGN.md](DESIGN.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
