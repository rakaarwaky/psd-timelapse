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
| Input | Command-line arguments (string array) |
| Output | Dispatched subcommand result |
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Event | None |
| Error | Exit non-zero with offending flag named |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Unknown subcommand | `cli --bogus` | Exit non-zero |
| Missing required argument | `cli render` without `--input` | Exit non-zero, flag named |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Render arguments (input path, output path, fps, preset) |
| Output | Render progress streamed to stdout |
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Event | None |
| Error | Exit non-zero when render already active |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| SIGINT during render | `cli render ...` + Ctrl+C | Worker joined, request id released |
| Cancel after terminal | `cli render ...` + cancel | Accepted, not refused |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | PSD input path |
| Output | Document metadata |
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Event | None |
| Error | Validation error for corrupt or empty documents |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Missing input path | `cli debug --input /missing.psd` | Rejected before any render planning |
| `.psb` file | `cli debug --input x.psb` | Unsupported extension rejected |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | PSD input path, output path |
| Output | Scripting manifest file |
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Event | None |
| Error | OSError for unwritable output dir, no partial file |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Valid PSD input | `cli manifest --input x.psd` | Manifest written atomically |
| Unwritable output dir | `cli manifest --output /no/where` | OSError, no partial file |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Mockup frame request |
| Output | Mockup frame image file |
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Event | None |
| Error | Degraded blank frame for missing design plane |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Valid mockup request | `cli debug --mockup` | Mockup frame image written |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | UI shell frame request |
| Output | UI shell frame image file |
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Event | None |
| Error | Degraded blank frame for missing shell plane |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Valid UI shell request | `cli debug --shell` | UI shell frame image written |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| Input | Subcommand name |
| Output | Success-payload key sets |
| Protocol | `ICLIProtocol` |
| Method | `execute` |
| Event | None |
| Error | Empty key set when no payload |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| `-j` alias used | `cli render -j ...` | JSON notice on stderr |
| Success payload available | `cli render ...` | Key sets reported |

#### Metric

| Target Metric | Value |
|---------------|-------|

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
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| DESIGN | UI and component layout | [DESIGN.md](DESIGN.md) |
