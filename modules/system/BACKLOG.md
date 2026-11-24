# BACKLOG — System

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-24

## Progress Overview
Done: FR-SYSTEM-001..FR-SYSTEM-006 shipped and green — `pytest modules/system -q` → 95 passed at `22d5626` (2026-09-15).

## Roll-up Verification

| Row | State | Evidence |
| --- | --- | --- |
| `modules/system` | Done | `python3.14 -m pytest modules/system/tests -q --tb=short` → **129 passed, 14 skipped**. Executed with `PSD_RASTER_BACKEND=cpu` and a test-only EGL/GL loader shim for eager imports (no GPU path used). Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |

## Backlog Status

### FR-SYSTEM-001: Typed configuration and structured logging

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_system_configuration.py` green with 32 tests at `a282a44`. `prepare()` honours `output_dir`/`workspace_dir`. `unit_system_controller.py` green with 13 tests; terminal state and slot release are atomic via `_publish_terminal` (`f983641`).  Current gate: `python3.14 -m pytest modules/system/tests -q --tb=short` → 129 passed, 14 skipped; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SYSTEM-002: Local path management and run-state observability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_system_workspace_config_dirs.py` green with 5 tests. `unit_system_progress_terminal_state.py` green with 6 tests; `overall_percent` frozen at last active stage on terminal (`9f4385a`).  Current gate: `python3.14 -m pytest modules/system/tests -q --tb=short` → 129 passed, 14 skipped; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SYSTEM-003: Cancellation signaling

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_system_run_lifecycle.py` green with 19 tests (spawn rollback, per-stage timeouts, cancellation flush, `CLEANUP_FAILED`).  Current gate: `python3.14 -m pytest modules/system/tests -q --tb=short` → 129 passed, 14 skipped; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SYSTEM-004: Cleanup

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_orphan_cleanup.py` green with 9 tests; `smoke_orphan_cleanup.py` runs at import time (`SYSTEM-04` closed at `83e781e`).  Current gate: `python3.14 -m pytest modules/system/tests -q --tb=short` → 129 passed, 14 skipped; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SYSTEM-005: Retry support

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_system_pipeline_config.py` green with 9 tests; retry refused-window reduced from 257 ms to 5 ms (`f983641`).  Current gate: `python3.14 -m pytest modules/system/tests -q --tb=short` → 129 passed, 14 skipped; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
| In Progress | None |
| Risk | None |
| Updated | 2026-11-24 |

### FR-SYSTEM-006: Packaging metadata

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_system_packaging_metadata.py` green with 2 tests.  Current gate: `python3.14 -m pytest modules/system/tests -q --tb=short` → 129 passed, 14 skipped; CPU-backend sandbox test used a test-only EGL/GL loader shim for eager imports. Evidence commit: [ab2aab4](https://github.com/rakaarwaky/psd-timelapse/commit/ab2aab4474abe4a23bd5bbcf47eb7fef2b2f4c1a). |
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
