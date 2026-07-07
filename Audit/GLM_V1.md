Now let me read the rest of the file to see the actual scripting module source code:
Let me read more of the original uploaded file to find the actual scripting module source code:
Now I have a complete picture of your codebase. Let me provide a comprehensive analysis of how to make the **scripting feature** AES-compliant.
Here's the full AES compliance analysis for your **scripting module**:

---

## 🚨 Current State: Scripting Module is Bare-Bones

You only have **2 files** inside `modules/scripting/`:

- `src/__init__.py` — exports convenience functions (`create_timeline`, `analyze_layer`, etc.)
- `pyproject.toml` — package config

**Zero AES layer files exist.** The entire 7-layer structure needs to be created from scratch.

---

## 📐 Target Architecture: What AES Requires

Based on your FRD + RULES_AES + ARCHITECTURE, here is the **exact file plan** with each file's responsibility:

### Layer 1 — Taxonomy (Pure Data, No Logic)

| File                               | What Goes Inside                                                                                                                                                                                              | AES Rules                                                                                                                                                       |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `taxonomy_scripting_vo.py`       | `ComplexityMetrics`, `ComplexityScore`, `ClassifiedLayer`, `DesignNarrative`, `AlgorithmicTemperament`, `EmotionalBeat`, `CameraKeyframe`, `CameraPlan` — all as `@dataclass(frozen=True)` | AES401: pure data, no logic. Use shared VOs (`LayerId`, `Duration`, `FrameRate`, etc.) from `modules/shared/` for fields instead of primitives (AES402) |
| `taxonomy_scripting_constant.py` | `BACKGROUND`, `SUBJECT`, `OVERLAY`, `TEXT`, `SKETCH` (enums), `BUILDUP`, `CLIMAX`, `RESOLUTION` (enum), `CAUTIOUS`, `DELIBERATE`, `CONFIDENT`, `RAPID` (enum)                         | AES401:`_constant` file = only `const`/enum declarations                                                                                                    |
| `taxonomy_scripting_error.py`    | `ScriptingError`, `InvalidPsdError`, `NarrativeResolutionError`, `TimelineValidationError` — all extending a base error                                                                              | AES401:`_error` uses VO types, not raw `str`/`int`                                                                                                        |

### Layer 2 — Contract (Interfaces Only)

| File                                | What Goes Inside                                                                                                                                                                                                                                                                                                                                                                                                                         | AES Rules                                                                                                                                                |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `contract_scripting_port.py`      | `IScriptingPsdPort(ABC)` — `read_document(path: FilePath) -> DocumentEntity`                                                                                                                                                                                                                                                                                                                                                        | AES402: method signatures use**VO types** (`FilePath`, `DocumentEntity`), not `str`. AES404: this port must be implemented by infrastructure |
| `contract_scripting_protocol.py`  | `ILayerAnalyzerProtocol(ABC)` — `analyze(layer: VisualLayer, doc: DocumentEntity) -> ComplexityScore`; `ILayerClassifierProtocol(ABC)` — `classify(doc: DocumentEntity) -> List[ClassifiedLayer]`; `INarrativeResolverProtocol(ABC)` — `resolve(layers: List[ClassifiedLayer]) -> DesignNarrative`; `ITimelineBuilderProtocol(ABC)` — `build(narrative: DesignNarrative, layers: List[ClassifiedLayer]) -> Timeline` | AES402: all params use VO types. AES403: each protocol must be implemented by a capabilities file                                                        |
| `contract_scripting_aggregate.py` | `IScriptingAggregate(ABC)` — `generate_timeline(psd_path: FilePath) -> Timeline` — facade hiding all orchestration                                                                                                                                                                                                                                                                                                                 | AES502: this aggregate must be called by`agent_scripting_orchestrator` and consumed by `surface_scripting_command`                                   |

### Layer 3 — Capabilities (Pure Business Logic, No I/O)

| File                                     | Implements                                                                                                                                      | AES Rules                                                                                  |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `capabilities_scripting_analyzer.py`   | `LayerAnalyzer` implements `ILayerAnalyzerProtocol` — calculates pixel_count, bound_area, child_count, mask_entropy → `ComplexityScore` | AES403: must implement a`_protocol` contract. No infrastructure imports allowed (AES201) |
| `capabilities_scripting_classifier.py` | `LayerClassifier` implements `ILayerClassifierProtocol` — classifies layers by name heuristics + position into `ClassifiedLayer`         | AES403: pure logic, zero I/O                                                               |
| `capabilities_scripting_narrative.py`  | `NarrativeResolver` implements `INarrativeResolverProtocol` — detects arc, determines temperament, calculates beats                        | AES403: no I/O. Fallback to`DELIBERATE` on failure (FR 4.2)                              |
| `capabilities_scripting_timeline.py`   | `TimelineBuilder` implements `ITimelineBuilderProtocol` — duration × temperament, assign reveal style, sequence actions                   | AES403: no I/O. Uses constants from`taxonomy_scripting_constant`                         |

### Layer 4 — Infrastructure (I/O Adapters)

| File                                       | Implements                                                                                                                         | AES Rules                                                                                                             |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `infrastructure_scripting_psd_reader.py` | `PsdReaderAdapter` implements `IScriptingPsdPort` — wraps `psd-tools` or similar library to parse PSD → `DocumentEntity` | AES404: must import and implement a`_port` contract. No business logic. Can import `ExternalAdapters` from shared |

### Layer 5 — Agent (Orchestration)

| File                                | Implements                                                                                                                                                                               | AES Rules                                                                                                                                                                                 |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `agent_scripting_orchestrator.py` | `ScriptingOrchestrator` implements `IScriptingAggregate` — coordinates `LayerAnalyzer` + `LayerClassifier` + `NarrativeResolver` + `TimelineBuilder` + `PsdReaderAdapter` | AES405: must coordinate**≥2 subsystems**. Must not do direct I/O. Must not import infrastructure directly — only through `contract_scripting_port`. No `any` type annotations |

### Layer 6 — Surface (CLI/API)

| File                             | AES Rules                                                                                                                              |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| `surface_scripting_command.py` | AES201: imports only`contract_aggregate_*` and `taxonomy_*`. Delegates to orchestrator. No domain logic (AES406). Max 15 functions |

### Layer 7 — Root (DI Wiring)

| File                            | AES Rules                                                                                                                                                                                  |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `root_scripting_container.py` | Wires:`PsdReaderAdapter` → `IScriptingPsdPort`, `LayerAnalyzer` → `ILayerAnalyzerProtocol`, etc. → `ScriptingOrchestrator` → `IScriptingAggregate`. AES501-506: no orphans |

---

## 🔴 Existing Violations Found

### 1. `modules/scripting/src/__init__.py` — Multiple Violations

```python
__all__ = [
    "create_timeline",       # ← Where is this defined? No layer file exists
    "analyze_layer",         # ← Orphan export (AES506)
    "classify_layer",        # ← Orphan export (AES506)
    "plan_narrative_from_layers",  # ← Orphan export (AES506)
    "save_manifest",         # ← Not in FRD scope — dead export
]
```

**Violations:**

- **AES303** — The file has no class/definition (only `__all__`). Though `__init__.py` is exempt, the exports reference non-existent symbols
- **AES506** — All 5 exported symbols are orphans (no implementation files exist)
- `save_manifest` is not in the FRD — likely belongs to the `system` module (FRD §1.3: "File I/O for manifests → system")

**Fix:** Remove `__all__` entirely until the layer files are implemented. Remove `save_manifest` (wrong module).

### 2. Shared Module — AES402 Violations

The `contract_adapter_ports_protocol.py` uses **raw primitives** everywhere:

```python
class PsdReaderPort(Protocol):
    def open(self, path: str) -> Any: ...        # ← str instead of FilePath VO
    def get_layers(self, psd: Any) -> list: ...   # ← Any, list instead of typed VOs
    def get_dimensions(self, psd: Any) -> tuple: ...  # ← tuple instead of Resolution VO
```

**Violations:**

- **AES402** — Contract methods use primitives (`str`, `int`, `list`, `tuple`, `Any`) instead of taxonomy VO types
- **AES304** (potential) — `Any` type annotations are forbidden in agent layer; risky in contracts too

**Fix:** Replace with VO types:

```python
from .taxonomy_common_vo import FilePath, Resolution
from .taxonomy_layer_vo import VisualLayer

class PsdReaderPort(Protocol):
    def open(self, path: FilePath) -> Any: ...
    def get_layers(self, psd: Any) -> list[VisualLayer]: ...
    def get_dimensions(self, psd: Any) -> Resolution: ...
```

### 3. `contract_agent_asset_manager_protocol.py` — AES402 + Naming

```python
class AssetValidationResult:     # ← VO inside a contract file (AES401/AES402)
    is_valid: bool               # ← primitive
    issues: List[ValidationIssue]

class AssetMetadata:             # ← VO inside a contract file
    asset_id: str                # ← str instead of Uuid VO
    file_path: str               # ← str instead of FilePath VO
```

**Violations:**

- **AES401** — VOs (`AssetValidationResult`, `AssetMetadata`, `AssetContext`) belong in taxonomy, not contract
- **AES402** — Fields use primitives (`str`, `int`) instead of VOs
- **AES201** (potential) — Contract file imports `Dict`, `Any` from typing but should use domain types

### 4. `taxonomy_base_event.py` — AES401 Mixed Concerns

This file mixes **constants** (event name classes with `= "..."` strings) with **value objects** (`EventPayload`). Event name classes like `ScriptingEventName`, `CameraEventName`, etc. are effectively constants but don't follow the `_constant.py` naming pattern.

**Fix:** Split into `taxonomy_base_event.py` (VOs: `EventPayload`, `BaseDomainEvent`) and `taxonomy_event_constant.py` (all `*EventName` classes).

---

## ✅ Implementation Order (Migration Phases)

Follow the **dependency-bottom-up** order from your `MIGRATION_PYTHON.md`:

| Phase             | Files                                                                                                                                                             | Depends On              | Verification                                                      |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ----------------------------------------------------------------- |
| **Phase 1** | `taxonomy_scripting_vo.py`, `taxonomy_scripting_constant.py`, `taxonomy_scripting_error.py`                                                                 | `modules/shared/` VOs | `AES101` ✓ naming, `AES401` ✓ pure data                     |
| **Phase 2** | `contract_scripting_port.py`, `contract_scripting_protocol.py`, `contract_scripting_aggregate.py`                                                           | Phase 1 taxonomy        | `AES402` ✓ VO types in signatures, `AES201` ✓ imports       |
| **Phase 3** | `capabilities_scripting_analyzer.py`, `capabilities_scripting_classifier.py`, `capabilities_scripting_narrative.py`, `capabilities_scripting_timeline.py` | Phase 2 contracts       | `AES403` ✓ implements protocol, `AES201` ✓ no infra imports |
| **Phase 4** | `infrastructure_scripting_psd_reader.py`                                                                                                                        | Phase 2 port            | `AES404` ✓ implements port, no business logic                  |
| **Phase 5** | `agent_scripting_orchestrator.py`                                                                                                                               | Phase 2+3+4             | `AES405` ✓ 2+ subsystems, no direct I/O                        |
| **Phase 6** | `surface_scripting_command.py`                                                                                                                                  | Phase 5 aggregate       | `AES406` ✓ passive delegation only                             |
| **Phase 7** | `root_scripting_container.py`                                                                                                                                   | All layers              | `AES501-506` ✓ no orphans, full wiring                         |
| **Phase 8** | Fix`__init__.py`, fix shared module violations                                                                                                                  | All phases              | `lint-arwaky-cli check` clean pass                              |

---

## 📋 Import Dependency Map (AES201 Compliance)

```
taxonomy_scripting_*        → taxonomy_scripting_*, modules/shared/taxonomy_*
contract_scripting_*        → taxonomy_scripting_*, modules/shared/taxonomy_*
capabilities_scripting_*    → taxonomy_scripting_*, contract_scripting_*
infrastructure_scripting_*  → taxonomy_scripting_*, contract_scripting_port*
agent_scripting_*           → contract_scripting_aggregate*, contract_scripting_port*, contract_scripting_protocol*, taxonomy_scripting_*
surface_scripting_*         → contract_scripting_aggregate*, taxonomy_scripting_*
root_scripting_*            → ALL of the above
```

**Forbidden imports (will trigger AES201):**

- `capabilities_*` → `infrastructure_*` ❌
- `agent_*` → `capabilities_*` or `infrastructure_*` directly ❌
- `surface_*` → anything except `contract_aggregate_*` and `taxonomy_*` ❌

---

## 🎯 Key Architectural Decisions to Make

1. **VO reuse from shared:** Your `modules/shared/` already has `LayerId`, `FilePath`, `Duration`, `FrameRate`, `VisualLayer`, `DocumentEntity`, `Resolution`, `RevealStyle`, `CameraKeyframe`. The scripting taxonomy should **import and compose** these, not redefine them.
2. **Where does `Timeline` live?** The FRD lists `Timeline` and `TimelineAction` as **shared** structures. They should be in `modules/shared/`, not in scripting. Scripting *produces* a Timeline; it doesn't own the type.
3. **PsdReaderPort:** The shared module already defines `PsdReaderPort` in `contract_adapter_ports_protocol.py`. Your scripting module's `contract_scripting_port.py` should either (a) import and re-export the shared port, or (b) define a scripting-specific port that wraps it. I recommend **(a)** to avoid duplication (AES305).
4. **4 separate capabilities vs 1 mega-class:** The FRD defines 4 distinct protocols (Analyzer, Classifier, NarrativeResolver, TimelineBuilder). Each should be a **separate capabilities file** implementing its own protocol. This satisfies AES403's "single routing bottleneck" sub-check and AES405's "2+ subsystems" requirement for the orchestrator.
   The analysis is complete. In summary: your scripting module currently has **zero AES layer files** — only a bare `__init__.py` with orphan exports. You need **14 new files** across 7 layers, built bottom-up (taxonomy → contract → capabilities → infrastructure → agent → surface → root). I also flagged **4 existing violations** in the shared module (AES402 primitives in contracts, VOs misplaced in contract files, mixed concerns in event taxonomy).

**Suggested next steps:**

1. Start with **Phase 1** (taxonomy) — create the 3 taxonomy files using shared VOs
2. Decide on **Timeline ownership** (shared vs scripting) before writing contracts
3. Fix the `__init__.py` orphan exports now to avoid false linter passes
4. Run `lint-arwaky-cli check` after each phase to catch violations early

Want me to generate the actual Python file contents for any specific phase?
