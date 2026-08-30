# Plan: animator — Architect

**Save to:** `.agents/plans/todo-animator-architect-20260830.md`
**Scope reviewed:** `modules/animator/` (9 files) + `modules/shared/src/animator/` + consumed `modules/shared/src/common/` files.

## Summary

The `animator` feature is architecturally sound at the structural level: naming follows `layer_concern_role`, the import graph is strictly unidirectional (root → agent → contract ← capabilities → utility → taxonomy) with zero cycles, the agent implements the aggregate and depends only on contracts via constructor injection, capabilities implement protocols without inter-capability imports, and the composition root contains no business logic — consistent with the clean `lint-arwaky` scan (0 violations). The substantive findings are semantic rather than structural: one taxonomy-layer purity breach in shared/common (`XDGPaths` performs env access and filesystem side effects), mutable taxonomy value objects, an output-path idempotency/docstring mismatch in `ManifestWriter`, a zero-span reveal edge case that leaves brush/drag animations in their start state (violating FR-001/FR-002 end-state guarantees), builtin exceptions raised where taxonomy domain errors exist but are never used, and a significant orphan surface (unused errors, VOs, and ~40 constants, several of which appear to belong to scripting/compositor domains).

## Findings

### Layer Boundaries

| # | Severity | Issue | Location | Recommendation |
| --- | --- | --- | --- | --- |
| LB-1 | 🔴 CRITICAL | Taxonomy contains infrastructure mechanics: `os.environ` reads and `ensure_dirs()` performs `mkdir` side effects. ARCHITECTURE.md: taxonomy "must remain free from technical or infrastructure concerns" and "depends on nothing". | `modules/shared/src/common/taxonomy_xdg_paths_vo.py` | Extract env resolution + `ensure_dirs()` into `utility_common_xdg_paths.py` (stateless functions). Keep only a pure frozen VO / constants in taxonomy. Shared/common-owned, not animator-owned — fix once for all consumers. |
| LB-2 | 🟡 WARNING | `ScriptingManifest` / `LayerManifest` are mutable `@dataclass`; taxonomy value objects are defined as immutable data concepts. These flow Scripting → Animator → Compositor as the coordinate/timeline contract. | `modules/shared/src/common/taxonomy_manifest_vo.py` | `frozen=True`, `layers: tuple[LayerManifest, ...]`, `visible_range: tuple[int, int]` (already tuple). Requires coordinated change with Scripting module. |
| LB-3 | 🟢 INFO | `taxonomy_animator_constant.py` imports from `common.taxonomy_common_constant`. Strict reading of "Taxonomy depends on nothing" vs. practical intra-layer reuse of shared/common. | `modules/shared/src/animator/taxonomy_animator_constant.py` | Accept intra-layer common-taxonomy reuse as a documented AES exception, or inline the five re-exported values. No functional risk. |

### Naming

| # | Severity | Issue | Location | Recommendation |
| --- | --- | --- | --- | --- |
| NM-1 | 🟢 INFO | Concern naming style inconsistent between sibling protocols: verb phrase `animate_brush` vs. noun phrase `drag_path`. | `modules/shared/src/animator/contract_animate_brush_protocol.py` | Rename to `contract_brush_path_protocol.py` (aligns with `capabilities_brush_path.py` and `contract_drag_path_protocol.py`). Update the two import sites. |

### Orphan

| # | Severity | Issue | Location | Recommendation |
| --- | --- | --- | --- | --- |
| OR-1 | 🟡 WARNING | Domain errors defined but never raised: `BrushPathError`, `DragPathError`, `KeyframeInterpolationError`, `AnimatorManifestError`. Capabilities raise builtin `ValueError` / `FileNotFoundError` instead (see SC-2). Only `AnimatorError` and `TrajectoryGenerationError` are actually used. | `modules/shared/src/animator/taxonomy_animator_error.py` | Wire the domain errors into capabilities (preferred — fixes traceability simultaneously) or delete. |
| OR-2 | 🟡 WARNING | Six property VOs unreferenced anywhere in animator v0.1.0: `BrushSize`, `BrushPressure`, `BrushOpacity`, `DragSpeed`, `DragDistance`, `DragOffset`. Keyframes use raw floats per FRD glossary. | `modules/shared/src/animator/taxonomy_animator_vo.py` | Remove, or gate behind a documented P1+ need. Speculative taxonomy inflates the domain language. |
| OR-3 | 🟡 WARNING | ~40 constants unreferenced by animator code, several clearly foreign domains: `COMPLEXITY_*` / `COVERAGE_*` / `ASPECT_*` (scripting classification), `OFFSCREEN_*` / `CANVAS_CENTER_*` / viewport constants (compositor/canvas), `PRNG_*` (unused randomness — good for determinism, dead for code), `COLOR_*`, `HINT_*`, brush geometry factors. | `modules/shared/src/animator/taxonomy_animator_constant.py` | Audit cross-module consumers; relocate scripting/compositor constants to their own shared domain folders; delete the rest. Constants used only as literals elsewhere (see SC-1) don't count as consumers. |
| OR-4 | 🟢 INFO | `AnimatorManifestWriterProtocol` alias of `ManifestWriterProtocol` exported from both contract file and package `__init__`. | `contract_manifest_writer_protocol.py`, `shared/src/animator/__init__.py` | Drop the alias if no external consumer exists. |

### Scalability

| # | Severity | Issue | Location | Recommendation |
| --- | --- | --- | --- | --- |
| SC-1 | 🟡 WARNING | Agent dispatches on magic strings `"brush"` / `"drag"` / `"none"` while `ANIMATION_TYPE_BRUSH/DRAG/NONE` + `KNOWN_ANIMATION_TYPES` exist in taxonomy. Breaks traceability and open/closed extension for future animation types. | `agent_animator_orchestrator.py: calculate_timeline` | Use taxonomy constants (fixed code below). |
| SC-2 | 🟡 WARNING | Builtin exceptions instead of capability-owned domain errors: `BrushPathAnimator._validate_bounds` raises `ValueError` (FR-002 requires a *capability-owned* validation error); `ManifestWriter.read_scripting_manifest` raises `ValueError`/`FileNotFoundError` (FR-003 requires a validation error on schema mismatch). Error codes are not machine-diagnosable per P1 automation goals. | `capabilities_brush_path.py`, `capabilities_manifest_writer.py` | Raise `BrushPathError` / `AnimatorManifestError` (fixed code below). |
| SC-3 | 🟡 WARNING | `create_animator_manifest` docstring claims path `~/.local/share/psd-timelapse/<psd-stem>/manifest/animator-manifest.json` and "existing files are overwritten", but `XDGPaths.psd_output_dir()` appends a fresh `datetime.now()` timestamp per call → each run creates a new `<stem>-<ts>/` directory; nothing is ever overwritten. Non-idempotent and doc-vs-behavior mismatch. | `capabilities_manifest_writer.py: create_animator_manifest` | Pass a run-scoped timestamp (owned by the System controller run context) into `psd_output_dir(psd_stem, timestamp=...)` so Scripting and Animator manifests land in the same run folder; fix the docstring. |
| SC-4 | 🟢 INFO | `if/elif` dispatch over `animation_type` in the agent. Adding a P3 animation mode requires editing the orchestrator. | `agent_animator_orchestrator.py` | Optional: registry `{ANIMATION_TYPE_X: protocol}` resolved from injected dependencies. Defer until a fourth type exists. |
| SC-5 | 🟢 INFO | Protocol methods are `@staticmethod @abstractmethod`. DI still passes instances, but static binding means behavior cannot be substituted per-instance (weaker seam for contract tests/mocks). | `contract_animate_brush_protocol.py`, `contract_drag_path_protocol.py`, `contract_manifest_writer_protocol.py` | Consider instance methods on the next contract revision; capabilities keep stateless bodies. |
| SC-6 | 🟢 INFO | Feature `__init__.py` re-exports concrete capabilities (`BrushPathAnimator`, `DragPathAnimator`, `ManifestWriter`), allowing consumers to bypass the aggregate. | `modules/animator/src/__init__.py` | Export only `AnimatorOrchestrator` (+ container builder); Root imports concretes directly anyway. |
| SC-7 | 🟢 INFO | `compute_reveal_frame_range` encodes timeline policy ("clip-mask hold occupies the tail") in Utility. Utility should stay technical; this is deterministic timeline mechanics today but is the kind of rule that accrues business weight. | `utility_animator_timeline.py` | Acceptable now; document as timeline mechanics and move into a capability if more policy accrues. |
| SC-8 | 🟢 INFO | Manifest deserialization strictness is uneven: `id`, `name`, `bounds`, etc. pass `_require_typed`, but `visible` silently defaults via `payload.get("visible", True)`. | `capabilities_manifest_writer.py: _deserialize_layer` | Route `visible` through the same gate (bool check) or document the default as contract. |

### Data Flow

| # | Severity | Issue | Location | Recommendation |
| --- | --- | --- | --- | --- |
| DF-1 | 🟡 WARNING | Zero-span reveal window leaves animations in their **start** state. `compute_reveal_frame_range` returns `reveal_end == full_start` whenever `clip_duration * fps ≥ layer span` (legal `FrameRangeVO`, since `start <= end`). Then: brush emits one keyframe with `pressure=0.0` (never revealed — violates FR-002 "progresses to fully revealed"); drag emits one keyframe at the off-screen source point (layer never arrives — violates FR-001 destination guarantee). Reachable with any layer whose `clip_duration ≥ duration`. | `capabilities_brush_path.py`, `capabilities_drag_path.py` (+ `utility_animator_timeline.py`) | Clamp the final frame of the range to end-state (`progress = 1.0` when `frame == frame_range.end`). |
| DF-2 | 🟢 INFO | Frozen VOs hold mutable `list` fields (`motion_keyframes`, `brush_keyframes`, `drag_keyframes`, `camera_keyframes`). Frozen dataclass does not freeze the lists; the Animator manifest flows into the Compositor where PRD requires immutable streams. | `taxonomy_animator_vo.py` | Use `tuple[...]` for keyframe collections on next taxonomy revision. |
| DF-3 | ✅ PASS | Flow is strictly unidirectional with no import cycles: Root wires → Agent orchestrates via aggregate → Capabilities execute via protocols → Utility/Taxonomy support. No capability-to-capability imports; agent has zero knowledge of concrete capabilities. | all | — |

## Action Items

- [x] P0 — LB-1: Extract XDG env/`mkdir` mechanics from taxonomy into `utility_common_xdg_paths.py`.
- [x] P0 — DF-1: Clamp final keyframe to end-state in `BrushPathAnimator` and `DragPathAnimator`; add zero-span unit tests for both.
- [x] P1 — SC-2/OR-1: Replace builtin exceptions with `BrushPathError` / `AnimatorManifestError`.
- [x] P1 — SC-1: Switch agent dispatch to `ANIMATION_TYPE_*` constants.
- [x] P1 — SC-3: Make default animator-manifest path run-scoped (accept timestamp from controller run context); fix docstring.
- [x] P1 — LB-2: Freeze `ScriptingManifest` / `LayerManifest`.
- [x] P2 — OR-2/OR-3: Prune unused property VOs and constants.
- [x] P3 — SC-4/SC-5/SC-6/DF-2: Strategy dispatch and keyframe tuple support.

## Severity

| Level | Meaning |
|-------|---------|
| 🔴 CRITICAL | Layering breach, security, data leak. Immediate fix. |
| 🟡 WARNING | Convention/perf/maintainability. Fix this cycle. |
| 🟢 INFO | Suggestion. Deferrable. |

## Checklist

- [x] Prerequisites read
- [x] Feature identified (`modules/animator` + shared animator/common taxonomy & contracts)
- [x] All 7 dimensions analyzed (naming, boundaries, capabilities, agent, orphan, scalability, data flow)
- [x] Severity categorized (1 🔴, 9 🟡, 11 🟢)
- [x] Plan written (NEW issues + fixed code)
- [x] Saved to `.agents/plans/todo-animator-architect-20260830.md`
