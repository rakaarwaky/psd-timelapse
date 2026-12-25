# BACKLOG — Compositor (`psd-compositor`)

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-13

## Progress Overview

`crates/compositor` (`psd-compositor`, L2) is now an **EffectCraft-only capability adapter** for the System job pipeline. The legacy standalone CPU/GPU rasterizer surface — scene VOs (`taxonomy_compositor_scene_vo.rs`), warp math (`taxonomy_compositor_warp_vo.rs`), Photoshop blend-mode pixel mixing (`taxonomy_compositor_blend_vo.rs`), silhouette/reveal LRU caches (`taxonomy_compositor_cache_vo.rs`), and the design-mockup frame-request VOs (`DesignMockupFrameRequest`, `PhotoshopChromeLayout`, `PhotoshopLayerRow`, `SceneSpaceVO`, `MotionKeyframeIndex` and its helpers) — has been removed. This change deletes 4 files outright, shrinks `taxonomy_design_mockup_vo.rs` to `texture_path_for`/`FloatRect`, and strips ~20 legacy types/fields/request builders from `taxonomy_compositor_vo.rs` and `taxonomy_compositor_preparation_vo.rs`.

The live pipeline is: `capabilities_compositor_runner::execute_preparation` → `drive_persistent_session` (setup / import / timeline / drag + brush keyframes / mask-reveal / camera / save) over `EffectcraftSession` → `.ecproj` persisted on disk. Downstream consumers (`crates/cli`, `crates/job`) call `CompositorRequestVO::prepare_scene` and read the `.ecproj`; nothing in the workspace uses `iter_frames`, `build_frame`, or `SceneFrame` anymore. `CompositorOperationVO` now carries only `PrepareScene`, `SetProgressCallback`, `Cancel`, `GetActive`, and `GetStage`.

In Progress: None. Blocked: None.

## Backlog Status

### FR-COMPOSITOR-004: Compositor Runner Capability

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CompositorCapability` behind `ICompositorProtocol` drives the EffectCraft pipeline (`prepare_scene`, `cancel`); `iter_frames`/`build_frame` removed with the legacy rasterizer surface in this PR. `PROGRESS_REPORT_INTERVAL` remains in `taxonomy_compositor_constant.rs` (asserted by the smoke test). |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-25 |

### FR-COMPOSITOR-EC-006: EffectCraft Session (Persistent Transport)

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `EffectcraftTransport::Fake` variant and `EffectcraftSession::with_fake_transport()` (plan `d77e51ff` PR4): in-memory state, `exec`/`batch`/`info`/`save`, unit tests (`tests/unit_compositor_fake_session.rs`). PR2 (`McpStdio`) and PR3 (`BridgeTcp`) transport backends merged. PR5 runner migration: `CompositorCapability` owns a `Mutex<EffectcraftSession>` (injected via `with_session`); `execute_preparation` drives setup/import/timeline/drag+brush keyframes/camera via `exec`/`info`/`save` (one save) then `close()`; `CompositorContainer` constructs the session and wires it (AES503). PR6: test suite migrated to `Fake` transport. PR7: `--effectcraft-transport` CLI flag + `EFFECTCRAFT_TRANSPORT` env var. PR8: `McpStdio` is now the default transport (`EffectcraftTransportConfig::default()`), the `effectcraft_mcp` Cargo feature flag has been removed, and `Subprocess` is used only on explicit selection (`--effectcraft-transport subprocess` / `EFFECTCRAFT_TRANSPORT=subprocess`) or automatic fallback when persistent `connect()` fails. |
| In Progress | None |
| Risk | Persistent path re-implements the Subprocess keyframe/import shapes inline (session has no ecproj-per-call); drift is bounded by the shared command ids and covered by `Fake` + `#[ignore]` CLI tests. |
| Updated | 2026-12-20 |

### FR-COMPOSITOR-EC-009: BridgeTcp Transport

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Added `EffectcraftTransport::BridgeTcp` to `EffectcraftSession`: TCP connect + HMAC-SHA256 challenge handshake, JSON-lines protocol. On connect/handshake/auth failure falls back to `McpStdio` with `tracing::warn!`. Token precedence: caller → `EFFECTCRAFT_CONTROL_TOKEN` env → `~/.config/effectcraft/control/<port>.token` file. IPv6 bracketed addrs not parsed (`host:port` only). |
| In Progress | None |
| Risk | Fallback emits `tracing::warn!` and connects `McpStdio` (or falls back to `Subprocess` in the runner if `effectcraft-cli` spawn fails). |
| Updated | 2026-12-20 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
