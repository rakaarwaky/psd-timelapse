# AES Migration Audit Baseline

**Date:** 2026-06-30
**Scope:** Task 1 — Audit & Baseline
**Covers:** FRD §6, RULES_AES v3.0, ARCHITECTURE.md §Layer Hierarchy
**Modules:** shared, scripting, animator, compositor, rendering, system, api, cli, mcp

---

## Authority Confirmation

| Document | Version / Reference | Status |
| :--- | :--- | :--- |
| PRD.md | v2.0.0 | Confirmed |
| RULES_AES.md | v3.0 | Confirmed |
| ARCHITECTURE.md | Current | Confirmed |
| AGENTS.md | Current | Confirmed |

**Layer Dependency Direction (confirmed from ARCHITECTURE.md):**
`taxonomy → contract → capabilities/infrastructure → agent → surface`
- Capabilities and Infrastructure are **peer layers** (no direct imports between them)
- `root_` imports all layers

---

## Baseline Test Results

**Command:** `pytest tests/ -q --tb=no`
**Result:** BLOCKED — test suite currently broken
**Error:** `ModuleNotFoundError: No module named 'src'` in `tests/_00_foundation/domain_imports.py:14`
**Root Cause:** `tests/conftest.py` imports `src.bootstrap._03_testing.test_bootstrap`, but `src/` package does not exist at project root. The only `src/` directory found is inside `archive/`.
**Interpretation:** Baseline test suite cannot execute until the foundational package structure is restored/migrated. This is expected for an early-stage AES migration.

---

## Module Audit Checklist

### 1. Shared Module (`modules/shared/`)

#### FRD Coverage
- [ ] All VOs defined in `taxonomy_*` files
- [ ] All entities/errors/events in `taxonomy_*` files
- [ ] All ports/protocols/aggregates in `contract_*` files
- [ ] All constants in `taxonomy_*_constant`
- [ ] Common types in `modules/shared/src/common/`
- [ ] Feature-specific types in `modules/shared/src/{feature}/`
- [ ] Container in `root_*` file

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` lowercase underscore pattern
- [ ] Zero forbidden suffixes in taxonomy files
- [ ] Zero forbidden suffixes in contract files

#### Imports (AES201)
- [ ] `taxonomy_*` imports only `taxonomy_*`
- [ ] `contract_*` imports `taxonomy_*` and `contract_*`

#### Roles (AES401-406)
- [ ] No primitives in `taxonomy_entity`, `taxonomy_error`, `taxonomy_event`
- [ ] Contract signatures use taxonomy VO/constant types, not primitives

#### Orphans (AES501-506)
- [ ] All taxonomy files imported by at least one contract file
- [ ] All contract files imported by at least one capabilities/infrastructure/agent file

---

### 2. Scripting Module (`modules/scripting/`)

#### FRD Coverage
- [ ] Layer/Document/Timeline VOs in `taxonomy_*`
- [ ] PSD Reader Port, Layer Analyzer Protocol, Layer Classifier Protocol, Narrative Resolver Protocol, Timeline Builder Protocol in `contract_*`
- [ ] Scripting Aggregate in `contract_*`
- [ ] Checkers/Analyzers/Processors/Resolvers in `capabilities_*`
- [ ] PSD Reader Adapter in `infrastructure_*`
- [ ] Orchestrator in `agent_*_orchestrator`
- [ ] Commands/Controllers in `surface_*`
- [ ] Container in `root_*_container`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Agent file ends with `_orchestrator`
- [ ] Root container ends with `_container`
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `taxonomy_*` imports only `taxonomy_*`
- [ ] `contract_*` imports `taxonomy_*`, `contract_*`
- [ ] `capabilities_*` imports `taxonomy_*`, `contract_*`
- [ ] `infrastructure_*` imports `taxonomy_*`, `contract_*`
- [ ] `agent_*` imports `taxonomy_*`, `contract_(aggregate|port|protocol)`
- [ ] `surface_*` imports `taxonomy_*`, `contract_aggregate_*`
- [ ] `root_*` imports all layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy(entity/error/event)
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Agent coordinates 2+ capabilities
- [ ] Surface contains no business logic

#### Orphans (AES501-506)
- [ ] All taxonomy files imported by contract
- [ ] All contracts implemented by expected layer
- [ ] All capabilities wired in container or reachable
- [ ] All infrastructure wired in container or reachable
- [ ] Agent orchestrator called by surface
- [ ] Surface imported by entry/router

---

### 3. Animator Module (`modules/animator/`)

#### FRD Coverage
- [ ] Motion Path/Keyframe/Animation State/Camera State VOs in `taxonomy_*`
- [ ] Motion Generator Protocol, Keyframe Interpolator Protocol, Camera Director Protocol in `contract_*`
- [ ] Animator Aggregate in `contract_*`
- [ ] Motion generators/keyframe interpolators/camera directors in `capabilities_*`
- [ ] Image Processing Adapter in `infrastructure_*`
- [ ] Orchestrator in `agent_*_orchestrator`
- [ ] Commands/Controllers in `surface_*`
- [ ] Container in `root_*_container`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `taxonomy_*` → `taxonomy_*` only
- [ ] `contract_*` → `taxonomy_*`, `contract_*`
- [ ] `capabilities_*` → `taxonomy_*`, `contract_*`
- [ ] `infrastructure_*` → `taxonomy_*`, `contract_*`
- [ ] `agent_*` → `taxonomy_*`, `contract_(aggregate|port|protocol)`
- [ ] `surface_*` → `taxonomy_*`, `contract_aggregate_*`
- [ ] `root_*` → ALL layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy(entity/error/event)
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Agent coordinates 2+ capabilities
- [ ] Surface contains no business logic

#### Orphans (AES501-506)
- [ ] All taxonomy files imported by contract
- [ ] All contracts implemented by expected layer
- [ ] All capabilities/infrastructure wired in container
- [ ] Agent orchestrator called by surface

---

### 4. Compositor Module (`modules/compositor/`)

#### FRD Coverage
- [ ] Frame Buffer/Blend Mode/Cursor State/Viewport VOs in `taxonomy_*`
- [ ] Layer Compositor Protocol, Cursor Renderer Protocol, Viewport Transform Protocol in `contract_*`
- [ ] Compositor Aggregate in `contract_*`
- [ ] Layer Compositor/Cursor Renderer/Viewport Transform in `capabilities_*`
- [ ] Image Processing Adapter in `infrastructure_*`
- [ ] Orchestrator in `agent_*_orchestrator`
- [ ] Commands/Controllers in `surface_*`
- [ ] Container in `root_*_container`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `taxonomy_*` → `taxonomy_*` only
- [ ] `contract_*` → `taxonomy_*`, `contract_*`
- [ ] `capabilities_*` → `taxonomy_*`, `contract_*`
- [ ] `infrastructure_*` → `taxonomy_*`, `contract_*`
- [ ] `agent_*` → `taxonomy_*`, `contract_(aggregate|port|protocol)`
- [ ] `surface_*` → `taxonomy_*`, `contract_aggregate_*`
- [ ] `root_*` → ALL layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy(entity/error/event)
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Agent coordinates 2+ capabilities
- [ ] Surface contains no business logic

#### Orphans (AES501-506)
- [ ] All taxonomy files imported by contract
- [ ] All contracts implemented by expected layer
- [ ] All capabilities/infrastructure wired in container
- [ ] Agent orchestrator called by surface

---

### 5. Rendering Module (`modules/rendering/`)

#### FRD Coverage
- [ ] Render Context/Render Config/Render Strategy/Progress Event VOs in `taxonomy_*`
- [ ] Frame Provider Protocol, Progress Reporter Protocol in `contract_*`
- [ ] Rendering Aggregate in `contract_*`
- [ ] Frame providers/progress reporters in `capabilities_*`
- [ ] Video Adapter, GPU Adapter in `infrastructure_*`
- [ ] Orchestrator in `agent_*_orchestrator`
- [ ] Commands/Controllers in `surface_*`
- [ ] Container in `root_*_container`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `taxonomy_*` → `taxonomy_*` only
- [ ] `contract_*` → `taxonomy_*`, `contract_*`
- [ ] `capabilities_*` → `taxonomy_*`, `contract_*`
- [ ] `infrastructure_*` → `taxonomy_*`, `contract_*`
- [ ] `agent_*` → `taxonomy_*`, `contract_(aggregate|port|protocol)`
- [ ] `surface_*` → `taxonomy_*`, `contract_aggregate_*`
- [ ] `root_*` → ALL layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy(entity/error/event)
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Agent coordinates 2+ capabilities
- [ ] Surface contains no business logic

#### Orphans (AES501-506)
- [ ] All taxonomy files imported by contract
- [ ] All contracts implemented by expected layer
- [ ] All capabilities/infrastructure wired in container
- [ ] Agent orchestrator called by surface

---

### 6. System Module (`modules/system/`)

#### FRD Coverage
- [ ] Config/Event/Job/File Reference VOs in `taxonomy_*`
- [ ] Filesystem Port, Database Port, Message Port in `contract_*`
- [ ] Config Manager Protocol, Event Dispatcher Protocol, Job Scheduler Protocol in `contract_*`
- [ ] System Aggregate in `contract_*`
- [ ] Config managers/event dispatchers/job schedulers in `capabilities_*`
- [ ] Filesystem Adapters, Database Adapters, Message Adapters in `infrastructure_*`
- [ ] Orchestrator in `agent_*_orchestrator`
- [ ] Commands/Controllers in `surface_*`
- [ ] Container in `root_*_container`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `taxonomy_*` → `taxonomy_*` only
- [ ] `contract_*` → `taxonomy_*`, `contract_*`
- [ ] `capabilities_*` → `taxonomy_*`, `contract_*`
- [ ] `infrastructure_*` → `taxonomy_*`, `contract_*`
- [ ] `agent_*` → `taxonomy_*`, `contract_(aggregate|port|protocol)`
- [ ] `surface_*` → `taxonomy_*`, `contract_aggregate_*`
- [ ] `root_*` → ALL layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy(entity/error/event)
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Agent coordinates 2+ capabilities
- [ ] Surface contains no business logic

#### Orphans (AES501-506)
- [ ] All taxonomy files imported by contract
- [ ] All contracts implemented by expected layer
- [ ] All capabilities/infrastructure wired in container
- [ ] Agent orchestrator called by surface

---

### 7. API Module (`modules/api/`)

#### FRD Coverage
- [ ] Request/Response/WebSocket Message/Auth Token VOs in `taxonomy_*`
- [ ] Database Port, Storage Port, Queue Port in `contract_*`
- [ ] Route Handler Protocol, WebSocket Handler Protocol, Auth Validator Protocol in `contract_*`
- [ ] API Aggregate in `contract_*`
- [ ] Route handlers/WebSocket handlers/Auth validators in `capabilities_*`
- [ ] Database Adapters, Storage Adapters, Queue Adapters in `infrastructure_*`
- [ ] Router/Controller in `surface_*`
- [ ] Entry/Container in `root_*`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Surface uses `_router` or `_controller` suffix
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `surface_*` imports `taxonomy_*` and `contract_aggregate_*`
- [ ] `root_*` imports all layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Surface has no business logic
- [ ] Surface has ≤25 functions per file

#### Orphans (AES501-506)
- [ ] Smart surfaces imported by entry/router
- [ ] All taxonomy/contract files reachable

---

### 8. CLI Module (`modules/cli/`)

#### FRD Coverage
- [ ] Command/Argument/Option/Result VOs in `taxonomy_*`
- [ ] Output Port in `contract_*`
- [ ] Command Handler Protocol, Help Provider Protocol in `contract_*`
- [ ] CLI Aggregate in `contract_*`
- [ ] Command handlers/help providers in `capabilities_*`
- [ ] Output Adapter in `infrastructure_*`
- [ ] Command in `surface_*`
- [ ] Entry/Container in `root_*`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Surface uses `_command` suffix
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `surface_*` imports `taxonomy_*` and `contract_aggregate_*`
- [ ] `root_*` imports all layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Surface has no business logic
- [ ] Surface has ≤25 functions per file

#### Orphans (AES501-506)
- [ ] Smart surfaces imported by entry/router
- [ ] All taxonomy/contract files reachable

---

### 9. MCP Module (`modules/mcp/`)

#### FRD Coverage
- [ ] Tool/Resource/Prompt VOs in `taxonomy_*`
- [ ] MCP Transport Port in `contract_*`
- [ ] Tool Handler Protocol, Resource Provider Protocol, Prompt Builder Protocol in `contract_*`
- [ ] MCP Aggregate in `contract_*`
- [ ] Tool handlers/resource providers/prompt builders in `capabilities_*`
- [ ] MCP Transport Adapter in `infrastructure_*`
- [ ] Server/Tool/Resource/Prompt in `surface_*`
- [ ] Entry/Container in `root_*`

#### Naming (AES101/102)
- [ ] All files follow `prefix_concept_suffix` pattern
- [ ] Surface uses `_server`, `_tool`, `_resource`, or `_prompt` suffix
- [ ] Zero forbidden suffixes in capabilities/infrastructure

#### Imports (AES201)
- [ ] `surface_*` imports `taxonomy_*` and `contract_aggregate_*`
- [ ] `root_*` imports all layers

#### Roles (AES401-406)
- [ ] No primitives in taxonomy
- [ ] Contract signatures use VO types
- [ ] Capabilities implement protocols
- [ ] Infrastructure implements ports
- [ ] Surface has no business logic
- [ ] Surface has ≤25 functions per file

#### Orphans (AES501-506)
- [ ] Smart surfaces imported by entry/router
- [ ] All taxonomy/contract files reachable

---

## Cross-Module Observations

1. **Baseline test suite is blocked.** The `tests/` directory imports `src.bootstrap._03_testing.test_bootstrap`, but `src/` does not exist at the project root. This must be resolved before automated compliance checks can run.
2. **FRD compliance notes are uniform across feature modules.** All 8 feature modules define the same AES 7-layer import table and naming rules. The checklist above standardizes these checks per module.
3. **Shared module is foundational.** All other modules depend on shared VOs; any taxonomy violations in shared propagate to every downstream module.
4. **Surface-layer import rules vary by surface type.** Smart surfaces may import `contract_aggregate_*`; utility/passive surfaces may only import `taxonomy_*` per AES201 #9-11.

---

## Baseline Test Result Summary

**Status:** FAIL / BLOCKED
**Command:** `pytest tests/ -q --tb=no`
**Environment:** Python 3.13, uv-managed venv at `/home/raka/Project/psd-timelapse/.venv`

### Error Trace
```
ImportError while loading conftest
tests/conftest.py:32: in <module>
    from tests._00_foundation.domain_imports import (
tests/_00_foundation/domain_imports.py:14: in <module>
    from src.bootstrap._03_testing.test_bootstrap import *
E   ModuleNotFoundError: No module named 'src'
```

### Root Cause Analysis
1. `tests/conftest.py` depends on `tests/_00_foundation/domain_imports.py`
2. `domain_imports.py` imports from `src.bootstrap._03_testing.test_bootstrap`
3. No `src/` directory exists at project root; the only `src/` found is inside `archive/`
4. The project is in early AES migration stage; `src/` package has not yet been restored/replaced

### Impact on Audit
- Automated baseline testing is **blocked** until the test bootstrap is repaired.
- This is an expected baseline finding for Task 1.
- The audit checklist above remains valid for manual inspection of each module's source files.

### Next Step
- Resolve `src/` package location or restore the test bootstrap before running automated checks.
- Once tests execute, rerun baseline and update this section with pass/fail counts.

---

*Generated by Task 1: Audit & Baseline — 2026-06-30*
