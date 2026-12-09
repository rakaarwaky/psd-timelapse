# BACKLOG — PSD Timelapse Debug

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-12-09

## Progress Overview

State: In progress — FR-DEBUG-001 and FR-DEBUG-002 are implemented. Current gate: `uv run --python 3.14 python -m pytest modules/debug/tests -q` → 52 passed (2026-12-09). Unit, integration, CLI acceptance, end-to-end, smoke, and dogfood suites cover the Debug member.

## Backlog Status

### FR-DEBUG-001: Debug frame rendering

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `run_ui`, `run_mockup`, `run_mockup_from_scene`, `run_cursor`, and `run_cursor_from_scene` stage manifests, render frames, and write optional contact sheets. Out-of-range frame indices raise a domain error before frame output. `unit_debug_composition.py`, `unit_debug_inspection.py`, `acceptance_debug_cli.py`, `e2e_debug.py`, and `integration_debug_render.py` are green. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-09 |

### FR-DEBUG-002: Debug safe-area inspection

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `run_inspect` reads PSD and animator geometry, prints prose or JSON metrics, and writes no debug frame. `acceptance_debug_cli.py` and `e2e_debug.py` verify the JSON envelope. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-09 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
