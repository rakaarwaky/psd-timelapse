# BACKLOG — PSD Timelapse Debug

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-12-13

## Progress Overview

State: Done — FR-DEBUG-001 and FR-DEBUG-002 are ported to Rust (`psd-debug`, L2) with zero `psd-render` dependency (reaching the CPU `IRasterizerProtocol` implementation through `psd-compositor`'s `CompositorContainer`). Contract, unit, integration, acceptance, dogfood, end-to-end, smoke, and benchmark suites cover the Debug member.

- **Known AES404 gap (documented)**: `src/utility_debug_visualizer.rs` remains in-crate under `crates/debug/src/`, matching `modules/debug/src/utility_debug_visualizer.py` per migration plan §3/§9. Moving per-feature `utility_*` files into `crates/shared` is deferred and tracked workspace-wide. It imports `taxonomy` only (AES201 #5 compliant).

## Backlog Status

### FR-DEBUG-001: Debug frame rendering

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `RunMockup`, `RunMockupFromScene`, `RunCursor`, `RunCursorFromScene`, and `ResolveDebugDir` stage manifests, render frames with safe-area overlays, and write optional contact sheets (`contact-sheet.png`). Out-of-range frame indices return `DebugDomainError::Validation` before frame output. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-DEBUG-002: Debug safe-area inspection

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `RunInspect` loads PSD root layers, computes scene bounds and document viewport geometry, and returns/prints `DebugSceneReportVO` in prose or JSON without writing debug frames. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
