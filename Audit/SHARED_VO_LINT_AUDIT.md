# Audit: `taxonomy*_vo` Archipelago Compliance Report

**Date:** 2026-07-09
**Scope:** All `taxonomy*_vo.py` files under `modules/shared/src/`
**Tool:** `lint-arwaky-cli scan modules/shared` (cargo bin `~/.cargo/bin/lint-arwaky-cli`, v1.10.94)
**Config:** `lint_arwaky.config.python.yaml` (auto-discovered)
**Mode:** REPORT ONLY — no fixes applied. Non-VO files deferred to a later phase.

---

## 1. Executive Summary

- Total findings across `modules/shared`: **741** (85 files).
- Findings in `taxonomy*_vo` files (this phase): **125** across **19 files**.
- Findings in non-VO files (deferred): **616** across **66 files**.

### ⚠️ Critical interpretation note
The biggest raw counts (`AES304` x49, `AES204` x22, `AES203` x23) are **largely false-positive / stylistic** under this linter config:
- `AES304 BYPASS_COMMENT` fires on the literal tokens **`Any`** and **`pass`** — because the config's `forbidden_bypass` list contains `Any` and `pass`. It is **not** catching real bypass comments (`# noqa`, `# type: ignore`). Example: `data: Any = None` and `class X: pass` are flagged.
- `AES203 UNUSED_IMPORT` + `AES204 IMPORT_INTENT` fire on the universal `from __future__ import annotations` line (line 3) in nearly every VO file. This is a project-wide convention, not a per-file defect.
- `AES501 TAXONOMY_ORPHAN` fires on **every** VO file because the migration is **not yet wired** (nothing imports them yet — confirmed in prior import-graph analysis). These are expected, not actionable until wiring lands.

**Genuinely actionable VO defects (real bugs / real cleanup):**

| Rule | Count | Nature | Actionable now? |
|------|-------|--------|-----------------|
| `F821` | 1 | Undefined name `AlgorithmicTemperament` (used as string annotation L151, defined lazily L157) | YES — real bug, fix import |
| `AES303` (DEAD_INHERITANCE) | 3 | Empty subclass bodies (`class WorldId(Uuid): pass`, `class LayerId(Uuid): pass`, `class VisualOverlay: pass`) | YES — collapse to alias / real impl |
| `F401` | 8 | Unused imports (real, ruff) | YES — safe to remove |
| `AES204` (non-annotations) | ~6 | Real unused typed imports (`Bounds`, `Any/Optional/Tuple`, `Uuid`, `PixelDimension`) | YES — remove |
| `AES304` (`Any`/`pass` tokens) | 49 | Stylistic per config; `Any` is used intentionally in opaque-buffer VOs | DEFER — requires config decision |
| `AES203`/`AES204` (`annotations`) | 23 | `from __future__ import annotations` convention | DEFER — project convention |
| `AES501` | 19 | Orphan because unwired | DEFER — resolves with wiring |

**Conclusion for the VO-only phase:** 19 files are **not yet compliant**, but only a small subset (~5 real defects) are true bugs. The bulk of the score is config/stylistic noise that should be resolved by (a) a config decision on `Any`/`pass` tokens and (b) wiring.

---

## 2. Per-File VO Findings (detail)

Rule legend: `AES203`=unused import, `AES204`=bad import intent, `AES501`=orphan, `AES304`=bypass token (`Any`/`pass`), `AES303`=empty class, `F401`=unused import (ruff), `F821`=undefined name.

### common/
- **taxonomy_common_vo.py** (19): AES304 x15 (lines 7,58,62,436,437,444,456,462,464,471,478,485,492,497,499 — all `Any`/`pass` tokens), AES303 x1 (L443 `VisualOverlay: pass`), AES204 x1 (L3 annotations), AES203 x1 (L3), AES501 x1.
- **taxonomy_base_vo.py** (3): AES204 x1 (L3), AES203 x1 (L3), AES501 x1.

### animator/
- taxonomy_animator_camera_vo.py (3): AES204, AES203, AES501.
- taxonomy_animator_vo.py (3): AES204, AES203, AES501.

### rendering/
- taxonomy_rendering_config_vo.py (3): AES204, AES203, AES501.

### scripting/
- taxonomy_scripting_analysis_vo.py (8): AES204 x2 (L1 annotations, L6 `Bounds`), AES203 x2 (L1, L6), AES501 x1, F401 x3 (L6 `Bounds`, L8/9 `MIN/MAX_LAYER_DURATION` unused).
- taxonomy_scripting_asset_vo.py (7): AES304 x4, AES204, AES203, AES501.
- taxonomy_scripting_config_vo.py (3): AES204, AES203, AES501.
- taxonomy_scripting_document_vo.py (10): AES304 x5, AES303 x2 (L37 `WorldId(Uuid): pass`, L42 `LayerId(Uuid): pass`), AES204, AES203, AES501.
- taxonomy_scripting_psd_vo.py (13): AES304 x1, AES204 x4 (L1 annotations, L11 `Any/Optional/Tuple`), AES203 x4, AES501, F401 x3 (L11 `Any/Optional/Tuple` unused).
- taxonomy_scripting_shared_vo.py (5): AES204, AES203, AES501, F401 x2 (L7 `Uuid`, L9 `PixelDimension`).
- taxonomy_scripting_temperament_vo.py (3): AES204, AES203, AES501.
- taxonomy_scripting_vo.py (9): AES304 x5, AES204, AES203, AES501, **F821 x1 (L151 `AlgorithmicTemperament` undefined at module load)**.

### compositor/
- taxonomy_compositor_layer_vo.py (3): AES204, AES203, AES501.
- taxonomy_compositor_ui_vo.py (5): AES304 x2, AES204, AES203, AES501.
- taxonomy_compositor_visual_vo.py (6): AES304 x3, AES204, AES203, AES501.

### mcp/
- taxonomy_mcp_surface_vo.py (7): AES304 x5, AES203, AES501.
- taxonomy_mcp_vo.py (7): AES304 x4, AES204, AES203, AES501.

### system/
- taxonomy_system_config_vo.py (8): AES304 x5, AES204, AES203, AES501.

---

## 3. Non-VO Files (deferred — NOT in this phase)

66 files, 616 findings. Dominant rules:
`AES304` x112, `F821` x136 (undefined names), `AES401` x102 (primitive-in-entity/error/event), `AES203` x44, `AES204` x37, `AES501` x24, `AES202` x40, `F401` x37, `AES502` x35, `AES402` x30, `F403` x20, `F811` x6, `AES303` x1, `AES305` x1, `E402` x1.

These will be addressed in the follow-up phase after VO files are clean.

---

## 4. Recommended Remediation Order (for the VO phase)

1. **Real bugs first (safe, deterministic):**
   - `taxonomy_scripting_vo.py:151` — `F821`: `AlgorithmicTemperament` referenced before import; either keep lazy import (already at L157) and drop the string annotation, or import at top.
   - `F401` (8 occurrences) — remove unused imports: `taxonomy_scripting_analysis_vo.py` (`Bounds`, `MIN/MAX_LAYER_DURATION`), `taxonomy_scripting_psd_vo.py` (`Any/Optional/Tuple`), `taxonomy_scripting_shared_vo.py` (`Uuid`, `PixelDimension`).
   - `AES303` (3) — `WorldId`/`LayerId`/`VisualOverlay` empty subclasses: collapse to type aliases (`WorldId = Uuid`) or give them a real body.
2. **Config decision needed (blocks ~74 of the 125 VO findings):**
   - `AES304` flags `Any`/`pass` tokens. Opaque-buffer VOs in `taxonomy_common_vo.py` intentionally use `Any` (documented in-file). Decide: (a) allow `Any` in `_vo` via config exception, or (b) replace with `object`/`typing.cast`. `pass` in dataclass subclasses needs the AES303 path instead.
   - `AES203`/`AES204` on `from __future__ import annotations` — confirm with project whether this future-import is mandated (likely yes); if so, add to config exception.
3. **Wiring (resolves all 19 `AES501`):** once the migration wires consumers, orphan findings disappear.

---

## 5. Raw scan artifact
JSON: `/tmp/lint_shared.json` (741 findings, full machine-readable output).
