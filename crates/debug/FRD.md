# FRD — PSD Timelapse Debug

**Architecture:** this module follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Debug member (`psd-debug`, L2) owns the visual-debug composition surface: rendering mockup debug frames with safe-area overlays and optional contact sheets, isolated cursor overlay frames, and safe-area inspection audits. It is a first-class member with its own `DebugContainer` (AES505) that wires the composition capability, the Scripting and Animator aggregates, and the Compositor capabilities (Design Mockup, Interaction UI, and the CPU software rasterizer behind `IRasterizerProtocol` — carrying zero `psd-render` dependency).

```text
DebugContainer (AES505)
  +-- CapabilitiesDebugInspection   (PNG composition, safe-area grid, checkerboard)
  +-- DebugAggregateImpl            (frame staging, contact sheets, scene report)
  +-- ScriptingAggregate            (manifest staging)
  +-- AnimatorAggregate             (timeline staging)
  +-- Compositor capabilities: DesignMockup, InteractionUI, IRasterizerProtocol (CPU)
       |
       v
  DebugOrchestrator (DebugAggregate, AES402)
       |
       v
  CLI / API debug surface
```

## Functional Requirements

### FR-DEBUG-001: Debug Frame Rendering

**Description:** The Debug member renders diagnostic frames for visual debugging: mockup frames with safe-area overlays and optional contact sheet (`run_mockup`), pre-built scene mockup frames (`run_mockup_from_scene`), and isolated cursor overlay frames (`run_cursor`, `run_cursor_from_scene`). All frames are written to an XDG cache directory by default; an explicit output path is honoured unchanged.

#### Business Logic

- Frame rendering is a visual aid only; it never mutates production render output.
- A frame index outside the manifest range produces a domain validation error.
- No debug frame is written when the frame index is out of range.
- Default output goes to `$XDG_CACHE_HOME/psd-timelapse/debug/<subdir>/` and is swept before each new run; an explicit directory is used untouched so a caller never loses content.

#### Edge Cases

- A frame index outside the manifest range returns a domain error and no frame is written.
- A missing or unreadable PSD file returns a domain error.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IDebugInspectionProtocol` |
| Method | `compose_debug_frame`, `compose_cursor_frame` |
| Input | PSD path or cached `CompositedSceneVO`, optional frame index, optional output path/directory, optional contact-sheet flag. |
| Output | Rendered PNG frame(s) and optional `contact-sheet.png` on disk; exit code 0 on success. |
| Error | `DebugDomainError` for out-of-range frame index, invalid subdir, or unreadable inputs. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-DEBUG-001 | Run `RunMockup` with contact sheet | Frame PNG and `contact-sheet.png` both exist in the output directory |
| FR-DEBUG-001 | Run `RunCursor` with a valid PSD | Cursor overlay PNG(s) exist in the output directory |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Metric | 0 |

### FR-DEBUG-002: Debug Safe-Area Inspection

**Description:** The Debug member computes and prints 2.5D scene geometry metrics and safe-zone camera coordinate mapping for a given PSD file, supporting both prose and JSON output.

#### Business Logic

- The inspection reads the PSD root layers via the Compositor PSD loader utility and computes scene bounds and document viewport geometry.
- Output is human-readable by default; `as_json = true` produces a machine-readable JSON envelope (`DebugSceneReportVO`).
- No debug frame is written; the inspection is purely read-only.

#### Edge Cases

- A missing or unreadable PSD file returns a domain error.
- An empty PSD with no visible root layers returns a domain error when inferring scene bounds.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `DebugAggregate` |
| Method | `execute` (`DebugOperationVO::RunInspect`) |
| Input | PSD path, `as_json` flag. |
| Output | Geometry metrics (`DebugSceneReportVO`) printed to stdout (prose or JSON) and returned in `DebugResponseVO`; exit code 0 on success. |
| Error | `DebugDomainError` for unreadable PSD or empty layer set. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-DEBUG-002 | Run `RunInspect` with a valid PSD | Geometry metrics returned and printed, exit code 0 |
| FR-DEBUG-002 | Run `RunInspect` with `as_json = true` | JSON geometry envelope printed and returned, exit code 0 |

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
