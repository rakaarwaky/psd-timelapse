# Feature Backlog: Shared Contracts and Taxonomy

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Health: Ready for QA
Last Updated: 2026-09-17

## Current Condition

- Done: FR-001..FR-004 shipped and green — `pytest modules/shared -q` → 28 passed at `b8a624d` (2026-09-15), after SHARED-01 restored the module's own test collection.
- In Progress: None
- Blocked: None
- Next Action: No open Shared item; scenario evidence for shared contracts accrues in the consuming modules' audits (`COMP-01`, `RENDER-01`, `SYSTEM-01`).

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| SHARED-FR-001 | FR-001 | Define stable contracts | P0 | Done | Imported by every other module and conformance-checked in consumer suites (`contract_scripting.py`, `contract_animator.py`, `contract_compositor_import_surface.py`, `contract_renderer_import_surface.py`); FRD § 4 AC-001. | @raka | None | 2026-09-15 |
| SHARED-FR-002 | FR-002 | Define typed domain values | P0 | Done | `tests/unit_taxonomy_errors.py`, `unit_taxonomy_logging.py`, `unit_taxonomy_scripting_constant.py` and `unit_taxonomy_xdg_paths.py` are the 28 green tests at `b8a624d`. | @raka | None | 2026-09-15 |
| SHARED-FR-003 | FR-003 | Preserve manifest compatibility | P0 | Done | The manifest VOs are exercised loss-free through scripting's writer acceptance tests (`acceptance_fr004_write_manifest.py`); FRD § 4 AC-002. | @raka | None | 2026-09-15 |
| SHARED-FR-004 | FR-004 | Define controller state values | P0 | Done | Consumed by `modules/system`'s controller suite (42 green tests there); FRD § 4 AC-003. | @raka | None | 2026-09-15 |
| SHARED-01 | — | `pytest modules/shared` collected 0 tests, so the per-module command AGENTS.md documents ran no gate at all here | P0 | Done | Fixed by `23539d5` (PR #65, 2026-09-15): the module-level `[tool.pytest.ini_options]` in `modules/shared/pyproject.toml` is gone, the per-module command inherits the root pattern, and `pytest modules/shared -q` → 28 passed at `b8a624d`; before the fix an agent following AGENTS.md read the empty run as green. | @raka | None | 2026-09-15 |

## Blockers

None.

## Dependencies

None.

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | 28 functional tests green at `b8a624d` — the same command collected 0 before `23539d5`. |
| Type gate | Done | CI mypy covers `modules/shared/src`; the Lint gate now spans every source tree (root `WS-03` closed at `c418256`). |
| Scenario evidence | Deferred | The FRD declares no Test Scenarios section by design; evidence for shared contracts lives in the consuming modules' audits. |
| Docs | Done | [FRD.md](FRD.md) is specification-only; status lives in this file. |

## Deferred

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| SHARED-ANIM-01 | FR-003 | AnimatorManifestVO.camera_keyframes is always [] by the Animator orchestrator. The Animator FRD defines no camera behavior; camera projection belongs to the Compositor. Track for field removal or reassignment when the Compositor camera contract stabilizes. | P3 | Deferred | Recorded 2026-09-17; no code change. | @raka | None | 2026-09-17 |
| SHARED-COMP-01 | — | RasterizerProtocol added to modules/shared/src/renderer/contract_rasterizer_protocol.py; CompositorDebugInspection no longer imports the renderer implementation directly. | P2 | Open | Added by the compositor consolidation PR (refactor/compositor-rasterizer-protocol). The protocol is a pure ABC with one abstract method (rasterize(SceneFrame) -> Image); the concrete SoftwareRasterizerAdapter lives in modules/renderer. The compositor container wires the adapter. | @raka | None | 2026-09-18 |

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-15 | SHARED-01 fixed and merged (PR #65, `23539d5`) — per-module pytest collection restored | @raka |
| 2026-09-15 | 28 tests re-run green at `b8a624d` | @raka |
| 2026-09-15 | Migrated to backlog format v3; per-FR rows split from the lumped Done row | @raka |
| 2026-09-17 | SHARED-ANIM-01 recorded: camera_keyframes field tracker | @raka |
| 2026-09-18 | SHARED-COMP-01 recorded: RasterizerProtocol added to shared renderer contracts (compositor no longer imports renderer implementation directly) | @raka |
| 2026-09-16 | Merged-plan `X-A1` closed for the logging path: `common/taxonomy_logging_vo.py` is deleted — the `DegradingRotatingFileHandler` class, the env reads, the state-dir creation, the level resolution and the `get_logger()` accessor now live in `modules/system/src/capabilities_system_logging.py` behind `contract_logging_protocol.AppLoggerProtocol`, wired by `root_system_container.py` and opened by both `_entry` files. Shared keeps only the vocabulary in `common/taxonomy_logging_constant.py` plus the two statements that park a `NullHandler` on `psd_timelapse` and clear its `propagate` — the AES201-forced minimum documented in ARCHITECTURE.md § 12. `unit_taxonomy_logging.py` retargeted to the constants and the quarantine (no assertion dropped), `unit_taxonomy_purity_lock.py` added as the no-behaviour-in-taxonomy lock; `pytest modules/shared -q` 35 → 41 green | @raka |

## Scenario Evidence

{...}
