# FRD — PSD Timelapse Debug

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Debug module owns the visual-debug composition surface: rendering a single transparent Photoshop UI shell frame, mockup debug frames with safe-area overlays and optional contact sheets, isolated cursor overlay frames, and safe-area inspection audits. It is a first-class member with its own `DebugContainer` (AES505) that wires the composition capability, the scripting and animator aggregates, and three compositor capabilities (Design Mockup, Photoshop UI, Interaction UI) together.

```text
DebugContainer (AES505)
  +-- CapabilitiesDebugInspection   (I/O owner: json, shutil, PIL, console)
  +-- DebugAggregateImpl            (frame composition, contact sheets)
  +-- ScriptingContainer.orchestrator
  +-- AnimatorContainer.orchestrator
  +-- Compositor capabilities: DesignMockup, PhotoshopUI, InteractionUI
       |
       v
  DebugOrchestrator (DebugAggregate, AES402)
       |
       v
  DebugCommand (CLI surface)
```

## Functional Requirements

### FR-DEBUG-001: Debug Frame Rendering

**Description:** The Debug module renders diagnostic frames for visual debugging: a single transparent Photoshop UI shell frame (`run_ui`), mockup frames with safe-area overlays and optional contact sheet (`run_mockup`), and isolated cursor overlay frames (`run_cursor`). All frames are written to an XDG cache directory by default; an explicit output path is honoured unchanged.

#### Business Logic

- Frame rendering is a visual aid only; it never mutates production render output.
- A frame index outside the manifest range produces a domain error.
- No debug frame is written when the frame index is out of range.
- Default output goes to `$XDG_CACHE_HOME/psd-timelapse/debug/<subdir>/` and is swept before each new run; an explicit directory is used untouched so a caller never loses content.

#### Edge Cases

- A frame index outside the manifest range raises a domain error and no frame is written.
- A missing or unreadable PSD file raises a domain error at the CLI boundary.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IDebugInspectionProtocol` |
| Method | `run_ui`, `run_mockup`, `run_mockup_from_scene`, `run_cursor`, `run_cursor_from_scene` |
| Input | PSD path, optional frame index, optional output path/directory, optional contact-sheet flag. |
| Output | Rendered PNG frame(s) on disk; exit code 0 on success. |
| Error | Domain error for out-of-range frame index; I/O error for unreadable inputs. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-DEBUG-001 | Run `debug ui` with a valid PSD and frame index | One transparent PNG exists at the output path, exit 0 |
| FR-DEBUG-001 | Run `debug mockup` with contact sheet | Frame PNG and contact-sheet PNG both exist in the output directory |
| FR-DEBUG-001 | Run `debug cursor` with a valid PSD | One cursor overlay PNG exists in the output directory |
| FR-DEBUG-001 | Run `debug ui` with an out-of-range frame index | Domain error raised, no file written |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-DEBUG-002: Debug Safe-Area Inspection

**Description:** The Debug module prints 2.5D scene geometry metrics and safe-zone camera coordinate mapping for a given PSD file, supporting both prose and JSON output.

#### Business Logic

- The inspection reads the PSD via the Scripting aggregate and the animator manifest via the Animator aggregate.
- Output is human-readable by default; `--json` produces a machine-readable JSON envelope.
- No debug frame is written; the inspection is purely read-only.

#### Edge Cases

- A missing or unreadable PSD file raises a domain error at the CLI boundary.
- An PSD with no animator manifest produces a warning and an empty geometry report.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IDebugInspectionProtocol` |
| Method | `run_inspect` |
| Input | PSD path, `as_json` flag. |
| Output | Geometry metrics printed to stdout (prose or JSON); exit code 0 on success. |
| Error | Domain error for unreadable PSD or missing manifest. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-DEBUG-002 | Run `debug inspect` with a valid PSD | Geometry metrics printed to stdout, exit 0 |
| FR-DEBUG-002 | Run `debug inspect -j` with a valid PSD | JSON geometry envelope printed to stdout, exit 0 |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `DebugOrchestrator` |
| Aggregate | `DebugAggregate` |
| Method | `execute` |
| Request | `DebugRequestVO` |
| Response | `DebugResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
