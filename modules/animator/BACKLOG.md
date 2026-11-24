# BACKLOG — Animator

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-24

## Progress Overview

Done: FR-ANIMATOR-001..FR-ANIMATOR-003 shipped and green — `pytest modules/animator -q` → 38 passed at `ddeba77` (2026-09-18). All 3 FRD Test Scenarios carry named tests and re-run green at `ddeba77`.

## Roll-up Verification

| Row | State | Evidence |
| --- | --- | --- |
| `modules/animator` | Done | `python3.14 -m pytest modules/animator/tests -q --tb=short` → **41 passed**. Executed with `PSD_RASTER_BACKEND=cpu` and a test-only EGL/GL loader shim for eager imports (no GPU path used). Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |

## Backlog Status

### FR-ANIMATOR-001: Drag path animator

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr001_drag_path.py` and `tests/unit_animator_paths.py` green inside the 38-test run at `ddeba77`.  Current gate: `python3.14 -m pytest modules/animator/tests -q --tb=short` → 41 passed; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-ANIMATOR-002: Brush path animator

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr002_brush_path.py` green inside the 38-test run; the reveal-window arithmetic behind it, `compute_reveal_frame_range`, gained `tests/unit_animator_timeline.py` (8 tests) when the clip-mask clamp landed (`9f4385a`), and the clamp flag now returns as a 3-tuple (`ba79c80`).  Current gate: `python3.14 -m pytest modules/animator/tests -q --tb=short` → 41 passed; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-ANIMATOR-003: Manifest writer

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `tests/acceptance_fr003_write_manifest.py` green inside the 38-test run, alongside `contract_animator.py`, `e2e_animator.py`, `integration_animator.py`, `smoke_animator.py` and `unit_animator_progress.py`.  Current gate: `python3.14 -m pytest modules/animator/tests -q --tb=short` → 41 passed; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
