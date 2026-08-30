# Plan: scripting — Architect

**Save to:** `.agents/plans/todo-scripting-architect-20260830-000000.md`

## Summary

The `scripting` module is structurally sound against the AES 7-layer spec: naming is compliant, all four capabilities implement their shared contracts, the single agent implements `ScriptingAggregate`, dependency direction is unidirectional (root → agent → contract ← capabilities → utility, taxonomy at the base), and no inter-capability coupling exists. However, the review found **one CRITICAL correctness defect** (Python 2-style `except` syntax in `capabilities_psdtools_adapter.py` — a hard `SyntaxError` on Python ≥3.14 that blocks the entire module from importing), plus contract drift between `ScriptingAggregate` and its implementation, raw `ValueError` raised where domain error taxonomy exists, root-layer exposure of capability callables that bypasses the aggregate boundary, infrastructure behavior inside taxonomy (`XDGPaths.ensure_dirs`, wall-clock path naming), and a measurable orphan footprint (legacy constants, unused VOs, vestigial `sequencing` config contradicting the PRD's single-sequential model).

## Findings

### Layer Boundaries

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| LB-1 | 🟡 WARNING | Contract drift: `ScriptingAggregate.generate_manifest` lacks the `layer_visibility` parameter that `ScriptingOrchestrator.generate_manifest` implements and that `orchestrate()` relies on. Callers typed against the aggregate cannot pass visibility. | `modules/shared/src/scripting/contract_scripting_aggregate.py` vs `agent_scripting_orchestrator.py` | Add `layer_visibility: Mapping[str, bool] | None = None` to the abstract signature. |
| LB-2 | 🟡 WARNING | Root container exposes raw capability callables (`classify_layer`, `create_scripting_manifest`), letting surfaces (CLI) bypass the `ScriptingAggregate` boundary. Direct `load_psd_for_input`/writer calls also skip validation ordering guaranteed only by `orchestrate()`. | `root_scripting_container.py` → `ScriptingContainer` | Expose only `orchestrator` (plus adapters for diagnostics if needed); migrate CLI callers to aggregate methods. |
| LB-3 | 🟡 WARNING | Taxonomy contains infrastructure behavior: `XDGPaths.ensure_dirs()` performs `mkdir` side effects; `psd_output_dir()` and `OutputPaths.manifest_path()` embed wall-clock timestamps. Taxonomy must stay free of infrastructure. | `shared/common/taxonomy_xdg_paths_vo.py`, `taxonomy_scripting_vo.py:OutputPaths` | Move directory provisioning to Root; keep taxonomy as pure path/data definitions. |
| LB-4 | 🟡 WARNING | Capability raises plain `ValueError` for invalid layer bounds and unsupported extensions although domain errors `PsdValidationError` / `PsdParseError` exist and FR-001 mandates actionable, typed validation errors. | `capabilities_psdtools_adapter.py:_process_layers`, `validate_psd` | Raise `PsdValidationError` (bounds/extension), keep `PsdParseError` for corrupt input. |
| LB-5 | 🟢 INFO | Agent re-sorts layers by `z_layer` in `generate_timeline` although `PsdInputProtocol.load_psd_for_input` already guarantees bottom-to-top order — duplicated ordering semantics. | `agent_scripting_orchestrator.py:generate_timeline` | Trust adapter order (assert in debug) or delegate reordering to the capability. |

### Naming

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| NM-1 | ✅ PASS | All feature files comply with `layer_concern_role.py`; no forbidden `surface/`, `contract/`, `capabilities/` directories; layers live in filenames, not folders. | `modules/scripting/src/` | None. |
| NM-2 | 🟡 WARNING | Triple-named constants for identical values: `DEFAULT_WIDTH` / `DEFAULT_OUTPUT_WIDTH` / `VIDEO_WIDTH` (1080), `DEFAULT_HEIGHT` / `DEFAULT_OUTPUT_HEIGHT` / `VIDEO_HEIGHT` (1920), `DEFAULT_FPS` / `DEFAULT_FRAME_RATE` / `FPS` (30) — then re-aliased again in scripting constants. | `taxonomy_common_constant.py`, `taxonomy_scripting_constant.py` | Consolidate to one canonical name per concept; re-export aliases temporarily, then remove. |

### Orphan

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| OR-1 | 🟡 WARNING | Legacy constants unused within scripting scope: `OPPOSITE`, `AXIS_POOL`, `BACKGROUND_COVERAGE_THRESHOLD`, `RENDER_BACKEND_*`, `STATUS_*`, `PROJECT_KEY_PATTERN`, `DEFAULT_PROJECT_KEY`, `MANIFEST_HEADER`, `INTRO_DURATION`, `OUTRO_DURATION`, `HOLD_DURATION`, `DEFAULT_ACTION_DURATION`, `MIN_DURATION`, `MAX_DURATION`. FRD explicitly excludes legacy planning surfaces. Note: `LayerClassifier` hand-rolls alternation logic instead of using `OPPOSITE`. | `taxonomy_scripting_constant.py` | Repo-wide grep (animator/compositor/cli may consume); delete unused, or make classifier use `OPPOSITE`. |
| OR-2 | 🟡 WARNING | Unused VOs: `ProjectManifest`, `CoverageRatioVO`, `DirectionVO`, `LayerCountVO`, `LayerNameVO`, `AspectRatioVO` — exported but never consumed in the active pipeline. | `taxonomy_scripting_vo.py` | Verify cross-module usage, then delete dead domain language. |
| OR-3 | 🟡 WARNING | `TimelineConfigVO.sequencing` (`"STAGGERED"`, with `SEQUENTIAL`/`PARALLEL` semantics) is vestigial and contradicts the PRD single-sequential-job contract; `max_duration_seconds`, `canvas_width`, `canvas_height` are never read. | `taxonomy_scripting_vo.py:TimelineConfigVO` | Reduce to `fps` (or delete structurally unused fields) after grep verification. |
| OR-4 | 🟢 INFO | Unused fields: `PsdLayerDataVO.child_layers` / `effects` / `raw_reference`, `TimelineAction.target_position`, `ZLayer.TOP`. | `taxonomy_scripting_vo.py` | Remove after repo-wide check. |
| OR-5 | 🟢 INFO | Dead `LayerNameMapVO` branch in `_visibility_mapping` (protocol never passes it for visibility); `LayerNameMapVO.data` untyped (`dict`). | `capabilities_scripting_manifest_writer.py` | Drop the branch; type visibility as `Mapping[str, bool] | None`. |
| OR-6 | 🟢 INFO | `build_scripting_feature()` not referenced inside the module. | `root_scripting_container.py` | Verify system-container usage; delete if orphaned. |
| OR-7 | 🟢 INFO | `taxonomy_manifest_vo.py` is imported by `common/__init__.py` and the manifest writer but is absent from the provided file list. | `modules/shared/src/common/` | Confirm the file exists and exports `ScriptingManifest` / `LayerManifest`. |

### Scalability

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| SC-1 | 🟡 WARNING | `AdapterPsdTools` mixes PSD I/O, validation, pixel-geometry math (tight content bbox, PCA oriented extent), and caching — SRP strain; geometry helpers are already static/pure. | `capabilities_psdtools_adapter.py` | Extract `_layer_alpha`, `_tight_content_bbox`, `_oriented_extent`, `_extract_bbox`, `_sanitize_name` into `utility_scripting_geometry.py` (stateless standalone functions). |
| SC-2 | 🟡 WARNING | Module-global mutable `_PSD_OBJECT_CACHE` shared across all adapter instances; no reset hook — test isolation and lifecycle risk. | `capabilities_psdtools_adapter.py` | Add `clear_psd_object_cache()`; consider instance-scoped cache owned by the capability (permitted: capabilities own technical state). |
| SC-3 | 🟢 INFO | `build_scripting_orchestrator` parameters typed against concrete capabilities instead of protocols. | `root_scripting_container.py` | Type against `PsdInputProtocol`, `LayerClassifierProtocol`, `TimelineCalculatorProtocol`, `ManifestWriterProtocol`. |
| SC-4 | 🟢 INFO | `XDGPaths.ensure_dirs()` invoked both in `AdapterScriptingManifestWriter.__init__` and `ScriptingContainer.__init__` — duplicated provisioning side effects. | manifest writer + container | Provision directories once at Root only. |
| SC-5 | 🟢 INFO | Default manifest destination uses a fresh wall-clock-timestamped directory per call, while the docstring claims same-name files are overwritten — re-runs create new folders instead of overwriting. | `capabilities_scripting_manifest_writer.py:_default_manifest_file` | Align docstring with per-run layout, or resolve a stable per-PSD manifest path. |

### Data Flow

| # | Severity | Issue | Location | Recommendation |
|---|----------|-------|----------|----------------|
| DF-1 | ✅ PASS | Unidirectional flow, no import cycles: root → agent → contract ← capabilities → utility; shared taxonomy is the dependency floor; no feature → shared inversion. | all files | None. |
| DF-2 | ✅ PASS | Capabilities never import each other; agent depends only on contracts; manifest writer is the sole sanctioned side-effect owner (matches FRD assumption). | all files | None. |
| DF-3 | 🟢 INFO | Redundant double-write: `classify_layers` assigns `last_source[axis] = source_direction` immediately after `_resolve_source_direction` already stored it. | `agent_scripting_orchestrator.py` | Remove the outer assignment. |

## Violations

- 🔴 **CRITICAL — SyntaxError (Python 2 `except` syntax):** `capabilities_psdtools_adapter.py`, in `_tight_content_bbox` and `_oriented_extent`:
  ```python
  except AttributeError, IndexError, TypeError, ValueError:   # invalid in Python 3
  ```
  On `requires-python = ">=3.14"` this is a compile-time `SyntaxError`; the module cannot be imported and the entire Scripting pipeline (and everything downstream) fails. `lint-arwaky-cli` reported 0 violations because this is a language-level defect, not an AES rule breach. Immediate fix required.

## Action Items

- [x] 🔴 Fix `except` tuple syntax in `_tight_content_bbox` and `_oriented_extent` (2 sites) — blocks all execution.
- [x] 🟡 Add `layer_visibility` to `ScriptingAggregate.generate_manifest` (contract-first).
- [x] 🟡 Replace raw `ValueError` with `PsdValidationError` for invalid bounds / unsupported extension.
- [x] 🟡 Remove aggregate-bypass callables from `ScriptingContainer` after migrating CLI callers to `ScriptingAggregate`.
- [x] 🟡 Extract geometry helpers into `utility_scripting_geometry.py`; add `clear_psd_object_cache()`.
- [x] 🟡 Repo-wide grep, then delete legacy constants/VOs and vestigial `TimelineConfigVO` fields.
- [x] 🟢 Consolidate duplicate resolution/fps constant aliases.
- [x] 🟢 Move XDG directory provisioning to Root; fix redundant `last_source` write and dead `_visibility_mapping` branch.

## Severity

| Level | Meaning |
|-------|---------|
| 🔴 CRITICAL | Layering breach, security, data leak. Immediate fix. |
| 🟡 WARNING | Convention/perf/maintainability. Fix this cycle. |
| 🟢 INFO | Suggestion. Deferrable. |

## Checklist

- [x] Prerequisites read (ARCHITECTURE.md, PRD.md, FRD, AES layer rules from knowledge base)
- [x] Feature identified (`modules/scripting` + `modules/shared` scripting/common imports)
- [x] All 7 dimensions analyzed (naming, boundaries, capabilities, agent, orphan, scalability, data flow)
- [x] Severity categorized
- [x] Plan written (NEW issues + fixed code)
- [x] Saved to `.agents/plans/todo-scripting-architect-20260830-000000.md`

