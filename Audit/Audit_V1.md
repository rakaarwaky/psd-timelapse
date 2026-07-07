# Audit_V1 — Verified Violations (TRUE Issues Only)

> Kompilasi klaim TRUE dari Deepseek_V1, GLM_V1, Kimi_V1, Minimax_V1.
> Hanya berisi violation yang terverifikasi benar terhadap kode aktual.

---

## 1. Stale `__init__.py` Exports — AES203

**File:** `modules/scripting/src/__init__.py`

`__init__.py` mengexport 5 fungsi yang **tidak terdefinisi** di module ini:
- `create_timeline`
- `analyze_layer`
- `classify_layer`
- `plan_narrative_from_layers`
- `save_manifest`

Semua adalah dangling exports — melanggar AES203 / AES506.

---

## 2. Root Container Tidak Lengkap — AES503/504

**File:** `modules/scripting/src/root_scripting_container.py`

Container hanya wiring:
- ✅ `PsdToolsAdapter`
- ✅ `LayerAnalyzerChecker`
- ✅ `LayerClassifierChecker`

**Missing wiring:**
- ❌ `NarrativeResolverChecker` — tidak di-instantiate
- ❌ `TimelineBuilderChecker` — tidak di-instantiate
- ❌ `ScriptingAgent` — tidak di-assemble sama sekali

Container tidak expose `orchestrator` — hanya expose `analyzer`, `classifier`, `psd_adapter`.

---

## 3. Contract Signatures Pakai `Any`/Primitives — AES102

**File:** `modules/shared/src/scripting/contract_scripting_aggregate.py`

```python
def parse_psd(self, file_path: PsdFilePathVO, **kwargs: Any) -> Any
def classify_layers(self, layers: Any) -> Any
def plan_narrative(self, layers: Any, project_key: str = "PSDTL") -> Any
def generate_timeline(self, layers: Any, config: Optional[TimelineConfigVO] = None) -> Any
def generate_manifest(self, timeline: Any, **kwargs: Any) -> Any
def validate_psd(self, file_path: PsdFilePathVO) -> Dict[str, Any]
```

**File:** `modules/shared/src/scripting/contract_psd_reader_port.py`

```python
def get_layers(self, handle: Any) -> List[Any]
def extract_layer_image(self, layer_handle: Any) -> Any
```

Harusnya pakai VO types, bukan `Any`/primitives.

---

## 4. Agent Orchestrator Pakai `object` Bukan Protocol Types — AES402

**File:** `modules/scripting/src/agent_scripting_orchestrator.py`

```python
self._classifier: Optional[object] = None
self._analyzer: Optional[object] = None
```

Harusnya `Optional[LayerClassifierProtocol]`, `Optional[LayerAnalyzerProtocol]`.

---

## 5. Missing VOs untuk Contract Compliance

Belum ada VO types untuk parameter contract:

| Missing VO | Digunakan Oleh |
|---|---|
| `PsdHandleVO` | `contract_psd_reader_port.py` |
| `LayerHandleVO` | `contract_psd_reader_port.py` |
| `ImageDataVO` | `contract_psd_reader_port.py` |
| `ParseOptionsVO` | `contract_scripting_aggregate.py` |
| `ProjectKeyVO` | `contract_scripting_aggregate.py` |
| `PsdParseResultVO` | `contract_scripting_aggregate.py` |

---

## 6. Shared Module Violations

### 6a. `taxonomy_common_types.py` — Wrong Suffix (AES102)

**File:** `modules/shared/src/common/taxonomy_common_types.py`

Suffix `_types` tidak dalam allowed list (`_vo`, `_entity`, `_error`, `_event`, `_constant`, `_utility`, `_helper`).

### 6b. `contract_renderable_protocol.py` — No Class Definition (AES303)

**File:** `modules/shared/src/common/contract_renderable_protocol.py`

Hanya berisi re-export statement, tidak ada class/function definition.

### 6c. `contract_adapter_ports_protocol.py` — Primitives Instead of VOs

Menggunakan `str`, `Any`, `list`, `tuple` bukan VO types di method signatures.

### 6d. VOs in Contract File (Misplaced)

**File:** `contract_agent_asset_manager_protocol.py`

`AssetValidationResult`, `AssetMetadata`, `AssetContext` adalah Value Objects yang seharusnya di taxonomy, bukan di contract file.

### 6e. Mixed Concerns in Event Taxonomy

**File:** `taxonomy_base_event.py`

Mencampur constants (`ScriptingEventName`, `CameraEventName`, etc.) dengan value objects (`EventPayload`) dalam satu file. Harusnya dipisah: `taxonomy_base_event.py` (VOs) + `taxonomy_event_constant.py` (constants).

---

## 7. Shared `__init__.py` — 35 Dangling Exports (AES203)

**File:** `modules/shared/src/common/__init__.py`

Menggunakan star imports (`from .taxonomy_base_vo import *`) tapi 35 symbol tidak terdefinisi/exposed dengan benar. Semua exports via `__all__` tidak bisa di-resolve ke definisi aktual.

---

## 8. Surface Command Belum Punya `run_pipeline`

**File:** `modules/scripting/src/surface_scripting_command.py`

Tidak ada method untuk menjalankan full pipeline (parse → classify → narrative → timeline). Hanya ada `run_parse`, `run_classify`, `run_validate`.

---

## 9. `save_manifest` Salah Module

Fungsi `save_manifest` yang di-export di `__init__.py` seharusnya berada di `modules/system/`, bukan `modules/scripting/` (FRD §1.3: File I/O untuk manifests → system module).

---

## Total Violations Terverifikasi

| Sumber | Violasi |
|--------|---------|
| Minimax_V1 (lint output) | 44 violations |
| Deepseek_V1 | 3 violations (container incomplete, `__init__.py` stale, orchestrator not wired) |
| Kimi_V1 | 8 violations (Any types, object types, missing VOs, container incomplete, etc.) |
| GLM_V1 | 4 shared module violations |

---

## 10. `lint-arwaky-cli` Report — `modules/scripting` (TRUE Output)

> Perintah: `lint-arwaky-cli check .worktrees/feat/scripting/modules/scripting`
> Hasil: **39 violations**, `EXIT_CODE=1`. Output di bawah adalah hasil mentah (verbatim) dari tool.

### 10.1 Raw Output

```
============================================================
  AES Architecture Compliance Report 
============================================================
  Project: /home/raka/Project/App/psd-timelapse/.worktrees/feat/scripting/modules/scripting
  Violations: 39

  [AES304] .../src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
  [AES304] .../src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
  [AES202] .../src/agent_scripting_orchestrator.py - AES202 MANDATORY_IMPORT: Layer 'agent' is missing required import 'contract(aggregate)'.
  [AES202] .../src/agent_scripting_orchestrator.py - AES202 MANDATORY_IMPORT: Layer 'agent' is missing required import 'contract(aggregate)'.
  [AES202] .../src/agent_scripting_orchestrator.py - AES202 MANDATORY_IMPORT: Layer 'agent' is missing required import 'contract(aggregate)'.
  [E402] .../tests/red_capabilities_layer_analyzer_checker.py - Module level import not at top of file
  [E402] .../tests/red_capabilities_layer_analyzer_checker.py - Module level import not at top of file
  [F401] .../tests/red_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.contract_layer_classifier_protocol.LayerClassifierProtocol` imported but unused
  [F401] .../tests/red_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.taxonomy_scripting_analysis_vo.ClassifiedLayer` imported but unused
  [F401] .../tests/red_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.taxonomy_scripting_shared_vo.Layer` imported but unused
  [F401] .../tests/red_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.taxonomy_scripting_shared_vo.Document` imported but unused
  [F401] .../tests/red_capabilities_layer_analyzer_checker.py - `modules.shared.src.common.taxonomy_layer_entity.VisualLayer` imported but unused
  [E402] .../tests/red_capabilities_layer_classifier_checker.py - Module level import not at top of file
  [F401] .../tests/red_capabilities_layer_classifier_checker.py - `modules.shared.src.scripting.contract_layer_classifier_protocol.LayerClassifierProtocol` imported but unused
  [F401] .../tests/red_capabilities_layer_classifier_checker.py - `modules.shared.src.scripting.taxonomy_scripting_analysis_vo.ClassifiedLayer` imported but unused
  [F401] .../tests/red_capabilities_layer_classifier_checker.py - `modules.shared.src.common.taxonomy_document_entity.DocumentEntity` imported but unused
  [E401] .../tests/red_capabilities_narrative_resolver_checker.py - Multiple imports on one line
  [E402] .../tests/test_capabilities_layer_analyzer_checker.py - Module level import not at top of file
  [E402] .../tests/test_capabilities_layer_analyzer_checker.py - Module level import not at top of file
  [F401] .../tests/test_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.contract_layer_classifier_protocol.LayerClassifierProtocol` imported but unused
  [F401] .../tests/test_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.taxonomy_scripting_analysis_vo.ComplexityMetrics` imported but unused
  [F401] .../tests/test_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.taxonomy_scripting_analysis_vo.ClassifiedLayer` imported but unused
  [F401] .../tests/test_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.taxonomy_scripting_shared_vo.Layer` imported but unused
  [F401] .../tests/test_capabilities_layer_analyzer_checker.py - `modules.shared.src.scripting.taxonomy_scripting_shared_vo.Document` imported but unused
  [E402] .../tests/test_capabilities_layer_analyzer_checker.py - Module level import not at top of file
  [E402] .../tests/test_capabilities_layer_classifier_checker.py - Module level import not at top of file
  [E402] .../tests/test_capabilities_layer_classifier_checker.py - Module level import not at top of file
  [E401] .../tests/test_capabilities_narrative_resolver_checker.py - Multiple imports on one line
  [E402] .../tests/test_capabilities_narrative_resolver_checker.py - Module level import not at top of file
  [F401] .../tests/test_capabilities_narrative_resolver_checker.py - `modules.shared.src.scripting.taxonomy_scripting_analysis_vo.ClassifiedLayer` imported but unused
  [E402] .../tests/test_capabilities_narrative_resolver_checker.py - Module level import not at top of file
  [E401] .../tests/test_capabilities_timeline_builder_checker.py - Multiple imports on one line
  [E402] .../tests/test_capabilities_timeline_builder_checker.py - Module level import not at top of file
  [E402] .../tests/test_capabilities_timeline_builder_checker.py - Module level import not at top of file
  [E402] .../tests/test_capabilities_timeline_builder_checker.py - Module level import not at top of file
  [E402] .../tests/test_capabilities_timeline_builder_checker.py - Module level import not at top of file
  [AES404] .../src/infrastructure_psdtools_adapter.py - AES404 INFRASTRUCTURE_ROLE: Infrastructure file has no port trait/protocol implementation.
  [AES503] .../src/capabilities_narrative_resolver_checker.py - AES503 CAPABILITIES_ORPHAN: 'capabilities_narrative_resolver_checker' is not wired.
  [AES503] .../src/capabilities_timeline_builder_checker.py - AES503 CAPABILITIES_ORPHAN: 'capabilities_timeline_builder_checker' is not wired.

EXIT_CODE=1
```

### 10.2 Ringkasan per-Kode

| Kode | Jumlah | Lokasi / Penjelasan |
|------|--------|---------------------|
| AES304 | 2 | `src/infrastructure_psdtools_adapter.py` — bypass comment terlarang (2x). |
| AES202 | 3 | `src/agent_scripting_orchestrator.py` — layer `agent` missing import `contract(aggregate)` (3x). |
| AES404 | 1 | `src/infrastructure_psdtools_adapter.py` — file infrastructure tanpa implementasi port/protocol. |
| AES503 | 2 | `src/capabilities_narrative_resolver_checker.py`, `src/capabilities_timeline_builder_checker.py` — orphan, tidak di-wire ke container. |
| E401 | 3 | `tests/*_narrative_resolver_checker.py`, `tests/test_capabilities_narrative_resolver_checker.py`, `tests/test_capabilities_timeline_builder_checker.py` — multiple imports on one line. |
| E402 | 17 | `tests/*.py` — module-level import tidak di top-of-file. |
| F401 | 11 | `tests/*.py` — imported but unused (protocol/VO imports). |
| **TOTAL** | **39** | |

### 10.3 Korelasi dengan Audit Sections Sebelumnya

- **AES503 (2x)** ↔ Section 2 (Root Container incomplete): `NarrativeResolverChecker` & `TimelineBuilderChecker` memang tidak di-instantiate → orphan terkonfirmasi.
- **AES202 (3x)** ↔ Section 4 (Orchestrator): `agent_scripting_orchestrator.py` butuh `contract(aggregate)` import.
- **AES404 + AES304** ↔ Infrastructure adapter rusak: bypass comment + tidak implement port → butuh perbaikan/port contract.
- **E401/E402/F401** = hygiene di test files (import ordering & unused imports) — tidak tercover di audit sebelumnya, murni dari ruff layer di `lint-arwaky-cli`.
