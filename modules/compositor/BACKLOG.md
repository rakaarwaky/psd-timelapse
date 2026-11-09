# BACKLOG — Compositor

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-10-11

## Progress Overview

Done: FR-001..FR-005 shipped and green — `pytest modules/compositor -q` → 266 passed across 17 committed test files at `ffeda22` (2026-09-18), up from the 206 across 16 files at `8eb12a9` (2026-09-15) and the 180 across 15 files at `fa19c37`. 12 benchmark tests across 6 files run outside the gate since `7950553`. All 10 FRD Test Scenarios carry named tests; the 16th suite, `unit_compositor_photoshop_ui_shell.py` (26 tests), landed with the merged WP-07 shell. `COMP-09` closed at `b3ba94a` (2026-09-17) — the per-frame plane cluster moved out of `agent_compositor_orchestrator.py` into `capabilities_compositor_frame_composition.py` behind `CompositorFrameCompositionProtocol`; the same row was re-opened and re-closed on 2026-10-11 when the file had grown back to 874 lines because `CompositorDebugAggregate` and `DebugAssetBundle` were re-attached to the agent, and that placement drew 14 forbidden-I/O, 1 forbidden-file-I/O and 10 forbidden-console AES405 findings. Both types now live in `capabilities_compositor_debug.py`; the agent is 309 lines and the only findings left on it are the 10 `State assignment outside __init__` run-lifecycle transitions (a checker gap, annotated at `agent_compositor_orchestrator.py:151`) and the repo-wide `Orchestrator has a single execution goal` check. Closed (2026-10-11): `CompositorDebugAggregate` in `capabilities_compositor_debug.py` now inherits both `CompositorDebugAggregateProtocol` and `ICompositorDebugProtocol`, clearing the `AES403 Capability implements no contract protocol` finding. One residual `AES502` remains on `contract_compositor_debug_aggregate.py`: the scanner requires the aggregate contract to be implemented by an `agent_*` file, but `AES405` forbids the filesystem I/O the aggregate owns, so the implementation must live in `capabilities_compositor_debug.py`. This rule collision is a documented scanner defect. `COMP-07` (P0, pipeline-already-running brick) closed at `a5fb0b0` with 3 regression tests in CI. `COMP-06` (X-M1/X-M2 cache bounding) closed — all five raster owners are byte-bounded and per-class. No open P0/P1 work in this module. Two visual-QA proxies remain unautomated (Photoshop-chrome proportions and bounded per-plane frame-to-frame delta, COMP-14); deferred items are COMP-02 (highlight easing) and COMP-13/15 (geometry cap consequence, cancellation-latency watchdog, post-v1.0). Known scanner defect (root `WS-20`): `lint-arwaky-cli scan .` reports AES601 `protocol_count_mismatch` at `modules/compositor/FRD.md` ("declares 9 requirements but 0 protocol classes"). The 10 compositor ABCs live in `modules/shared/src/compositor/contract_*.py`; the rule only counts classes inside `modules/<feature>/`, so the finding disappears when scanning `modules/` directly. Tracked upstream, no in-repo code fix.

## Backlog Status

### FR-COMPOSITOR-001: Interaction UI capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `regression_compositor_interaction_overlay_coords.py` and `regression_compositor_interaction_overlay_tracking.py` green inside the 180-test run at `b8a624d`; drag cursor rides the projected design center, reconciled and merged as `cd0e397` (PR #48, 2026-09-14). |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-COMPOSITOR-002: Photoshop UI capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Layer-name truncation now has one owner (`utility_photoshop_layers.py`, character cap via `LAYER_NAME_MAX_CHARS`); thumbnail cache keys on the source image; `photoshop_safe_area_geometry` returns non-inverted rects. `unit_compositor_photoshop_ui_safe_area.py` and `regression_compositor_ui_screen_fixed.py` green. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-COMPOSITOR-003: Design mockup capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Motion, reveal, clipping and layer order per manifest. `unit_compositor_design_mockup.py` green inside the 180-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-COMPOSITOR-004: Canvas mapping capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_compositor_canvas_mapping.py` and `regression_compositor_ui_canvas_scaling.py` green; `read_generated_manifests` now raises a structured `ValueError` naming the missing animator key. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-COMPOSITOR-005: Camera projection capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `unit_compositor_camera_projection.py` green inside the 180-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

### FR-COMPOSITOR-006: Canvas mapping capability (error contract)

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Capability-owned mapping errors block stage-2. `unit_compositor_canvas_mapping.py` covers invalid-dimension and round-trip rejection. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-18 |

### FR-COMPOSITOR-007: Compositor debug protocol

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CompositorDebugAggregate` now implements both `CompositorDebugAggregateProtocol` and `ICompositorDebugProtocol` in `capabilities_compositor_debug.py`. Residual `AES502` on `contract_compositor_debug_aggregate.py` documented as a scanner rule collision. |
| In Progress | None |
| Risk | None |
| Updated | 2026-10-11 |

### FR-COMPOSITOR-008: Compositor frame composition

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | The per-frame plane cluster lives in `capabilities_compositor_frame_composition.py` behind `CompositorFrameCompositionProtocol`; `agent_compositor_orchestrator.py` is 283 lines, 377 compositor + system tests green. |
| In Progress | None |
| Risk | None |
| Updated | 2026-10-11 |

### FR-COMPOSITOR-009: Camera projection (focus tracking and safe-zone clamping)

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `SAFE_ZONE_FIT_FACTOR` = 0.92, `SAFE_ZONE_MARGIN_PX` = 24. `unit_compositor_camera_projection.py` green inside the 180-test run. |
| In Progress | None |
| Risk | None |
| Updated | 2026-09-15 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD.md | Functional requirements specification | [FRD.md](FRD.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
