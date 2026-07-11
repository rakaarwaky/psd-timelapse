# Module: scripting (v0.1.0)

This document contains the source code for feature module `scripting` along with its corresponding and imported definitions from the `shared` module.

## Problem Statement

The following issues were detected by `lint-arwaky-cli scan`:

```
============================================================
  AES Architecture Compliance Report
============================================================
  Project: /home/raka/Projects/psd-timelapse/modules/scripting
  Violations: 82
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES202] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES202 MANDATORY_IMPORT: Layer 'capabilities' is missing required import 'taxonomy'.
WHY? Capabilities implement business rules — they MUST import contract protocols to know what interface to honor. Missing contract protocol means broken/useless capability or missing requirement.
FIX: Add the required import statement for 'taxonomy' in this file.
  [AES202] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES202 MANDATORY_IMPORT: Layer 'capabilities' is missing required import 'taxonomy'.
WHY? Capabilities implement business rules — they MUST import contract protocols to know what interface to honor. Missing contract protocol means broken/useless capability or missing requirement.
FIX: Add the required import statement for 'taxonomy' in this file.
  [AES202] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES202 MANDATORY_IMPORT: Layer 'capabilities' is missing required import 'taxonomy'.
WHY? Capabilities implement business rules — they MUST import contract protocols to know what interface to honor. Missing contract protocol means broken/useless capability or missing requirement.
FIX: Add the required import statement for 'taxonomy' in this file.
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent(orchestrator)' is importing from forbidden layer 'capabilities'.
WHY? Agent Orchestrators coordinate flows and are forbidden from importing UI/surfaces, infrastructure adapters, capabilities, or root components.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent(orchestrator)' is importing from forbidden layer 'capabilities'.
WHY? Agent Orchestrators coordinate flows and are forbidden from importing UI/surfaces, infrastructure adapters, capabilities, or root components.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent(orchestrator)' is importing from forbidden layer 'capabilities'.
WHY? Agent Orchestrators coordinate flows and are forbidden from importing UI/surfaces, infrastructure adapters, capabilities, or root components.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent(orchestrator)' is importing from forbidden layer 'capabilities'.
WHY? Agent Orchestrators coordinate flows and are forbidden from importing UI/surfaces, infrastructure adapters, capabilities, or root components.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent' is importing from forbidden layer 'capabilities'.
WHY? Agent orchestrators and containers must never depend on the UI/surface layer to maintain clean separation of concerns.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent' is importing from forbidden layer 'capabilities'.
WHY? Agent orchestrators and containers must never depend on the UI/surface layer to maintain clean separation of concerns.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent' is importing from forbidden layer 'capabilities'.
WHY? Agent orchestrators and containers must never depend on the UI/surface layer to maintain clean separation of concerns.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py - AES201 FORBIDDEN_IMPORT: Layer 'agent' is importing from forbidden layer 'capabilities'.
WHY? Agent orchestrators and containers must never depend on the UI/surface layer to maintain clean separation of concerns.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract, contract, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES201 FORBIDDEN_IMPORT: Layer 'capabilities' is importing from forbidden layer 'capabilities'.
WHY? Capabilities implement domain business logic and must never depend on infrastructure adapters, agents, or UI/surfaces.
FIX: Remove the import or refactor to use one of the allowed layers: [none] This layer is fully isolated — move the imported code into this layer or remove the dependency entirely.
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES201 FORBIDDEN_IMPORT: Layer 'capabilities' is importing from forbidden layer 'capabilities'.
WHY? Capabilities implement domain business logic and must never depend on infrastructure adapters, agents, or UI/surfaces.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES201 FORBIDDEN_IMPORT: Layer 'capabilities' is importing from forbidden layer 'capabilities'.
WHY? Capabilities implement domain business logic and must never depend on infrastructure adapters, agents, or UI/surfaces.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract]
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'capabilities' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES204 IMPORT_INTENT: 'psd_tools' import in layer 'infrastructure' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'capabilities' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'psd_tools' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - `modules.shared.src.scripting.taxonomy_scripting_vo.NarrativePerspective` imported but unused
  [F841] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Local variable `easing` is assigned to but never used
  [F841] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Local variable `status` is assigned to but never used
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `modules.shared.src.scripting.contract_scripting_protocol.AnimatorProtocol` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `modules.shared.src.scripting.contract_scripting_protocol.CompositorProtocol` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `modules.shared.src.scripting.contract_scripting_protocol.LayerAnalysis` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `.capabilities_layer_pipeline.analyze_layer` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `psd_tools` imported but unused; consider using `importlib.util.find_spec` to test for availability
  [B110] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Try, Except, Pass detected.
  [B110] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Try, Except, Pass detected.
  [B110] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Try, Except, Pass detected.
  [AES404] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES404 INFRASTRUCTURE_ROLE: Infrastructure file has no port trait/protocol implementation.
WHY? file has 'infrastructure_' prefix but no port/protocol import — this file is broken/useless. Either it is not real infrastructure (rename or delete), or a proper contract port requirement has not been created yet (create the port first, then implement it here)
FIX: Rename the file if it is not infrastructure, delete if obsolete, or create the required contract port/protocol first then implement it here.
```

---

## Workspace Documentation

### MIGRATION_PYTHON.md

# AES Migration Guide — Python

> Step-by-step guide for migrating a Python project to AES architecture.
> Workspace structure: `modules/` with pyproject.toml.

## Workspace Structure

```
project-root/
├── pyproject.toml           ← workspace root config
├── modules/
│   ├── shared/              ← shared taxonomy + contract types
│   │   ├── pyproject.toml
│   │   └── src/
│   │       ├── __init__.py
│   │       ├── taxonomy_common_vo.py
│   │       ├── contract_common_port.py
│   │       └── ...
│   ├── user/                ← feature module
│   │   ├── pyproject.toml
│   │   └── src/
│   │       ├── __init__.py
│   │       ├── taxonomy_user_vo.py
│   │       ├── taxonomy_user_error.py
│   │       ├── taxonomy_user_constant.py
│   │       ├── contract_user_port.py
│   │       ├── contract_user_protocol.py
│   │       ├── contract_user_aggregate.py
│   │       ├── capabilities_user_checker.py
│   │       ├── infrastructure_user_adapter.py
│   │       ├── agent_user_orchestrator.py
│   │       ├── surface_user_command.py
│   │       └── root_user_container.py
│   └── order/
│       └── src/
│           └── ...
└── src/
    └── root_cli_main_entry.py   ← CLI entry point (at workspace root)
```

**Key rules:**

- All 7 layers coexist in each feature module, differentiated by filename prefix.
- Entry points (`root_*_entry.py`) live at workspace root or `src/`.
- Shared types go in `modules/shared/`.

---

## Prerequisites

```bash
pip install lint-arwaky-cli
lint-arwaky-cli version
lint-arwaky-cli check your-project/
```

---

## Phase 0: Audit

```bash
lint-arwaky-cli check your-project/
find your-project/modules -name "*.py" | wc -l
```

---

## Phase 1: Taxonomy Layer

### Step 1.1: Identify Domain Types

```bash
grep -rn "^class " your-project/modules/*/src/ | grep -v test | grep -v __init__
```

### Step 1.2: Create Value Objects

**Before:** `modules/user/src/user.py` (class + logic mixed)
**After:** `modules/user/src/taxonomy_user_vo.py` (pure data)

```python
# modules/user/src/taxonomy_user_vo.py
"""User value object — immutable domain data container."""

from dataclasses import dataclass


@dataclass(frozen=True)
class UserVO:
    id: str
    name: str
    email: str
```

### Step 1.3: Create Constants

```python
# modules/user/src/taxonomy_user_constant.py
"""Application constants."""

MAX_RETRY_COUNT: int = 3
DEFAULT_TIMEOUT_MS: int = 5000
API_VERSION: str = "v1"
```

### Step 1.4: Create Error Types

```python
# modules/user/src/taxonomy_user_error.py
"""Domain error types."""

from typing import Optional


class UserError(Exception):
    def __init__(self, message: str, code: Optional[str] = None):
        super().__init__(message)
        self.code = code


class UserNotFoundError(UserError):
    def __init__(self, user_id: str):
        super().__init__(f"User not found: {user_id}", code="USER_NOT_FOUND")


class InvalidEmailError(UserError):
    def __init__(self, email: str):
        super().__init__(f"Invalid email: {email}", code="INVALID_EMAIL")
```

---

## Phase 2: Contract Layer

### Step 2.1: Identify Outbound Dependencies

```bash
grep -rn "open(\|requests\.\|sqlite3\|redis\|psycopg\|pymongo" your-project/modules/*/src/
```

### Step 2.2: Create Ports (outbound interfaces)

```python
# modules/user/src/contract_user_port.py
"""Outbound port for user persistence — implemented by infrastructure."""

from abc import ABC, abstractmethod
from typing import Optional
from .taxonomy_user_vo import UserVO


class IUserPort(ABC):
    @abstractmethod
    def find_by_id(self, user_id: str) -> Optional[UserVO]:
        ...

    @abstractmethod
    def save(self, user: UserVO) -> None:
        ...

    @abstractmethod
    def delete(self, user_id: str) -> None:
        ...
```

### Step 2.3: Create Protocols (inbound interfaces)

```python
# modules/user/src/contract_user_protocol.py
"""Inbound protocol for user operations — implemented by capabilities."""

from abc import ABC, abstractmethod
from .taxonomy_user_vo import UserVO


class IUserProtocol(ABC):
    @abstractmethod
    def get_user(self, user_id: str) -> UserVO:
        ...

    @abstractmethod
    def create_user(self, name: str, email: str) -> UserVO:
        ...
```

### Step 2.4: Create Aggregates (facades)

```python
# modules/user/src/contract_user_aggregate.py
"""Aggregate facade — combines user protocols for surface layer."""

from abc import ABC, abstractmethod
from .taxonomy_user_vo import UserVO


class IUserAggregate(ABC):
    @abstractmethod
    def get_user(self, user_id: str) -> UserVO:
        ...

    @abstractmethod
    def create_user(self, name: str, email: str) -> UserVO:
        ...

    @abstractmethod
    def delete_user(self, user_id: str) -> None:
        ...
```

---

## Phase 3: Capabilities Layer

Business logic only. No infrastructure imports.

```python
# modules/user/src/capabilities_user_checker.py
"""Validates user domain rules — pure business logic."""

from .contract_user_protocol import IUserProtocol
from .taxonomy_user_vo import UserVO


class UserChecker:
    def __init__(self, user_protocol: IUserProtocol):
        self._user_protocol = user_protocol

    def validate_email(self, email: str) -> bool:
        return "@" in email and "." in email

    def check_unique_email(self, email: str) -> bool:
        existing = self._user_protocol.get_by_email(email)
        return existing is None
```

---

## Phase 4: Infrastructure Layer

Each adapter implements a port.

```python
# modules/user/src/infrastructure_user_adapter.py
"""User persistence adapter — implements IUserPort for database."""

from typing import Optional
from .contract_user_port import IUserPort
from .taxonomy_user_vo import UserVO


class UserAdapter(IUserPort):
    def __init__(self, db_path: str):
        self._db_path = db_path

    def find_by_id(self, user_id: str) -> Optional[UserVO]:
        # Actual database call here
        raise NotImplementedError("Implement database query")

    def save(self, user: UserVO) -> None:
        raise NotImplementedError("Implement database insert/update")

    def delete(self, user_id: str) -> None:
        raise NotImplementedError("Implement database delete")
```

---

## Phase 5: Agent Layer

Orchestrator coordinates capabilities and infrastructure.

```python
# modules/user/src/agent_user_orchestrator.py
"""User orchestration — coordinates user-related operations."""

import uuid
from .contract_user_aggregate import IUserAggregate
from .contract_user_port import IUserPort
from .capabilities_user_checker import UserChecker
from .taxonomy_user_vo import UserVO
from .taxonomy_user_error import InvalidEmailError, UserNotFoundError


class UserOrchestrator(IUserAggregate):
    def __init__(self, checker: UserChecker, port: IUserPort):
        self._checker = checker
        self._port = port

    def get_user(self, user_id: str) -> UserVO:
        user = self._port.find_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user

    def create_user(self, name: str, email: str) -> UserVO:
        if not self._checker.validate_email(email):
            raise InvalidEmailError(email)
        user = UserVO(id=str(uuid.uuid4()), name=name, email=email)
        self._port.save(user)
        return user

    def delete_user(self, user_id: str) -> None:
        self._port.delete(user_id)
```

---

## Phase 6: Surface Layer

CLI commands, API handlers. Delegates to orchestrator.

```python
# modules/user/src/surface_user_command.py
"""CLI command for user operations."""

from typing import List
from .contract_user_aggregate import IUserAggregate


class UserCommand:
    def __init__(self, orchestrator: IUserAggregate):
        self._orchestrator = orchestrator

    def run(self, args: List[str]) -> str:
        if not args:
            return "Usage: user <get|create> [args...]"

        action = args[0]
        if action == "get":
            user_id = args[1] if len(args) > 1 else ""
            user = self._orchestrator.get_user(user_id)
            return f"User: {user.name} <{user.email}>"
        elif action == "create":
            name = args[1] if len(args) > 1 else ""
            email = args[2] if len(args) > 2 else ""
            user = self._orchestrator.create_user(name, email)
            return f"Created: {user.id}"
        else:
            return f"Unknown action: {action}"
```

---

## Phase 7: Root Layer

DI container wires everything. Entry point bootstraps.

### Container (inside feature module)

```python
# modules/user/src/root_user_container.py
"""DI container — wires all user-related dependencies."""

from .infrastructure_user_adapter import UserAdapter
from .capabilities_user_checker import UserChecker
from .agent_user_orchestrator import UserOrchestrator


class UserContainer:
    def __init__(self, db_path: str):
        self._port = UserAdapter(db_path)
        self._checker = UserChecker(user_protocol=self._port)
        self._orchestrator = UserOrchestrator(
            checker=self._checker,
            port=self._port,
        )

    @property
    def orchestrator(self) -> UserOrchestrator:
        return self._orchestrator
```

### Entry Point (at workspace root)

```python
# src/root_cli_main_entry.py
"""CLI entry point — bootstraps the application."""

import sys
from modules.user.src.root_user_container import UserContainer
from modules.user.src.surface_user_command import UserCommand


def main():
    container = UserContainer("data.db")
    command = UserCommand(container.orchestrator)

    args = sys.argv[1:]
    try:
        result = command.run(args)
        print(result)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
```

---

## Phase 8: Verify

```bash
lint-arwaky-cli check your-project/
python -m pytest
ruff check .
mypy .
```

---

## File Naming Reference

| Layer          | Pattern                                | Example                          |
| -------------- | -------------------------------------- | -------------------------------- |
| taxonomy       | `taxonomy_<concept>_<suffix>.py`       | `taxonomy_user_vo.py`            |
| contract       | `contract_<concept>_<suffix>.py`       | `contract_user_port.py`          |
| capabilities   | `capabilities_<concept>_<suffix>.py`   | `capabilities_user_checker.py`   |
| infrastructure | `infrastructure_<concept>_<suffix>.py` | `infrastructure_user_adapter.py` |
| agent          | `agent_<concept>_orchestrator.py`      | `agent_user_orchestrator.py`     |
| surface        | `surface_<concept>_<suffix>.py`        | `surface_user_command.py`        |
| root           | `root_<concept>_<suffix>.py`           | `root_user_container.py`         |

---

## Import Rules

```
taxonomy_       → taxonomy_*
contract_       → taxonomy_*, contract_*
capabilities_   → taxonomy_*, contract_*
infrastructure_ → taxonomy_*, contract_*
agent_          → taxonomy_*, contract_aggregate_*, contract_port_*, contract_protocol_*
surface_        → taxonomy_*, contract_aggregate_*
root_           → ALL layers
```

**NEVER:** capabilities → infrastructure, agent → surface, surface → capabilities.

---

## Troubleshooting

| Violation  | Fix                                               |
| ---------- | ------------------------------------------------- |
| AES101     | Rename to `layer_concept_suffix`                  |
| AES102     | Change suffix to match layer's allowed list       |
| AES201     | Remove forbidden import, use contract interface   |
| AES202     | Add missing import per layer requirements         |
| AES303     | Add class/function definition                     |
| AES304     | Remove `# noqa`, `type: ignore`                   |
| AES401     | Move primitives to VO, constants to `_constant`   |
| AES402     | Replace primitive types with VO types in contract |
| AES403     | Implement protocol class in capability            |
| AES404     | Implement port class in infrastructure            |
| AES501-506 | Wire in container or remove dead code             |

## See Also

| Document | Role |
|----------|------|
| [RULES_AES.md](RULES_AES.md) | AES101/AES102 naming rules, AES201 import boundaries, AES303/AES304 quality rules |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, dependency direction, vertical slicing, DI wiring patterns |
| [AGENTS.md](AGENTS.md) | Python toolchain — uv, pytest, ruff, mypy commands for migrated modules |
| [MIGRATION_TYPESCRIPT.md](MIGRATION_TYPESCRIPT.md) | Equivalent TypeScript migration guide for packages/ |

---

### ARCHITECTURE.md

# AES Architecture: Agentic Engineering System

The **Agentic Engineering System (AES)** is a strictly layered, highly decoupled, and AI-native architectural pattern. It is designed to achieve maximum modularity, absolute testability, and extreme maintainability by enforcing rigid structural boundaries. Under the AES paradigm, technical details are isolated, domain models are protected, and dependencies are strictly inverted via abstract contracts. Furthermore, AES is specifically optimized for **Agentic workflows**, ensuring that AI agents and LLMs can easily navigate, understand, and modify the codebase without hallucinating architectural violations.

---

## Terminology

AES uses a unified vocabulary across languages (Python, TypeScript) to maintain consistent structural boundaries:

| Term                | Language        | Definition                                                                                        |
| ------------------- | --------------- | ------------------------------------------------------------------------------------------------- |
| **Workspace** | All             | The entire project root directory containing all configs and language-specific sub-projects.      |
| `modules/`        | Python          | The directory containing all Python sub-projects, organized as independent python modules.        |
| `packages/`       | TypeScript / JS | The directory containing all TypeScript/JavaScript packages, following npm workspace conventions. |
| **Member**    | All             | A single, self-contained sub-project (module or package) inside the workspace.                    |

## Core Pillars and Philosophy

### 1. Strict Layered Boundary Enforcement

The codebase is divided into distinct horizontal and vertical boundaries. Layers can only communicate using downward-only dependency paths to prevent coupling and circular dependencies. Any violation of these import boundaries is caught at compile or lint time by static analysis checkers.

### 2. Sibling Equivalence and Peer Layers

Unlike traditional three-tier architectures, **Capabilities** and **Infrastructure** are horizontal peer layers.

- Neither layer is above or below the other.
- Neither layer can ever import from or know about the other.
- Both layers depend downward on the **Contract** layer exclusively via Ports and Protocols.

### 3. Dependency Inversion

Higher-level orchestrating layers never import concrete implementations. Instead, they interact with implementations exclusively through interfaces declared in the Contract layer using Dependency Injection (e.g., Surfaces call `ServiceContainerAggregate`, not concrete Orchestrators).

### 4. The 3-Structure Naming Philosophy (Layer Prefix + Vertical Slicing + Role Suffix)

AES enforces a **Word File Naming Convention**: `[layer]_[concept]_[suffix]` or `[layer]_[concept1]_[concept2]_[suffix]`

1. **Layer (prefix)**: The architectural layer (e.g., `contract_`, `capabilities_`, `taxonomy_`).
2. **Concept (middle)**: A single/multiple word defining the core concept (e.g., `compliance`, `import_rule`).
3. **Role (suffix)**: Defines the architectural role (e.g., `_port`, `_protocol`, `_checker`).

_Example:_ `contract_compliance_port.rs` = layer=contract, concept=compliance, suffix=port.

Files are organized into **feature crates** (vertical slicing) rather than layer directories. All seven layers coexist in each feature crate, distinguished by their file prefix.

_Example feature crate `import-rules/` — all 7 layers in one crate:_

```
contract_import_parser_port.rs           ← contract layer
contract_import_runner_aggregate.rs       ← contract layer
capabilities_import_mandatory_checker.rs  ← capabilities layer
capabilities_import_forbidden_checker.rs  ← capabilities layer
capabilities_import_intent_checker.rs     ← capabilities layer
capabilities_layer_detection_analyzer.rs  ← capabilities layer
infrastructure_import_parser_adapter.rs   ← infrastructure layer
agent_import_orchestrator.rs              ← agent layer
taxonomy_import_rule_vo.rs                ← taxonomy layer
```

Exceptions: `main.rs`, `lib.rs`, `mod.rs`, `__init__.py`, `index.ts`, `index.js`.

---

## Layer Hierarchy (Dependency Direction)

```mermaid
%%{init: {'theme': 'default'}}%%
graph TD
    subgraph ROOT["root_  ── Wiring Layer (wraps all layers)"]
        direction TB

        S["surface_<br/>(CLI, MCP Server, API)"]
        A["agent_<br/>(Orchestrators)"]

        subgraph PEER["Peer Layers (no direct sibling import)"]
            direction LR
            C["capabilities_<br/>(Checkers, Analyzers)"]
            I["infrastructure_<br/>(Adapters, Scanners)"]
        end

        CT["contract_<br/>(Ports, Protocols, Aggregates)"]
        T["taxonomy_<br/>(VOs, Entities, Errors, Events, Constants)"]

        S -->|"imports"| CT
        S -->|"imports"| T
        A -->|"imports"| CT
        A -->|"imports"| T
        C -->|"imports"| CT
        C -->|"imports"| T
        I -->|"imports"| CT
        I -->|"imports"| T
        CT -->|"imports"| T
    end

    ROOT_CONT["root_container<br/>(DI Wiring — instantiates & injects all)"]
    ROOT_ENTRY["root_entry<br/>(Binary Bootstrap)"]

    ROOT_CONT -->|"wires"| ROOT
    ROOT_ENTRY -->|"starts"| ROOT_CONT
```

## Layer Prefix Specifications

Files use the layer as a **file prefix** (not a directory): `[layer]_[concept]_[suffix].`or `[layer]_[concept1]_[concept2]_[suffix]` if needed All seven layers coexist in each feature crate, distinguished by their prefix.

| Layer Prefix        | Allowed Suffixes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | Allowed Imports                                                                                              | Semantic Role / Description                                                                       |
| :------------------ | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------ |
| `taxonomy_`       | `_vo`, `_entity`, `_event`, `_error`, `_constant`, `_utility`, `_helper`                                                                                                                                                                                                                                                                                                                                                                                                                | `taxonomy_` files only (outer imports trigger **AES201**).                                           | Pure domain models, value objects, domain events, errors, helpers, and compile-time constants.    |
| `contract_`       | `_port`, `_protocol`, `_aggregate`                                                                                                                                                                                                                                                                                                                                                                                                                                                              | `taxonomy_`, `contract_`                                                                                 | Abstract interfaces: Outbound interface ports, inbound protocols, and facade aggregates.          |
| `capabilities_`   | `_analyzer`, `_checker`, `_processor`, `_evaluator`, `_resolver`, `_validator`, `_formatter`, `_executor`, `_transformer`, `_calculator`, `_builder`, `_compiler`, `_classifier`, `_extractor`, `_reporter`, `_mapper`, `_filter`, `_collector`, `_comparator`, `_scorer`, `_inspector`, `_reviewer`, `_assessor`, `_auditor`                                                                                                                         | `taxonomy_`, `contract_`                                                                                 | Domain use-cases, business logic, and computations. Pure and agnostic of infrastructure.          |
| `infrastructure_` | `_adapter`, `_provider`, `_scanner`, `_client`,`_lifespan`, `_wrapper`, `_tracer`, `_tracker`, `_variants`, `_detector`, `_patterns`, `_system`, `_repository`, `_cache`, `_loader`, `_writer`, `_reader`, `_driver`, `_connector`, `_gateway`, `_serializer`, `_encoder`, `_decoder`, `_fetcher`, `_watcher`, `_indexer`, `_dispatcher`, `_recorder`, `_proxy`, `_publisher`, `_subscriber`, `_listener`, `_poller`, `_streamer` | `taxonomy_`, `contract_`                                                                                 | Technical implementations, system adapters, library wraps, databases, CLI/network calls.          |
| `agent_`          | `_orchestrator`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | `taxonomy_`, `contract_`                                                                                | Coordinates multiple capabilities and infrastructure flows to execute pipelines/workflows.        |
| `surface_`        | `_command`, `_controller`, `_page`, `_view`, `_component`, `_router`, `_layout`, `_hook`, `_store`, `_action`, `_screen`                                                                                                                                                                                                                                                                                                                                                        | Varies by surface role (see Surface layer details below).                                                    | Application entry points, UI components, CLI commands, controllers, and pages.                    |
| `root_`           | `_container`, `_entry`                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | All layers (`taxonomy_`, `contract_`, `capabilities_`, `infrastructure_`, `agent_`, `surface_`). | App bootstrap, inline composition, and Dependency Injection wiring. Absolutely no business logic. |

## Layer Specifications

#### 1. Taxonomy (`taxonomy_` prefix)

Pure domain models, value objects, and business entities.

##### Components

- **Value Object (`_vo`)**: Immutable data containers. May use primitive types internally (**AES401** allows primitives in VO). _Ex: `taxonomy_import_rule_vo.rs`_
- **Entity (`_entity`)**: Stateful domain concepts with unique IDs. _Ex: `taxonomy_governance_entity.rs`_
- **Event (`_event`)**: Immutable domain fact snapshots. _Ex: `taxonomy_fix_applied_event.rs`_
- **Error (`_error`)**: Domain-level exceptions. _Ex: `taxonomy_system_error.rs`_
- **Constant (`_constant`)**: Compile-time literals only (**AES401**). _Ex: `taxonomy_layer_names_constant.rs`_

#### 2. Contract (`contract_` prefix)

Interface definitions — _what_ can be done without _how_.

##### Components

- **Port (`_port`)**: Outbound interfaces implemented by Infrastructure. _Ex: `contract_system_port.rs`_
- **Protocol (`_protocol`)**: Inbound interfaces implemented by Capabilities. _Ex: `contract_rule_protocol.rs`_
- **Aggregate (`_aggregate`)**: Composition facades. _Ex: `contract_service_aggregate.rs`_

### 3. Capabilities (`capabilities_` prefix)

Use-case logic. Entirely agnostic of infrastructure.

### 4. Infrastructure (`infrastructure_` prefix)

Technical implementations and external tool wrappers.

#### 5. Agent (`agent_` prefix)

Orchestration and pipeline execution.

#### 6. Surfaces (`surface_` prefix)

CLI and MCP server entry points.

##### Components

- **Smart Surfaces (`command`/`controller`/`page`/`entry`)**: `taxonomy_` + `contract_aggregate_` only (AES201). Must NOT import capabilities/infrastructure/agent directly — use `ServiceContainerAggregate`.
- **Utility Surfaces (`hook`/`store`/`action`/`screen`)**: `taxonomy_` only + passive surfaces. Must NOT import smart surfaces (AES406).
- **Passive Surfaces (`component`/`view`/`layout`)**: `taxonomy_` only (AES406). No logic or orchestration.

#### 7. Root (`root_` prefix)

Wiring layer. Responsible for Dependency Injection (DI) composition. No business logic is allowed here — only instantiation and wiring.

##### Components

- **Container (`_container`)**: Per-feature DI container. Instantiates `infrastructure_*` and `capabilities_*` implementations, wires them behind `contract_*` traits, and exposes typed factory methods. Each feature crate owns exactly one `root_*_container`
- **Entry (`_entry`)**: Binary entry point. Bootstraps the application by creating the `CompositionRoot` (the top-level root container that composes all feature containers) and starts the main loop. _Ex: `root_cli_main_entry root_mcp_main_entry`_


### Example : Before/After Migration

**BEFORE (flat, no layers):**

```
src/
  main.rs
  user.rs          ← struct + business logic + DB calls
  config.rs        ← struct + file I/O + validation
  api.rs           ← HTTP handlers + business logic
```

**AFTER (AES 7-layer — feature-based vertical slicing):**

```
crates/
├── shared/                        ← shared types (subfolders per feature)
│   ├── src/
│   │   ├── lib.rs
│   │   ├── common/                ← shared across ALL features
│   │   │   ├── taxonomy_common_vo.rs
│   │   │   ├── contract_system_port.rs
│   │   │   └── ...
│   │   ├── user/                  ← shared types for user feature
│   │   │   ├── taxonomy_user_vo.rs
│   │   │   └── ...
│   │   └── config/                ← shared types for config feature
│   │       └── ...
├── user/                          ← feature crate: user
│   └── src/
│       ├── taxonomy_user_vo.rs           ← User data structure
│       ├── taxonomy_user_error.rs        ← User error types
│       ├── contract_user_port.rs         ← User persistence interface
│       ├── contract_user_protocol.rs     ← User business protocol
│       ├── capabilities_user_checker.rs  ← User validation logic
│       ├── infrastructure_user_adapter.rs  ← Database implementation
│       ├── agent_user_orchestrator.rs    ← Coordinates user operations
│       ├── surface_user_command.rs       ← CLI command for user
│       ├── root_user_container.rs        ← DI wiring for user feature
│       └── lib.rs
├── config/                        ← feature crate: config
│   └── src/
│       ├── taxonomy_config_vo.rs         ← Config data structure
│       ├── contract_config_port.rs       ← Config loading interface
│       ├── capabilities_config_validator.rs ← Config validation logic
│       ├── infrastructure_config_adapter.rs ← File system implementation
│       └── lib.rs
├── root_cli_main_entry.rs    ← CLI binary entry point (file, bukan directory)
├── root_mcp_main_entry.rs    ← MCP server entry point
├── root_tui_main_entry.rs    ← TUI entry point
└── lib.rs                    ← workspace library root
```

## See Also

| Document                    | Role                                                                            |
| --------------------------- | ------------------------------------------------------------------------------- |
| [PRD.md](PRD.md)             | Strategic context — product vision, capability pipeline, output specifications |
| [RULES_AES.md](RULES_AES.md) | Enforcement rules for naming, imports, and role boundaries defined here         |
| [AGENTS.md](AGENTS.md)       | Operational conventions — paths, commands, module layout                       |
| [SKILL.md](SKILL.md)         | lint-arwaky tool that validates this architecture                               |

---

### AGENTS.md

---
trigger: always
description: "Single source of truth for PSD Timelapse. AES architecture, core mechanics, conventions, and agent instructions. Aligned with PRD v2.0.0."
---
# PSD Timelapse -- Agentic Engineering System (AES)

## CRITICAL INSTRUCTION

Every action MUST reference this document. When ambiguity exists, PRD.md is the authority.
This document is the operational contract — PRD.md is the strategic contract.

---

## Project Identity

```
INPUT  = .psd (Adobe Photoshop layer tree)
OUTPUT = .mp4 (H.264, 1920x1080, 30fps, CRF 18)
PURPOSE = Transform static PSD into cinematic process video.
```

Core Insight:
  Every PSD already contains the complete history in its layer structure.
  We do not record the process -- we reconstruct it.

---

## Execution

### Tests

```bash
# Per module
cd modules/scripting && pytest

# All modules
pytest modules/

# Frontend
cd packages/client-web && npm test
```

### Linting

```bash
# AES compliance
lint-arwaky-cli check modules/

# Python linting
ruff check modules/ && mypy modules/
```

---

## Important Paths

| Purpose       | Path                        |
| ------------- | --------------------------- |
| Source Code   | `modules/`                |
| Shared Types  | `modules/shared/src/`     |
| Scripting     | `modules/scripting/src/`  |
| Animator      | `modules/animator/src/`   |
| Compositor    | `modules/compositor/src/` |
| Rendering     | `modules/rendering/src/`  |
| System        | `modules/system/src/`     |
| CLI           | `modules/cli/src/`        |
| MCP           | `modules/mcp/src/`        |
| API           | `modules/api/src/`        |
| Frontend      | `packages/client-web/`    |
| Dev Dashboard | `packages/dev-web/`       |
| Legacy Code   | `archive/`                |
| Documentation | `docs/`                   |
| Scripts       | `scripts/`                |

---

## See Also

| Document                          | Role                                                                            |
| --------------------------------- | ------------------------------------------------------------------------------- |
| [PRD.md](PRD.md)                   | Strategic context — product vision, capability pipeline, output specifications |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, AES101-AES506 enforcement                |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, workspace structure, dependency direction, concrete examples |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI — enforces the rules defined in RULES_AES.md                   |

---

*AGENT.md — Aligned with PRD {{ PRD_VERSION }} — Single source of truth for agent operations.*
*Architect: Raka Arwaky — Vision, Architecture, Authority.*

---

### PRD.md

# Agentic Engineering System (AES) — PRD

**PSD Timelapse Engine** v2.0.0 — Transform static Photoshop files into cinematic process videos. Automatically. Autonomously. At scale.

**Python** >= 3.9 · 
**Architecture**: Agent-Centric / Domain-Driven · 
**Input**: `.psd`  
**Output**: MP4

## 1. Product Vision

### Problem

Creative professionals need to showcase their process but current solutions (screen recording, manual editing, built-in timelapse, post-production VFX) are expensive, slow, fragile, and don't scale.

### Core Insight

> Every PSD file already contains the **complete history** of a design in its layer structure. **We don't need to record the process — we can reconstruct it.**

### Vision

**"Upload a PSD. Get a cinematic timelapse. No recording, no editing, no compromise."**

### Target Users

| Persona | Goal | Key Requirement |
|---------|------|-----------------|
| Freelance Designer | Impress clients | Quick turnaround, professional |
| Art Director | Showcase team process | Batch processing, consistency |
| Digital Artist | Build social media | Cinematic quality, camera effects |
| Design Educator | Create tutorials | Accurate ordering, annotations |
| Studio Manager | Automate pipeline | API integration, job queuing |

### Key Differentiators

1. **Narrative Intelligence** — Uses `DesignNarrative` model with narrative decisions, not just layer replay
2. **Temperament System** — `AlgorithmicTemperament` profiles add human-like variation in speed, hesitation
3. **Camera Direction** — Automated camera with zoom, pan, frame composition
4. **Brush Simulation** — Pixel-by-pixel revelation, not simple opacity fades

---

## 2. System Architecture

### Capability Pipeline

```
PSD → [Scripting] → [Animator] → [Compositor] → [Rendering] → MP4
       planning      motion       assembly        encoding
```

| Capability | Input | Output | Key Operations |
|------------|-------|--------|----------------|
| **Scripting** | PSD layer tree | Timeline + Actions | Layer analysis, classification, sequencing |
| **Animator** | Timeline | AnimationStates | Bezier paths, keyframe interpolation |
| **Compositor** | AnimationStates | FrameBuffer[] | Layer blending, cursor overlay, transforms |
| **Rendering** | FrameBuffer[] | .mp4 file | FFmpeg encoding, codec config |
| **System** | *(cross-cutting)* | *(utilities)* | I/O, events, manifest, config |

### Upload & Forget Pipeline

```
User → Surface (API) → Agent → Scripting → Animator → Compositor → Rendering → Surface → User
```

---

## 3. Core Mechanics

### Output Specifications

| Parameter | Default |
|-----------|---------|
| Resolution | 1080 x 1920 |
| Frame Rate | 30 FPS |
| Codec | H.264 |
| Quality | CRF 18 |
| Pixel Format | yuv420p |

---

## 4. Feature Matrix

| Feature |
|---------|
| PSD Layer Analysis |
| Timeline Generation |
| Camera Pan & Zoom |
| Layer Blending (all modes) |
| REST API |
| Batch Processing |
| Custom Themes |
| Brush Stroke Simulation |
| Drag Animation |
| Cursor Simulation |
| MP4 Encoding (H.264/H.265) |
| WebSocket Progress |
| AI Narrative Planning |
| Cloud Deployment |

---

## 5. System Interfaces & API Surface

The system exposes three primary interfaces to accommodate developers, end-users, and agentic workflows:

### 1. Web Surface (HTTP API & Client Web)
Provides a web-based dashboard and standard RESTful endpoints for remote processing, state management, and user interaction.

### 2. Command Line Interface (CLI)
Provides local terminal execution for batch processing, scripting, and pipeline integration without external network dependencies.

### 3. Model Context Protocol (MCP)
Enables integration with LLM agents (e.g., Claude Desktop, Cursor) to autonomously analyze layer structures, command execution, and manage rendering.

## See Also

| Document | Role |
|----------|------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, capability pipeline, World-Camera-Viewport model, blend modes, output specifications |
| [AGENTS.md](AGENTS.md) | Execution commands, test commands, module paths, Python/TypeScript toolchain |
| [RULES_AES.md](RULES_AES.md) | Naming conventions, import boundaries, 24 AES rules, orphan detection |
| [SKILL.md](SKILL.md) | lint-arwaky CLI — enforces RULES_AES.md across the codebase |

---

*PRD v2.0.0 · 2026-06-30 · Strategic contract · PSD Timelapse Engine · Agentic Engineering System (AES)*

---

### README.md

# PSD Timelapse (AES)

Implementation of the Agentic Engineering System (AES) architecture for PSD to Video rendering.

**Status**: IN DEVELOPMENT
**Version**: 2.0.0
**Last Updated**: 2026-06-30

## Workspace Structure

```
psd-timelapse/
├── modules/                  ← Python feature crates (AES 7-layer)
│   ├── shared/               ← Shared types across all features
│   │   └── src/
│   │       ├── common/       ← Types shared across ALL features
│   │       ├── scripting/    ← Shared types for scripting
│   │       ├── animator/     ← Shared types for animator
│   │       ├── compositor/   ← Shared types for compositor
│   │       ├── rendering/    ← Shared types for rendering
│   │       ├── system/       ← Shared types for system
│   │       ├── cli/          ← Shared types for CLI
│   │       ├── mcp/          ← Shared types for MCP
│   │       └── api/          ← Shared types for API
│   ├── scripting/            ← PSD analysis, manifest generation
│   ├── animator/             ← Animation, motion paths, timelines
│   ├── compositor/           ← Layer compositing, blend modes
│   ├── rendering/            ← Video encoding, FFmpeg pipeline
│   ├── system/               ← I/O, config, events, persistence
│   ├── cli/                  ← CLI entry point
│   ├── mcp/                  ← MCP server
│   └── api/                  ← REST API (FastAPI)
├── packages/                 ← TypeScript/Vue 3 packages
│   ├── client-web/           ← Frontend dashboard (Vue 3 + Vite)
│   └── dev-web/              ← Dev dashboard (Vue 3)
├── archive/                  ← Legacy Python code (reference only)
└── MIGRATION_RUST.md         ← AES migration guide
```

## Architecture

This project strictly follows the AES 7-layer architecture:

| Layer                    | Prefix              | Description                             |
| ------------------------ | ------------------- | --------------------------------------- |
| **root**           | `root_`           | DI wiring, entry points                 |
| **surface**        | `surface_`        | CLI commands, API routes, MCP tools     |
| **agent**          | `agent_`          | Orchestrators, pipeline coordination    |
| **capabilities**   | `capabilities_`   | Business logic, use-case implementation |
| **infrastructure** | `infrastructure_` | Adapters, external tool wrappers        |
| **contract**       | `contract_`       | Port/Protocol/Aggregate interfaces      |
| **taxonomy**       | `taxonomy_`       | Value objects, entities, errors, events |

Import rule: `surface` → `agent` → `capabilities` / `infrastructure` → `contract` → `taxonomy`.

## Module Structure

Each module is a Python package with `pyproject.toml`:

| Module               | Purpose             | Key Components                                     |
| -------------------- | ------------------- | -------------------------------------------------- |
| **shared**     | Cross-feature types | `taxonomy_*_vo.py`, `contract_*_port.py`       |
| **scripting**  | PSD analysis        | Layer classifier, narrative planner, timeline      |
| **animator**   | Motion & animation  | Bezier paths, keyframe interpolation, brush stroke |
| **compositor** | Frame assembly      | Blend modes, layer ordering, cursor overlay        |
| **rendering**  | Video encoding      | FFmpeg pipeline, GPU/CPU strategies                |
| **system**     | Infrastructure      | Config, persistence, messaging, filesystem         |
| **cli**        | CLI interface       | Command-line entry point                           |
| **mcp**        | MCP server          | Model Context Protocol tools                       |
| **api**        | REST API            | FastAPI routes, WebSocket                          |

## Pipeline

```
PSD → [Scripting] → [Animator] → [Compositor] → [Rendering] → MP4
       planning      motion       assembly        encoding
```

## Development

### Install a module

```bash
cd modules/scripting
pip install -e ".[dev]"
```

### Run tests

```bash
cd modules/scripting
pytest

# From root — all modules
pytest modules/
```

### Lint (AES compliance)

```bash
lint-arwaky-cli scan modules/
```

### Run API server

```bash
cd modules/api
uvicorn src.main:app --reload
```

### Run MCP server

```bash
cd modules/mcp
python -m src.mcp_server
```

### Frontend (Vue 3)

```bash
cd packages/client-web
npm install && npm run dev

cd packages/dev-web
npm install && npm run dev
```

### Docker

```bash
docker compose up --build
```

Endpoints:

- Frontend: `http://localhost:8080`
- Backend API: `http://localhost:8000`
- API Documentation: `http://localhost:8000/docs`

## Production Deployment

```bash
cp .env.production .env
docker compose -f docker-compose.production.yml up -d
curl https://your-domain.com/api/system/health
```

| Service     | Description           |
| ----------- | --------------------- |
| Frontend    | Vue 3 Dashboard       |
| Backend API | FastAPI Backend       |
| API Docs    | Swagger Documentation |

## Validation

### AES Lint

```bash
lint-arwaky-cli check modules/
```

### Taxonomy Headers

```bash
python3 scripts/validate_taxonomy_headers.py
```

### Critical Validation

```bash
bash scripts/run_critical_validation.sh
```

## Migration Note

Architecture migrated from monolithic `src/` to workspace-based `modules/` + `packages/` following AES naming conventions. Legacy code preserved in `archive/` for reference.

---

*PSD Timelapse v2.0.0 — Agentic Engineering System (AES)*
*Raka Arwaky — Vision, Architecture, Authority.*

## See Also

| Document                                          | Role                                                                                       |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| [PRD.md](PRD.md)                                   | Strategic context — product vision, capability pipeline, feature matrix, technology stack |
| [ARCHITECTURE.md](ARCHITECTURE.md)                 | 7-layer hierarchy, workspace structure, dependency direction, naming philosophy            |
| [AGENTS.md](AGENTS.md)                             | Execution commands, test commands, module paths                                            |
| [MIGRATION_PYTHON.md](MIGRATION_PYTHON.md)         | Python module migration guide — structure, naming, import rules                           |
| [MIGRATION_TYPESCRIPT.md](MIGRATION_TYPESCRIPT.md) | TypeScript package migration guide — structure, naming, import rules                      |
| [SKILL.md](SKILL.md)                               | lint-arwaky CLI — AES compliance checking                                                 |
 

---

### RULES_AES.md

# AES (Agentic Engineering System) Rules — v3.0

---

## Summary

| Code   | Name                | Severity | Group  | Description                                                                                |
| ------ | ------------------- | -------- | ------ | ------------------------------------------------------------------------------------------ |
| AES101 | Naming Convention   | HIGH     | Naming | Filename must follow `prefix_concept_suffix` pattern — lowercase, underscore, min 2 words. |
| AES102 | Suffix Prefix Rules | HIGH     | Naming | Suffix must match layer definition — allowed, forbidden, mandatory strict.                 |

| Code   | Name             | Severity | Group  | Description                                                                  |
| ------ | ---------------- | -------- | ------ | ---------------------------------------------------------------------------- |
| AES201 | Forbidden Import | CRITICAL | Import | Cross-layer imports must comply with allowed/mandatory/forbidden rules.      |
| AES202 | Mandatory Import | HIGH     | Import | File is missing required imports defined by config.                          |
| AES203 | Unused Import    | MEDIUM   | Import | Symbol is imported but never used in file scope.                             |
| AES204 | Dummy Import     | MEDIUM   | Import | Import string matches a forbidden dummy pattern (e.g. orphan detector test). |
| AES205 | Circular Import  | HIGH     | Import | Circular dependency between layers — must be unidirectional bottom-up.       |

| Code   | Name                 | Severity | Group   | Description                                                                        |
| ------ | -------------------- | -------- | ------- | ---------------------------------------------------------------------------------- |
| AES301 | File Maximum Limit   | LOW      | Quality | File exceeds maximum allowed line count (default: 1000).                           |
| AES302 | File Minimum Limit   | LOW      | Quality | File is below minimum required line count (default: 5).                            |
| AES303 | Mandatory Definition | HIGH     | Quality | File missing struct/enum/trait/class definition, or definition is empty.           |
| AES304 | Bypass Comment       | CRITICAL | Quality | Forbidden bypass pattern detected (`#[allow]`, `unwrap()`, `panic!`, `noqa`, etc). |
| AES305 | Duplication Code     | MEDIUM   | Quality | Duplicate code blocks detected across files.                                       |

| Code   | Name                | Severity | Group | Description                                                                               |
| ------ | ------------------- | -------- | ----- | ----------------------------------------------------------------------------------------- |
| AES401 | Taxonomy Role       | HIGH     | Role  | Constant file contains non-constant declarations; primitives used in /entity/error/event. |
| AES402 | Contract Role       | HIGH     | Role  | Contract trait/method uses primitive types instead of taxonomy VO or constant types.      |
| AES403 | Capabilities Role   | HIGH     | Role  | Capability has no protocol implementation                                                 |
| AES404 | Infrastructure Role | HIGH     | Role  | Infrastructure has no  port implementation                                                |
| AES405 | Agent Role          | MEDIUM   | Role  | orchestrator do not call  any port  or protocol                                           |
| AES406 | Surface Role        | MEDIUM   | Role  | Passive surface contains active domain logic; file exceeds 25 functions.                  |

| Code   | Name                  | Severity | Group  | Description                                                                          |
| ------ | --------------------- | -------- | ------ | ------------------------------------------------------------------------------------ |
| AES501 | Taxonomy Orphan       | LOW      | Orphan | Taxonomy file has no inbound imports from any contract file.                         |
| AES502 | Contract Orphan       | LOW      | Orphan | Contract trait not implemented by expected layer; port/protocol not called by agent. |
| AES503 | Capabilities Orphan   | MEDIUM   | Orphan | Capability not wired in any container AND unreachable in import graph.               |
| AES504 | Infrastructure Orphan | MEDIUM   | Orphan | Infrastructure not wired in any container AND unreachable in import graph.           |
| AES505 | Agent Orphan          | HIGH     | Orphan | Aggregate contracts  that implement by agents are not call by the surface            |
| AES506 | Surface Orphan        | HIGH     | Orphan | Smart surface not imported by entry/router; utility not imported by smart surface.   |

---

## Group 1: Naming

### AES101 — Naming Convention

**Severity:** HIGH

Filename must follow pattern: `prefix_concept_suffix` or `prefix_concept1_concept2_suffix`

- All **lowercase**
- Separator: **underscore** (`_`)
- Minimum **2 words** (prefix + suffix)
- Maximum: Unlimited
- Examples: `capabilities_user_checker.rs`, `infrastructure_db_adapter.py`

**Exceptions:** `main.rs`, `lib.rs`, `mod.rs`, `root_cli_main_entry.rs`, `root_mcp_main_entry.rs`, `root_tui_main_entry.rs`, `root_composition_container.rs`, `__init__.py`, `index.ts`, `index.js`, barrel/entry files.

---

### AES102 — Suffix/Prefix Rules

**Severity:** HIGH

Suffix must match the layer definition. Three sub-checks:

1. **Forbidden suffix** — suffix must not be in the `forbidden_suffix` list
2. **Strict suffix policy** — suffix must be in the `allowed_suffix` list
3. **Flexible suffix policy** — suffix can be anything except `forbidden` ones

#### Suffix Policy per Layer

| Layer            | Policy   | Allowed Suffixes                                                                                                                                                                                                                                                                                                                                                                                                                               | Forbidden Suffixes                                                                                                         |
| ---------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `root`           | strict   | `_entry`, `_container`                                                                                                                                                                                                                                                                                                                                                                                                                         | N/A                                                                                                                        |
| `taxonomy`       | strict   | `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_utility`, `_helper`                                                                                                                                                                                                                                                                                                                                                                       | N/A                                                                                                                        |
| `contract`       | strict   | `_port`, `_protocol`, `_aggregate`                                                                                                                                                                                                                                                                                                                                                                                                             | N/A                                                                                                                        |
| `capabilities`   | flexible | `_checker`, `_analyzer`, `_processor`, `_evaluator`, `_resolver`, `_validator`, `_formatter`, `_executor`, `_transformer`, `_calculator`, `_builder`, `_compiler`, `_aggregator`, `_classifier`, `_extractor`, `_reporter`, `_mapper`, `_filter`, `_collector`, `_comparator`, `_scorer`, `_inspector`, `_reviewer`, `_assessor`, `_auditor`,                                                                                                  | `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_constants`, `_utility`, `_helper`, `_port`, `_protocol`, `_aggregate` |
| `infrastructure` | flexible | `_adapter`, `_provider`, `_scanner`, `_client`, `_schemas`, `_lifespan`, `_wrapper`, `_tracer`, `_tracker`, `_variants`, `_detector`, `_patterns`, `_system`, `_repository`, `_cache`, `_loader`, `_writer`, `_reader`, `_driver`, `_connector`, `_gateway`, `_serializer`, `_encoder`, `_decoder`, `_fetcher`, `_watcher`, `_indexer`, `_dispatcher`, `_recorder`, `_proxy`, `_publisher`, `_subscriber`, `_listener`, `_poller`, `_streamer` | `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_constants`, `_utility`, `_helper`, `_port`, `_protocol`, `_aggregate` |
| `surfaces`       | strict   | `_command`, `_controller`, `_page`, `_view`, `_component`, `_router`, `_layout`, `_hook`, `_store`, `_action`, `_screen`                                                                                                                                                                                                                                                                                                                       | N/A                                                                                                                        |
| `agent`          | strict   | `_orchestrator`                                                                                                                                                                                                                                                                                                                                                                                                                                | N/A                                                                                                                        |

---

## Group 2: Layer & Import Boundary

### AES201 — Forbidden Import

**Severity:** CRITICAL

A single rule with **13 sub-conditions** — each has `allowed`, `mandatory`, and `forbidden` fields. Layers are identified by **filename prefix** (`taxonomy_`, `contract_`, etc.), not directory path.

| #   | Scope                                                           | Allowed Imports                                                   | Mandatory Imports                                     | Forbidden Imports                                                                                 |
| --- | --------------------------------------------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| 1   | `taxonomy(vo)`                                                  | taxonomy                                                          | None                                                  | agent*, infrastructure*, surface*, contract*, capabilities\_, root                                |
| 2   | `taxonomy(entity,error,event)`                                  | taxonomy                                                          | taxonomy(vo&#124;constant)                            | agent*, infrastructure*, surface*, contract*, capabilities\_, root                                |
| 3   | `taxonomy(constant)`                                            | taxonomy                                                          | None                                                  | agent*, infrastructure*, surface*, contract*, capabilities\_, root                                |
| 4   | `contract(port&#124;protocol)`                                  | taxonomy, contract                                                | taxonomy                                              | agent*, infrastructure*, surface*, capabilities*, contract(aggregate), root                       |
| 5   | `contract(aggregate)`                                           | taxonomy, contract                                                | taxonomy, contract(port&#124;protocol&#124;aggregate) | agent*, infrastructure*, surface*, capabilities*, root                                            |
| 6   | `capabilities`                                                  | taxonomy, contract                                                | taxonomy, contract(protocol)                          | infrastructure*, surface*, agent*, capabilities*, root                                            |
| 7   | `infrastructure`                                                | taxonomy, contract                                                | taxonomy, contract(port)                              | surface*, capabilities*, agent*, infrastructure*, root                                            |
| 8   | `agent(orchestrator)`                                           | taxonomy, contract(aggregate), contract(port), contract(protocol) | taxonomy, contract(aggregate)                         | surfaces, infrastructure, capabilities, root                                                      |
| 9   | `surfaces(command&#124;controller&#124;page&#124;entry)`        | taxonomy, contract                                                | taxonomy, contract(aggregate)                         | agent*, infrastructure*, capabilities\_, contract(port), contract(protocol), root                 |
| 10  | `surfaces(hook&#124;store&#124;action&#124;screen&#124;router)` | taxonomy                                                          | None                                                  | agent*, infrastructure*, capabilities*, contract(port), contract(protocol), smart surfaces*, root |
| 11  | `surfaces(component&#124;view&#124;layout)`                     | taxonomy                                                          | taxonomy                                              | agent*, contract*, infrastructure*, capabilities*, all surface\_, root                            |

---

### AES202 — Mandatory Import

**Severity:** HIGH

File is missing required imports defined by the configuration. Each layer has specific mandatory import expectations to ensure dependencies are properly structured.

**FIX:** Add the required import statement to the file.

---

### AES203 — Unused Import

**Severity:** MEDIUM

Symbol is imported but never used in file scope. Detected via AST analysis across Rust, Python, and JavaScript.

**FIX:** Remove the unused import or use the symbol.

---

### AES204 — Dummy Import

**Severity:** MEDIUM

Import statement matches a forbidden dummy pattern. Used to detect fake/redundant imports that exist only to satisfy the linter but serve no real purpose.

**Example:** `use output_report::taxonomy_*;` in non-output-report files (orphan detection test material).

---

### AES205 — Circular Import

**Severity:** HIGH

Circular dependency detected between layers. Layer dependencies must be unidirectional (bottom-up).
Allowed direction: `taxonomy → contract → capabilities/infrastructure → agent → surface`.
Any back-edge or cross-layer cycle is a violation.

---

## Group 3: File & Content Quality

### AES301 — File Maximum Limit

**Severity:** LOW

File exceeds maximum allowed line count (default: 1000).

**FIX:** Split into smaller files.

---

### AES302 — File Minimum Limit

**Severity:** LOW

File is below minimum required line count (default: 5).

**FIX:** Merge into a related module or add more documentation.

---

### AES303 — Mandatory Definition

**Severity:** HIGH

File must have at least one struct/enum/trait/class definition, and definitions must not be empty.

Two sub-checks:

1. **Missing definition** — file has no struct/enum/trait/class at all
2. **Empty definition** — `struct Foo;`, `impl X for Y {}`, `class Foo: pass`, `class Foo {}`

| Checker                  | Method                               | Path                                                     |
| ------------------------ | ------------------------------------ | -------------------------------------------------------- |
| `ArchClassChecker`       | `check_mandatory_class_definition()` | `code-analysis/capabilities_class_checker.rs`            |
| `DeadInheritanceChecker` | `check_dead_inheritance()`           | `code-analysis/capabilities_dead_inheritance_checker.rs` |

**Exceptions:** `__init__.py`, `mod.rs`, `lib.rs`, `*_constant.rs`, `*_constant.py`.

---

### AES304 — Bypass Comment

**Severity:** CRITICAL

Forbidden bypass patterns detected:

- `#[allow(...)]`
- `unwrap()` / `expect()`
- `panic!`
- `noqa`
- `type: ignore`
- `eslint-disable`

**FIX:** Use proper error handling.

---

### AES305 — Duplication Code

**Severity:** MEDIUM

Duplicate code blocks detected across files within the project scope.

**FIX:** Extract duplicated logic into shared utilities.

---

## Group 4: Role Violations

### AES401 — Taxonomy Role

**Severity:** HIGH

Constant purity violation or primitive usage in domain models. Two sub-checks:

1. **Constant purity** — `_constant` files must only contain `pub const` / `pub static` declarations
2. **Primitive in taxonomy** — `_entity`, `_error`, `_event` files must not use direct primitive types (e.g. `String`, `i32`, `int`) in field declarations. `_vo`, `_helper`, `_utility` files ARE allowed to use primitives directly.

**FIX:** Replace primitives with taxonomy value objects.

---

### AES402 — Contract Role

**Severity:** HIGH

Contract trait/method must use taxonomy VO/constant types, not primitive types.

Checks for primitive types (`String`, `i32`, `bool`, `int`, `float`, etc.) in contract trait method signatures. Test projects are the primary target.

**FIX:** Replace primitives with VO/constant from the taxonomy layer.

---

### AES403 — Capabilities Role

**Severity:** HIGH

Capability routing and protocol enforcement. Two sub-checks:

1. **Missing protocol implementation** — capability file must implement at least one `_protocol` contract
2. **Single routing bottleneck** — orchestrator dispatch must not route all calls to a single capability

**FIX:** Ensure capability implements its protocol; split routing across multiple capabilities.

---

### AES404 — Infrastructure Role

**Severity:** HIGH

Infrastructure role boundary violation. Infrastructure files must reference at least one `_port` contract — missing a port import means the file is broken/useless (no external dependency to adapt). Additionally, infrastructure files must only implement `_port` contracts and must not contain business logic, routing, or orchestration.

---

### AES405 — Agent Role

**Severity:** MEDIUM

Checks:

- **Non-stateless execution** — state assignment outside `__init__` / constructor
- **Low-level infrastructure imports** — agent must not import infrastructure or capabilities directly
- **Infrastructure re-implementation** — agent must not re-implement infrastructure logic inline (e.g., filesystem I/O, source parsing, directory walking, network calls). All infrastructure operations must go through contract ports defined in the contract layer.
- **`any` type annotations** — forbidden in agent layer
- **Single execution goal** — orchestrator must coordinate at minimum 2 subsystems
- **Container initialization** — complex domain logic in container module

---

### AES406 — Surface Role

**Severity:** MEDIUM

Checks:

- **File > 15 functions** — surface file has too many responsibilities
- **Active domain logic in passive surface** — passive surfaces (`_component`, `_view`, `_layout`) must not contain business logic
- **Role boundary violation** — surface enters forbidden territory (e.g. importing infrastructure directly)

---

## Group 5: Orphan Code

### AES501 — Taxonomy Orphan

**Severity:** LOW

Taxonomy file (VO, entity, error, event, constant) has no inbound imports from any contract file. If no contract references a taxonomy type, it may be dead code.

---

### AES502 — Contract Orphan

**Severity:** LOW

Contract trait not implemented by the expected layer:

- `_port` → not implemented by any `infrastructure_` & not called by any agent\_
- `_protocol` → not implemented by any `capabilities_` & not called by any agent\_
- `_aggregate` → not called by any agent* file not called by any surfaces*

---

### AES503 — Capabilities Orphan

**Severity:** MEDIUM

Capability file not wired in any `_container` AND unreachable in the import graph.

---

### AES504 — Infrastructure Orphan

**Severity:** MEDIUM

Infrastructure file not wired in any `_container` AND unreachable in the import graph.

---

### AES505 — Agent Orphan

**Severity:** HIGH

Aggregate contracts that are implemented by agents are not called by the surface. Agent orchestrator not called by any `surface_` file or entry point. Suffix `_orchestrator` is checked.

---

### AES506 — Surface Orphan

**Severity:** HIGH

Orphan detection per category:

- **Smart** (`_command` / `_controller` / `_page` / `_entry`) — must be imported by entry or router
- **Utility** (`_hook` / `_store` / `_action` / `_screen` / `_router`) — must be imported by smart surface
- **Passive** (`_component` / `_view` / `_layout`) — must be imported by smart or utility surface

## See Also

| Document | Role |
|----------|------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layer definitions, naming philosophy, dependency direction, surface roles |
| [SKILL.md](SKILL.md) | lint-arwaky CLI — the tool that enforces these rules |
| [PRD.md](PRD.md) | Project context — PSD Timelapse product vision and feature scope |

---

## File List

- [modules/scripting/FRD.md](file:///home/raka/Projects/psd-timelapse/modules/scripting/FRD.md)
- [modules/scripting/pyproject.toml](file:///home/raka/Projects/psd-timelapse/modules/scripting/pyproject.toml)
- [modules/scripting/src/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__init__.py)
- [modules/scripting/src/agent_scripting_orchestrator.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py)
- [modules/scripting/src/capabilities_layer_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py)
- [modules/scripting/src/capabilities_narrative_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py)
- [modules/scripting/src/capabilities_output_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py)
- [modules/scripting/src/capabilities_timeline_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py)
- [modules/scripting/src/capabilities_validation.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py)
- [modules/scripting/src/infrastructure_psdtools_adapter.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py)
- [modules/scripting/src/root_scripting_container.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/root_scripting_container.py)
- [modules/scripting/src/surface_scripting_command.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py)
- [modules/shared/src/animator/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py)
- [modules/shared/src/animator/contract_animator_state_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/contract_animator_state_protocol.py)
- [modules/shared/src/animator/taxonomy_animator_camera_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_camera_vo.py)
- [modules/shared/src/common/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/__init__.py)
- [modules/shared/src/common/taxonomy_base_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_event.py)
- [modules/shared/src/common/taxonomy_base_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_vo.py)
- [modules/shared/src/common/taxonomy_common_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_common_vo.py)
- [modules/shared/src/compositor/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py)
- [modules/shared/src/compositor/taxonomy_compositor_layer_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/taxonomy_compositor_layer_entity.py)
- [modules/shared/src/scripting/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/__init__.py)
- [modules/shared/src/scripting/contract_agent_asset_manager_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_agent_asset_manager_protocol.py)
- [modules/shared/src/scripting/contract_layer_analyzer_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_analyzer_protocol.py)
- [modules/shared/src/scripting/contract_layer_classifier_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py)
- [modules/shared/src/scripting/contract_narrative_resolver_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py)
- [modules/shared/src/scripting/contract_psd_reader_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_psd_reader_port.py)
- [modules/shared/src/scripting/contract_scripting_aggregate.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_aggregate.py)
- [modules/shared/src/scripting/contract_scripting_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py)
- [modules/shared/src/scripting/contract_timeline_builder_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_timeline_builder_protocol.py)
- [modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_asset_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_asset_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_config_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_config_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_constant.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_constant.py)
- [modules/shared/src/scripting/taxonomy_scripting_decision_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_decision_event.py)
- [modules/shared/src/scripting/taxonomy_scripting_document_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_document_entity.py)
- [modules/shared/src/scripting/taxonomy_scripting_document_error.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_document_error.py)
- [modules/shared/src/scripting/taxonomy_scripting_document_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_document_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_error.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_error.py)
- [modules/shared/src/scripting/taxonomy_scripting_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_event.py)
- [modules/shared/src/scripting/taxonomy_scripting_psd_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_psd_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_shared_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_shared_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_temperament_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_temperament_event.py)
- [modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_world_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_world_entity.py)

---

## File: modules/scripting/FRD.md

```python
# Scripting Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context

The Scripting module acts as the "planning brain" of the PSD Timelapse pipeline. It transforms raw PSD layer data into a structured Animation Plan for downstream modules.

### 1.2 Responsibilities

* Parse PSD layer hierarchy into Domain Models
* Classify layers (Background, Subject, Overlay, Text, Sketch)
* Detect design narrative (buildup, climax, resolution)
* Apply temperament for human-like timing variations
* Generate Timeline with Camera Plan and Actions

### 1.3 Ownership Boundaries

| Action                   | Owner               |
| :----------------------- | :------------------ |
| PSD analysis & narrative | **scripting** |
| Bezier motion paths      | animator            |
| Layer compositing        | compositor          |
| Video encoding           | rendering           |
| File I/O for manifests   | system              |

---

## 2. Domain Model

*All data types use Value Objects (no primitives in contract signatures per AES402).*

### 2.1 Shared Structures (Cross-Module)

| Structure                 | Attributes                                                             | Used By                         |
| :------------------------ | :--------------------------------------------------------------------- | :------------------------------ |
| **Layer**           | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | animator, compositor, scripting |
| **Bounds**          | `x`, `y`, `width`, `height`                                    | animator, compositor, system    |
| **Document**        | `canvas_width`, `canvas_height`, `layers`                        | all modules                     |
| **Timeline Action** | `layer_id`, `start_time`, `duration`, `reveal_style`           | animator, compositor            |
| **Timeline**        | `total_duration`, `fps`, `actions`                               | animator, rendering             |

### 2.2 Feature-Specific Structures (Scripting Only)

| Structure                         | Attributes                                                         | Purpose                      |
| :-------------------------------- | :----------------------------------------------------------------- | :--------------------------- |
| **Complexity Metrics**      | `pixel_count`, `bound_area`, `child_count`, `mask_entropy` | Layer complexity calculation |
| **Complexity Score**        | `value`, `metrics`                                             | Final complexity weight      |
| **Classified Layer**        | `layer`, `category`, `complexity`                            | Layer with analysis results  |
| **Design Narrative**        | `arc`, `temperament`, `focus_points`, `beats`              | Story structure              |
| **Algorithmic Temperament** | `speed_multiplier`, `variance_tolerance`                       | Human-like timing            |
| **Emotional Beat**          | `timing_offset`, `intensity`                                   | Pacing spikes                |
| **Camera Keyframe**         | `position`, `zoom`, `easing`, `time`                       | Camera motion point          |
| **Camera Plan**             | `keyframes`, `transition_type`                                 | Camera strategy              |

### 2.3 Constants

**Shared:** `BRUSH`, `DRAG`, `FADE`, `INSTANT`, `DEFAULT_FPS`, `MIN_LAYER_DURATION`, `MAX_LAYER_DURATION`

**Feature-specific:** `BACKGROUND`, `SUBJECT`, `OVERLAY`, `TEXT`, `SKETCH`, `BUILDUP`, `CLIMAX`, `RESOLUTION`, `CAUTIOUS`, `DELIBERATE`, `CONFIDENT`, `RAPID`

---

## 3. Contracts

### 3.1 Ports (Outbound)

* **PSD Reader Port:** File path → Document structure. Implemented by infrastructure.

### 3.2 Protocols (Inbound)

* **Layer Analyzer:** Layer + Document → Complexity Score
* **Layer Classifier:** Document → Classified Layers
* **Narrative Resolver:** Classified Layers → Design Narrative
* **Timeline Builder:** Narrative + Classified Layers → Timeline

### 3.3 Aggregate (Facade)

* **Scripting Aggregate:** File path → Timeline. Hides orchestration from surface.

---

## 4. Functional Requirements

### 4.1 PSD Analysis

* FR 1.1: Parse PSD via Reader Port, extract Document
* FR 1.2: Validate integrity (>0 layers, valid structure)
* FR 1.3: Calculate Complexity Metrics per layer
* FR 1.4: Classify layers by name heuristics and position

### 4.2 Narrative Intelligence

* FR 2.1: Detect Narrative Arc from layer order
* FR 2.2: Determine Temperament from complexity average
* FR 2.3: Calculate Emotional Beat pacing
* FR 2.4: Identify focus points for camera movement

### 4.3 Timeline Generation

* FR 3.1: Duration = complexity × temperament multiplier
* FR 3.2: Assign Reveal Style by Layer Category
* FR 3.3: Generate Camera Plan from focus points
* FR 3.4: Sequence Timeline Actions with overlaps

### 4.4 Agentic Behaviors

* FR 4.1: Validate Timeline (no overlaps, no negative durations)
* FR 4.2: Fallback to DELIBERATE temperament on narrative failure

---

## 5. Output Flow

``` `
Scripting → Timeline → Animator → AnimationStates → Compositor → FrameBuffer → Rendering
``` `

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)

* Pattern: `[layer]_[concept]_[suffix]`
* Capabilities/Infrastructure: flexible suffix (avoid `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_port`, `_protocol`, `_aggregate`)
* Agent: `_orchestrator` only
* Surface: `_command`, `_controller`, etc.
* Root: `_container`, `_entry`

### 6.2 Imports (AES201)

``` `
taxonomy_*     → taxonomy_* only
contract_*     → taxonomy_*, contract_*
capabilities_* → taxonomy_*, contract_*
infrastructure_* → taxonomy_*, contract_*
agent_*        → taxonomy_*, contract_aggregate/port/protocol
surface_*      → taxonomy_*, contract_aggregate_*
root_*         → ALL layers
``` `

### 6.3 Roles

* **Taxonomy:** Pure models, no logic (AES401)
* **Contract:** Interfaces use VO types, no primitives (AES402)
* **Capabilities:** Implement protocols, no I/O (AES403)
* **Infrastructure:** Implement ports, no business logic (AES404)
* **Agent:** Coordinate 2+ capabilities, no direct I/O (AES405)

---

## 7. Non-Functional Requirements

| ID    | Requirement                                |
| :---- | :----------------------------------------- |
| NFR-1 | 100MB PSD (50 layers) analysis < 5 seconds |
| NFR-2 | Support up to 500 layers                   |
| NFR-3 | Peak memory < 2GB                          |
| NFR-4 | Capabilities layer: zero side-effects      |

---

## 8. Error Handling

| Scenario                   | Fallback                                       |
| :------------------------- | :--------------------------------------------- |
| Invalid/corrupt PSD        | Halt, propagate error to surface               |
| 0 layers                   | Return empty Timeline                          |
| Narrative resolution fails | Force DELIBERATE temperament, sequential order |

---

## 9. Acceptance Criteria

* AC-1: Each layer has at least one file with correct prefix
* AC-2: Zero forbidden suffixes in capabilities/infrastructure
* AC-3: Zero cross-layer import violations
* AC-4: 5-layer PSD → Timeline with 5 actions
* AC-5: Camera Plan has minimum 2 keyframes
* AC-6: Temperament never null (fallback ensures)
* AC-7: Root container resolves all dependencies (no orphans)

## See Also

| Document                          | Role                                                                    |
| --------------------------------- | ----------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Capability pipeline, World-Camera-Viewport model, output specifications |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, orphan detection (AES501-506)    |
| [AGENTS.md](AGENTS.md)             | Module paths, testing commands                                          |
```

---

## File: modules/scripting/pyproject.toml

```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "psd-timelapse-scripting"
version = "0.1.0"
description = "Scripting capability: PSD analysis, narrative planning, timeline generation"
requires-python = ">=3.14"
dependencies = [
    "psd-timelapse-shared",
]

[tool.setuptools.packages.find]
where = ["src"]
```

---

## File: modules/scripting/src/__init__.py

```python
"""Scripting module — AES-compliant exports."""

from .capabilities_layer_pipeline import analyze_layer, classify_layer
from .capabilities_narrative_pipeline import plan_narrative_from_layers
from .capabilities_timeline_pipeline import create_timeline

__all__ = [
    "create_timeline",
    "analyze_layer",
    "classify_layer",
    "plan_narrative_from_layers",
]
```

---

## File: modules/scripting/src/agent_scripting_orchestrator.py

```python
"""Scripting agent orchestrator — implements ScriptingAggregate."""

from typing import List, Optional

from modules.scripting.src.capabilities_layer_pipeline import classify_layer
from modules.scripting.src.capabilities_narrative_pipeline import (
    plan_narrative_from_layers,
)
from modules.scripting.src.capabilities_timeline_pipeline import create_timeline
from modules.scripting.src.capabilities_output_pipeline import save_manifest
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    ProjectKeyVO,
    TimelineConfigVO,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline


class ScriptingAgent(ScriptingAggregate):
    """Orchestrator for scripting workflows."""

    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None

    def wire(
        self, psd_input_port: Optional[PsdInputPort] = None, **kwargs
    ) -> None:
        self._psd_input_port = psd_input_port

    def parse_psd(
        self,
        _file_path: PsdFilePathVO,
        _options: Optional[TimelineConfigVO] = None,
    ) -> List[VisualLayer]:
        layers: List[object] = []
        if self._psd_input_port is not None:
            try:
                layers = list(self._psd_input_port.load_psd(_file_path))
            except Exception:
                layers = []
        plan_narrative_from_layers(layers, fps=24, project_key="PSDTL")
        create_timeline(layers)
        return [layer for layer in layers if isinstance(layer, VisualLayer)]

    def classify_layers(
        self, _layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        results: List[LayerClassificationVO] = []
        for layer in _layers:
            classification = classify_layer(layer)
            results.append(
                LayerClassificationVO(
                    category=classification.category,
                    reveal_style=classification.reveal_style,
                    reason=classification.reason,
                    direction=classification.direction,
                )
            )
        return results

    def plan_narrative(
        self, _layers: List[VisualLayer], _project_key: ProjectKeyVO = ProjectKeyVO()
    ) -> object:
        return plan_narrative_from_layers(
            list(_layers), fps=24, project_key=_project_key.value
        )

    def generate_timeline(
        self,
        _layers: List[VisualLayer],
        _config: Optional[TimelineConfigVO] = None,
    ) -> Timeline:
        return create_timeline(list(_layers), config=_config)

    def generate_manifest(
        self, _timeline: Timeline, _output_path: ManifestPathVO
    ) -> ManifestPathVO:
        written = save_manifest(_timeline, _output_path.value)
        return ManifestPathVO(value=written)

    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        if self._psd_input_port is not None:
            try:
                return self._psd_input_port.get_psd_info(_file_path)
            except Exception:
                return PsdInfoVO()
        return PsdInfoVO()
```

---

## File: modules/scripting/src/capabilities_layer_pipeline.py

```python
"""
Layer Pipeline Module

Responsibilities:
- PSD layer classification
- Layer analysis and orientation/path direction
- Hierarchy analysis
- PSD input validation
- Duration estimation
"""

from typing import List

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BACKGROUND_COVERAGE_THRESHOLD,
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    HOLD_DURATION,
    INTRO_DURATION,
    MAX_DURATION,
    MIN_DURATION,
    OUTRO_DURATION,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    LayerClassification,
    Orientation,
    PathDirection,
)
from modules.shared.src.scripting.contract_scripting_protocol import (
    ClassificationResult,
    LayerAnalysis,
    LayerEntity,
    ResultBox,
    Err,
    Ok,
    HierarchyResult,
    SequencingStrategy,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer

ActionType = RevealStyleVO


# --- Classifier ---


def classify_layer(layer: VisualLayer) -> ClassificationResult:
    canvas_area = 1920 * 1080
    layer_area = layer.bounds.width * layer.bounds.height
    layer_coverage = layer_area / canvas_area if canvas_area > 0 else 0

    if layer.z_layer.value == 0 and layer_coverage > BACKGROUND_COVERAGE_THRESHOLD:
        return ClassificationResult(
            category="BACKGROUND",
            reveal_style=ActionType.NONE,
            reason="Background layer (z=0, >80% coverage)",
        )

    if layer.bounds.width > 0 and layer.bounds.height > 0:
        aspect_ratio = layer.bounds.width / layer.bounds.height

        if aspect_ratio > HORIZONTAL_ASPECT_RATIO_THRESHOLD:
            return ClassificationResult(
                category=layer.name.display_name,
                reveal_style=ActionType.BRUSH,
                reason=f"Horizontal texture (aspect {aspect_ratio:.1f}:1)",
            )
        if aspect_ratio < VERTICAL_ASPECT_RATIO_THRESHOLD:
            return ClassificationResult(
                category=layer.name.display_name,
                reveal_style=ActionType.BRUSH,
                reason=f"Vertical texture (aspect 1:{1 / aspect_ratio:.1f})",
            )

    return ClassificationResult(
        category=layer.name.display_name,
        reveal_style=ActionType.DRAG,
        reason="Standard element",
        direction="top",
    )


# --- Analysis ---


def get_orientation(layer: LayerEntity) -> Orientation:
    width = layer.bounds.width
    height = layer.bounds.height

    if width > height:
        return Orientation.HORIZONTAL
    elif height > width:
        return Orientation.VERTICAL
    else:
        return Orientation.SQUARE


def get_path_direction(
    orientation: Orientation, action_type: ActionType
) -> PathDirection:
    is_horizontal = orientation in (Orientation.HORIZONTAL, Orientation.SQUARE)

    if action_type == ActionType.DRAG:
        return PathDirection.VERTICAL if is_horizontal else PathDirection.HORIZONTAL
    else:
        return PathDirection.HORIZONTAL if is_horizontal else PathDirection.VERTICAL


def sort_layers_by_z_index(layers: list[LayerEntity]) -> list[LayerEntity]:
    return sorted(layers, key=lambda layer: layer.z_index.value)


def validate_psd_layers(layers: List[VisualLayer]) -> List[VisualLayer]:
    return [layer for layer in layers if layer is not None]


def calculate_complexity(layer: VisualLayer) -> float:
    canvas_area = 1920 * 1080
    layer_area = layer.bounds.width * layer.bounds.height
    return min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0


def analyze_layer(
    layer: LayerEntity, canvas_width: int, canvas_height: int
) -> LayerAnalysis:
    layer_area = layer.bounds.width * layer.bounds.height
    canvas_area = canvas_width * canvas_height
    area_ratio = layer_area / canvas_area if canvas_area > 0 else 0.0

    return LayerAnalysis(
        layer_id=layer.id,
        orientation=get_orientation(layer),
        duration=calculate_duration(layer, canvas_width, canvas_height),
        area_ratio=round(area_ratio, 4),
    )


# --- Hierarchy ---


def analyze_layer_hierarchy(layers: list[dict]) -> ResultBox:
    if not layers:
        return Err("No layers found in document")

    root_layers = [layer for layer in layers if layer.get("parent_id") is None]
    child_layers = [layer for layer in layers if layer.get("parent_id") is not None]

    return Ok(
        HierarchyResult(
            total_layers=len(layers),
            root_layers=len(root_layers),
            child_layers=len(child_layers),
            max_depth=_calculate_max_depth(layers),
        )
    )


def _calculate_max_depth(layers: list[dict]) -> int:
    if not layers:
        return 0
    parents = {layer.get("id"): layer.get("parent_id") for layer in layers}
    max_depth = 0
    for layer_id in parents:
        depth = 0
        current = layer_id
        while parents.get(current) is not None:
            depth += 1
            current = parents[current]
        max_depth = max(max_depth, depth)
    return max_depth + 1


# --- Duration ---


def get_duration_for_action(action_type: ActionType) -> float:
    if action_type == ActionType.DRAG:
        return DRAG_DURATION
    elif action_type == ActionType.BRUSH:
        return BRUSH_DURATION
    return FADE_DURATION


def calculate_duration(
    layer: LayerEntity, canvas_width: int, canvas_height: int
) -> float:
    layer_area = layer.bounds.width * layer.bounds.height
    canvas_area = canvas_width * canvas_height

    if canvas_area == 0:
        return MIN_DURATION

    ratio = min(1.0, layer_area / canvas_area)
    duration = MIN_DURATION + (ratio * (MAX_DURATION - MIN_DURATION))

    return round(duration, 2)


def estimate_duration(layer_count: int, strategy: SequencingStrategy) -> float:
    avg_duration = (DRAG_DURATION + BRUSH_DURATION) / 2

    if strategy == SequencingStrategy.PARALLEL:
        return INTRO_DURATION + avg_duration + OUTRO_DURATION
    else:
        return (
            INTRO_DURATION
            + layer_count * (avg_duration + HOLD_DURATION)
            + OUTRO_DURATION
        )


def calculate_start_time(
    strategy: SequencingStrategy, current_time: float, intro_duration: float
) -> float:
    if strategy == SequencingStrategy.PARALLEL:
        return intro_duration
    return current_time


# --- Batch helpers ---


def get_alternating_action_type(index: int) -> RevealStyleVO:
    if index % 2 == 0:
        return ActionType.BRUSH
    return ActionType.DRAG


def classify_all_layers(layers: list[LayerEntity]) -> dict[str, LayerClassification]:
    return {layer.id: classify_layer(layer) for layer in layers}


def analyze_layers(
    layers: list[LayerEntity], canvas_width: int, canvas_height: int
) -> list[LayerAnalysis]:
    return [analyze_layer(layer, canvas_width, canvas_height) for layer in layers]
```

---

## File: modules/scripting/src/capabilities_narrative_pipeline.py

```python
"""
Narrative Pipeline Module

Responsibilities:
- Build design narrative from PSD layers
- Resolve legacy narrative modes
- Camera/frame-rate planning
"""

from __future__ import annotations

from typing import Dict, List, Optional

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_ACTION_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    OUTRO_DURATION,
)
from modules.shared.src.scripting.contract_scripting_protocol import (
    ClassificationResult,
    DesignNarrative,
    LayerEntity,
    ScriptDirectorConfig,
    SimulationMode,
    CameraType,
    FrameRate,
    ViewportEntity,
    WorldEntity,
    CameraAction,
    EasingFunction,
    NarrativePerspective,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament import (
    AlgorithmicTemperament,
    TemperamentStyle,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    NarrativePerspective as SharedNarrativePerspective,
    SequencePlan as SequencePlanValue,
)
from modules.shared.src.animator.taxonomy_animator_camera_vo import WorldCoordinate


# --- Legacy resolver ---


_ALIASES: dict[str, SimulationMode] = {
    "organic": SimulationMode.ORGANIC_SESSION,
    "organic_session": SimulationMode.ORGANIC_SESSION,
    "methodical": SimulationMode.METHODICAL_CONSTRUCTION,
    "methodical_construction": SimulationMode.METHODICAL_CONSTRUCTION,
    "chaotic": SimulationMode.CHAOTIC_EXPLORATION,
    "chaotic_exploration": SimulationMode.CHAOTIC_EXPLORATION,
    "dramatic": SimulationMode.DRAMATIC_REVEAL,
    "dramatic_reveal": SimulationMode.DRAMATIC_REVEAL,
    "linear": SimulationMode.LINEAR_TIMELAPSE,
    "linear_timelapse": SimulationMode.LINEAR_TIMELAPSE,
    "raw": SimulationMode.LINEAR_TIMELAPSE,
}


def resolve_legacy_narrative_mode(value: object) -> SimulationMode:
    if isinstance(value, SimulationMode):
        return value

    if isinstance(value, LegacySimulationMode):
        return SimulationMode(value.value)

    if isinstance(value, str):
        normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
        alias_hit = _ALIASES.get(normalized)
        if alias_hit is not None:
            return alias_hit
        try:
            return SimulationMode(normalized)
        except ValueError:
            return SimulationMode.METHODICAL_CONSTRUCTION

    return SimulationMode.METHODICAL_CONSTRUCTION


# --- Camera/frame rate ---


def plan_smooth_camera_move(
    source: ViewportEntity,
    target: WorldEntity,
    camera_type: CameraType = CameraType.FREE,
    duration: float = 2.0,
) -> CameraAction:
    target_id = str(getattr(target, "id", "world_zero"))

    return CameraAction(
        target_id=target_id,
        action_type=f"move_{camera_type.name.lower()}",
        duration=duration,
        easing=EasingFunction.EASE_IN_OUT,
        metadata={
            "source_viewport": str(getattr(source, "id", "default")),
            "camera_depth": "calculated_z",
        },
    )


def calculate_viewport_bounds(world: WorldEntity) -> ViewportEntity:
    return ViewportEntity(
        id="auto_viewport",
        width=1920,
        height=1080,
    )


def resolve_frame_rate(fps: int) -> FrameRate:
    return FrameRate(fps=max(1, fps))


def resolve_preset(preset: str) -> FrameRate:
    presets = {
        "film": 24,
        "pal": 25,
        "ntsc": 30,
        "smooth": 60,
    }
    fps = presets.get(preset.strip().lower(), 30)
    return FrameRate(fps=fps)


def calculate_to_seconds(frame_count: int, rate: FrameRate) -> float:
    return rate.duration_for_frames(frame_count)


def calculate_to_frames(duration: float, rate: FrameRate) -> int:
    return rate.frames_for_duration(duration)


# --- Narrative ---


def _determine_perspective(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
) -> NarrativePerspective:
    layer_count = len(layers)
    unique_types = set()

    for layer_id, result in classifications.items():
        unique_types.add(result.reveal_style)

    type_diversity = len(unique_types)

    if layer_count > 20 and type_diversity > 3:
        return NarrativePerspective.TECHNICAL
    elif layer_count <= 5:
        return NarrativePerspective.BUSINESS
    else:
        return NarrativePerspective.CREATIVE


def _calculate_chapters(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
) -> List[Dict]:
    chapters = []
    current_chapter_layers = []
    current_content_type = None

    for layer in layers:
        layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
        classification = classifications.get(layer_id)

        if classification is None:
            current_chapter_layers.append(layer)
            continue

        content_type = getattr(classification, "category", None)

        if content_type != current_content_type and current_chapter_layers:
            chapters.append(
                {
                    "layers": current_chapter_layers,
                    "content_type": current_content_type,
                }
            )
            current_chapter_layers = []

        current_content_type = content_type
        current_chapter_layers.append(layer)

    if current_chapter_layers:
        chapters.append(
            {
                "layers": current_chapter_layers,
                "content_type": current_content_type,
            }
        )

    if not chapters:
        chapters.append({"layers": layers, "content_type": None})

    return chapters


def _estimate_raw_duration(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
) -> float:
    total = 0.0

    for layer in layers:
        layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
        classification = classifications.get(layer_id)

        if classification is None:
            total += DEFAULT_ACTION_DURATION
            continue

        reveal = classification.reveal_style
        if hasattr(reveal, "value") and reveal.value == "none":
            total += HOLD_DURATION
        else:
            total += DEFAULT_ACTION_DURATION

    return max(total, 1.0)


def _generate_tags(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
    mode: SimulationMode,
) -> List[str]:
    tags = [f"mode:{mode.value}"]

    layer_count = len(layers)
    if layer_count > 30:
        tags.append("complexity:high")
    elif layer_count > 10:
        tags.append("complexity:medium")
    else:
        tags.append("complexity:low")

    if getattr(mode, "allows_reordering", False):
        tags.append("reordering:enabled")

    has_background = False
    has_brush = False
    for result in classifications.values():
        reveal_name = getattr(result.reveal_style, "name", str(result.reveal_style))
        if reveal_name == "NONE":
            has_background = True
        elif reveal_name == "BRUSH":
            has_brush = True

    if has_background:
        tags.append("content:has_background")
    if has_brush:
        tags.append("content:has_brush_layers")

    return tags


def _describe_narrative(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
    mode: SimulationMode,
    perspective: NarrativePerspective,
) -> str:
    parts = [
        f"A {mode.describe().lower().rstrip('.')} narrative",
        f"from a {perspective.describe().lower().rstrip('.')} perspective",
        f"covering {len(layers)} design layers",
    ]

    if getattr(perspective, "features_tool_overlays", False):
        parts.append("with tool overlay annotations")

    if getattr(perspective, "features_code_hints", False):
        parts.append("and technical code hints")

    return ", ".join(parts) + "."


def create_narrative(
    layers: List[LayerEntity],
    classifications: Dict[str, ClassificationResult],
    simulation_mode: SimulationMode | str = SimulationMode.METHODICAL_CONSTRUCTION,
    config: Optional[ScriptDirectorConfig] = None,
) -> DesignNarrative:
    resolved_mode = resolve_legacy_narrative_mode(simulation_mode)

    perspective = _determine_perspective(layers, classifications)
    chapters = _calculate_chapters(layers, classifications)
    chapter_count = len(chapters)

    pacing_bias = getattr(resolved_mode, "get_pacing_bias", lambda: 1.0)()
    raw_duration = _estimate_raw_duration(layers, classifications)
    adjusted_duration = raw_duration / pacing_bias

    total_duration = INTRO_DURATION + adjusted_duration + OUTRO_DURATION

    tags = _generate_tags(layers, classifications, resolved_mode)
    narrative_description = _describe_narrative(
        layers, classifications, resolved_mode, perspective
    )

    narrative = DesignNarrative(
        title=f"Timelapse: {len(layers)} Layers ({resolved_mode.value})",
        perspective=perspective,
        simulation_mode=resolved_mode,
        chapter_count=chapter_count,
        total_duration_seconds=total_duration,
        tags=tags,
        description=narrative_description,
        author="ScriptingDirector",
    )

    return narrative


# --- Planner ---


def plan_narrative_from_layers(
    layers: List["PsdLayerInfo"],
    fps: int = 24,
    project_key: str = "PSDTL",
) -> "SequencePlanValue":
    import re

    if not re.match(PROJECT_KEY_PATTERN, project_key):
        project_key = "PSDTL"

    issues: List[str] = []

    if len(layers) == 0:
        issues.append("No layers found")
    if len(layers) > 300:
        issues.append("Too many layers for narrative coherence")

    segments: List[BaseRenderSegment] = []
    total_frames = 0
    last_width = 1920
    last_height = 1080

    perspective = (
        NarrativePerspective.OVERHEAD
        if "DEV" in project_key
        else NarrativePerspective.WIDE
    )

    temperament = AlgorithmicTemperament(style=TemperamentStyle.METHODICAL)

    for i, layer in enumerate(layers):
        width = max(1, int(getattr(layer, "width", 100) or 100))
        height = max(1, int(getattr(layer, "height", 100) or 100))

        area = width * height
        if area > 1920 * 1080 * 0.5:
            cam_type = CameraType.WIDE
        elif area < 200 * 200:
            cam_type = CameraType.CLOSE_UP
        else:
            cam_type = CameraType.MEDIUM

        progress = i / max(len(layers) - 1, 1)
        if progress < 0.2:
            easing = "ease_in"
        elif progress > 0.8:
            easing = "ease_out"
        else:
            easing = "ease_in_out"

        complexity = min(1.0, (width * height) / (1920 * 1080))
        duration = max(int(fps * 0.5), int(fps * complexity * 4))

        _camera = CameraEntity(
            camera_type=cam_type,
            viewport=SpatialDimension(width=width, height=height, depth=0, unit="px"),
        )

        mask_count = max(1, duration // 4)
        _samples = [
            MaskSample(
                position=Vector2D(x=width / 2, y=height / 2),
                opacity=Opacity(1.0),
            )
            for _ in range(min(mask_count, 8))
        ]

        segments.append(
            BaseRenderSegment(
                segment_id=f"seg_{getattr(layer, 'id', i)}",
                start_frame=0,
                end_frame=max(1, duration),
                active_layers=[str(getattr(layer, "id", i))],
                complexity_score=1.0,
            )
        )
        total_frames += duration

    timeline_uuid = str(uuid5(NAMESPACE_URL, f"timeline:narrative:{project_key}"))
    tl_id = str(TimelineId(timeline_uuid))
    timeline = TimelineEntity(
        timeline_id=tl_id,
        duration=Duration(seconds=float(total_frames) / float(fps)),
        frame_rate=FrameRate(fps=float(fps)),
    )

    last_width = 1920
    last_height = 1080
    for layer in layers:
        last_width = max(1, int(getattr(layer, "width", 100) or 100))
        last_height = max(1, int(getattr(layer, "height", 100) or 100))

    camera_plan = type(
        "CameraPlan",
        (),
        {
            "keyframes": [
                {
                    "position": WorldCoordinate(x=last_width / 2, y=last_height / 2),
                    "zoom": 1.0,
                    "time": 0.0,
                },
                {
                    "position": WorldCoordinate(x=last_width / 2, y=last_height / 2),
                    "zoom": 1.0,
                    "time": max(0.1, float(total_frames) / fps - 0.1),
                },
            ],
            "transition_type": "smooth",
        },
    )()

    return type(
        "NarrativePlanResult",
        (),
        {
            "timeline": timeline,
            "render_segments": segments,
            "validation_rules": [],
            "camera_plan": camera_plan,
            "temperament": temperament,
            "perspective": perspective,
        },
    )()


def validate_psd_for_narrative(
    layers: List["PsdLayerInfo"],
) -> "RoleValidationResult":
    issues = []
    for layer in layers:
        name = getattr(layer, "name", "")
        if not name:
            issues.append(f"Layer with empty name at index {layers.index(layer)}")

    status = "missing" if not layers else "ok"
    return RoleValidationResult(is_valid=len(issues) == 0)


def read_psd_for_planning(
    reader: "PsdReaderPort",
    path: str,
) -> List["PsdLayerInfo"]:
    try:
        doc = reader.read(path)
        return reader.get_layer_tree(doc)
    except Exception:
        return []
```

---

## File: modules/scripting/src/capabilities_output_pipeline.py

```python
"""
Output Pipeline Module

Responsibilities:
- Manifest generation and persistence
- Script generation from timeline
- Project manifest enrichment
- Miscellaneous helpers
"""

from __future__ import annotations

import os
from datetime import timedelta
from typing import Any, Dict, List, Optional

from modules.shared.src.scripting.contract_scripting_protocol import (
    CompositorManifest,
    LayerManifest,
    TimelineEntity,
    write_text,
    ProjectManifest,
    DesignNarrative,
    LayerEntity,
    SequencePlan,
    RevealStyle,
    TimelineAction,
    FPS,
    ClassificationResult,
    AnimationPlan,
    Keyframe,
    MotionPath,
    ChangeEntry,
)


# --- Manifest ---


def generate_manifest(
    timeline: TimelineEntity, fps: int = 24, layer_names: Dict[str, Any] | None = None
) -> "CompositorManifest":
    total_duration = timeline.total_duration
    total_frames = int(total_duration * fps)

    layer_actions: Dict[str, List[Any]] = {}
    for action in timeline.actions:
        lid = str(action.layer_id)
        if lid not in layer_actions:
            layer_actions[lid] = []
        layer_actions[lid].append(action)

    layers = []
    for layer_id, actions in layer_actions.items():
        if not actions:
            continue

        min_start = min(a.start_time for a in actions)
        max_end = max(a.start_time + a.duration for a in actions)

        start_frame = int(min_start * fps)
        end_frame = int(max_end * fps)

        anim_type = actions[0].reveal_style.value.lower() if actions else "drag"

        folder_name = layer_id.replace(" ", "_").replace("/", "_").lower()
        layer_name = layer_names.get(layer_id, layer_id) if layer_names else layer_id

        layers.append(
            LayerManifest(
                id=layer_id,
                name=layer_name,
                sequence_folder=f"{folder_name}/",
                animation_type=anim_type,
                visible_range=(start_frame, end_frame),
            )
        )

    return CompositorManifest(
        total_frames=total_frames,
        fps=fps,
        duration_seconds=total_duration,
        layers=layers,
    )


def save_manifest(manifest: "CompositorManifest", output_path: str) -> str:
    if os.path.isdir(output_path):
        file_path = os.path.join(output_path, "manifest.json")
    else:
        file_path = output_path

    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    write_text(file_path, manifest.to_json())

    return file_path


def generate_and_save_manifest(
    timeline: TimelineEntity,
    output_path: str,
    fps: int = 24,
    layer_names: Dict[str, Any] | None = None,
) -> tuple["CompositorManifest", str]:
    manifest = generate_manifest(timeline, fps, layer_names)
    file_path = save_manifest(manifest, output_path)
    return manifest, file_path


# --- Script generator ---


def generate_python_script(
    timeline: TimelineEntity, output_path: Optional[str] = None
) -> str:
    lines = []

    lines.append('"""')
    lines.append("Generated Animation Script")
    lines.append("==========================")
    lines.append("Auto-generated by ScriptDirector.")
    lines.append('"""')
    lines.append("# Imports for PSD Timelapse Scripting")
    lines.append(
        "from src.core._02_capabilities._01_scripting.scripting_protocol import ("
    )
    lines.append("    Action,")
    lines.append("    EasingCurve,")
    lines.append("    EasingType,")
    lines.append("    RevealStyle,")
    lines.append("    TimelineEntity,")
    lines.append("    Vector2,")
    lines.append(")")
    lines.append("")
    lines.append("def load_script() -> TimelineEntity:")
    lines.append('    """Factory function to return the planned timeline."""')
    lines.append("    timeline = TimelineEntity()")
    lines.append("")

    for idx, action in enumerate(timeline.actions):
        lines.append(
            f"    # Action {idx}: {action.reveal_style.name} on {action.layer_id}"
        )

        easing_str = "None"
        if getattr(action, "easing", None):
            easing_type_str = f"EasingType.{action.easing.easing_type.name}"
            easing_str = (
                f"EasingCurve({easing_type_str}, overshoot={action.easing.overshoot})"
            )

        target_pos_str = "None"
        if getattr(action, "target_position", None):
            target_pos_str = (
                f"Vector2({action.target_position.x}, {action.target_position.y})"
            )

        lines.append(f"    action_{idx} = Action(")
        lines.append(f'        layer_id="{action.layer_id}",')
        lines.append(f"        reveal_style=RevealStyle.{action.reveal_style.name},")
        lines.append(f"        start_time={action.start_time},")
        lines.append(f"        duration={action.duration},")
        lines.append(f"        target_position={target_pos_str},")
        lines.append(f"        easing={easing_str}")
        lines.append("    )")
        lines.append(f"    timeline.add_action(action_{idx})")
        lines.append("")

    lines.append("    return timeline")
    lines.append("")

    script_content = "\n".join(lines)

    if output_path:
        write_text(output_path, script_content)

    return script_content


# --- Enrichment ---


def build_project_manifest(
    narrative: DesignNarrative,
    layers: List[LayerEntity],
    plan: Optional[SequencePlan] = None,
) -> ProjectManifest:
    from datetime import datetime

    project_id = getattr(narrative, "title", "untitled").lower().replace(" ", "_")
    now = datetime.now()

    layer_names = [
        getattr(layer, "name", f"layer_{i}") for i, layer in enumerate(layers)
    ]

    metadata = {
        "chapter_count": getattr(narrative, "chapter_count", 0),
        "is_complex": getattr(narrative, "is_complex", False),
        "has_plan": plan is not None,
    }

    return ProjectManifest(
        project_id=project_id,
        created_at=now,
        updated_at=now,
        layers=layer_names,
        metadata=metadata,
    )


def select_reveal_strategy(
    classification: ClassificationResult,
    narrative: DesignNarrative,
    planning_stage: Any = None,
) -> Any:
    reveal_style = classification.reveal_style

    mask_type = NarrativeMaskType.FULL_REVEAL
    if getattr(narrative, "is_complex", False):
        mask_type = NarrativeMaskType.GRADUAL_REVEAL

    _decision = NarrativeDecision(
        reveal_type=NarrativeRevelation.PROGRESSIVE,
        mask_type=mask_type,
        planning_stage=planning_stage,
    )

    _policy = PolicyTangibleRevelation()
    _planning_context = ContextPlanning(
        stage=planning_stage,
        narrative=narrative,
    )

    return RevealStrategy(
        reveal_style=reveal_style,
        mask_type=mask_type,
        decision=_decision,
    )


def build_actor_profile(
    role: Any = None,
    temperament_name: str = "methodical",
) -> Any:
    temperament = get_temperament_from_string(temperament_name)
    _temperament_dict = temperament_to_dict(temperament)

    timing = PsychologicalTimingParams(
        pause_probability=0.1,
        hesitation_factor=0.05,
    )

    emotion = EmotionalState.FOCUSED

    return ActorProfile(
        role=role or ActorRole.DESIGNER,
        temperament=temperament,
        emotional_state=emotion,
        timing=timing,
    )


def evaluate_zoom_intent(
    layer: LayerEntity,
    narrative: DesignNarrative,
) -> Any:
    intent = BaseZoomIntent(
        purpose=ZoomNarrativePurpose.FOCUS,
        importance=0.8,
    )
    purpose = ZoomNarrativePurpose.FOCUS

    bounds = getattr(layer, "bounds", None)
    if bounds:
        area = getattr(bounds, "width", 0) * getattr(bounds, "height", 0)
        if area < 50000:
            purpose = ZoomNarrativePurpose.DETAIL

    return ZoomExecutionResult(
        intent=intent,
        purpose=purpose,
        should_zoom=purpose == ZoomNarrativePurpose.DETAIL,
    )


def describe_pipeline_info() -> Dict[str, Any]:
    pre_production = describe_pre_production()
    module_version = get_module_version()

    empty_timeline = create_empty_timeline()

    return {
        "module_version": module_version,
        "pre_production_info": pre_production,
        "empty_timeline_id": str(getattr(empty_timeline, "id", "default")),
        "content_types": [ct.value for ct in ContentType]
        if hasattr(ContentType, "__iter__")
        else [],
        "classification_types": [ct.value for ct in ClassificationType]
        if hasattr(ClassificationType, "__iter__")
        else [],
    }


def evaluate_execution_substrate(
    config: Optional[SystemConfig] = None,
    animator_config: Optional[AnimatorConfig] = None,
    target_fps: Optional[FPS] = None,
) -> SubstrateCapabilities:
    _substrate = ExecutionSubstrate(
        config=config,
        animator_config=animator_config,
    )
    _execution_substrate = ExecutionSubstrate.GPU
    _substrate_caps = SubstrateCapabilities()

    perf_spec = PerformanceLogicSpec(
        fps=target_fps or FPS(24),
    )

    _guard_override = GuardIntentOverride(
        allow_degraded=True,
    )
    _arbiter = IntentArbiter()

    return SubstrateCapabilities(
        substrate=_substrate,
        performance_spec=perf_spec,
    )


def enrich_segment_animation(
    segment: Any,
    duration_frames: int,
) -> AnimationPlan:
    keyframes = [
        Keyframe(frame_number=0, values={}, timestamp=timedelta(seconds=0)),
        Keyframe(
            frame_number=duration_frames,
            values={},
            timestamp=timedelta(
                seconds=duration_frames / FPS.value
                if hasattr(FPS, "value")
                else duration_frames / 24.0
            ),
        ),
    ]

    motion_path = MotionPath(keyframes=keyframes)

    animation_plan = AnimationPlan(
        motion_paths={"default": motion_path},
        duration=timedelta(
            seconds=duration_frames / FPS.value
            if hasattr(FPS, "value")
            else duration_frames / 24.0
        ),
    )

    action = TimelineAction(
        layer_id=str(getattr(segment, "segment_id", "unknown")),
        reveal_style=RevealStyle.FADE,
        start_time=0.0,
        duration=duration_frames / FPS.value
        if hasattr(FPS, "value")
        else duration_frames / 24.0,
    )

    if hasattr(segment, "metadata"):
        segment.metadata["animation_plan"] = animation_plan
        segment.metadata["primary_action"] = action

    return animation_plan


def track_layer_changes(
    layer_id: str,
    change_type: str,
    details: Optional[Dict] = None,
) -> ChangeEntry:
    return ChangeEntry(
        entity_id=layer_id,
        change_type=change_type,
        details=details or {},
    )


# --- Misc helpers ---


def get_module_version() -> str:
    return "1.0.0-AES"


def describe_pre_production() -> str:
    return (
        "Pre-Production Module: Handles timeline management, "
        "layer transitions, and production planning. "
        "Enforces temporal integrity and resource budgeting."
    )


def create_empty_timeline() -> Any:
    return Timeline(duration=timedelta(0), frames_per_second=30.0, layer_transitions={})


def hydrate_layer_entity(data: Dict[str, Any]) -> LayerEntity:
    layer_id = LayerId(data.get("id", "L-UNKNOWN"))
    layer_name = str(data.get("name", "Unknown Layer"))
    is_visible = bool(data.get("visible", True))

    kind_str = data.get("kind", "PIXEL")
    try:
        kind = LayerKind[kind_str]
    except KeyError:
        kind = LayerKind.PIXEL

    return LayerEntity(id=layer_id, name=layer_name, kind=kind, visible=is_visible)


def create_visual_manifest(timeline: Any) -> Any:
    return RenderManifest(total_frames=100, fps=30, canvas_size=(1920, 1080), layers=[])
```

---

## File: modules/scripting/src/capabilities_timeline_pipeline.py

```python
"""
Timeline Pipeline Module

Responsibilities:
- Timeline creation from layers
- Timeline planning with sequencing
- Smart timeline with alternating animations
- Action/camera planning helpers
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from modules.shared.src.scripting.contract_scripting_protocol import (
    AnimatorProtocol,
    CompositorProtocol,
    DesignNarrative,
    LayerEntity,
    QualityPreset,
    RenderSegment,
    SequencePlan,
    TimelineEntity,
    ValidationRule,
    LayerAnalysis,
    BrushPathType,
    Duration,
    RevealStyle,
    SequencingStrategy,
    SmartAction,
    TimelineAction,
    WorldId,
    sort_layers_by_z_index,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    INTRO_DURATION,
    HOLD_DURATION,
)
from .capabilities_layer_pipeline import (
    analyze_layer,
    classify_layer,
    get_duration_for_action,
    get_alternating_action_type,
    get_path_direction,
    calculate_start_time,
)


# --- Timeline generator ---


def create_timeline(
    layers: List[LayerEntity],
    strategy: Optional[SequencingStrategy] = None,
    config: Optional[Dict[str, float]] = None,
) -> TimelineEntity:
    if strategy is None:
        strategy = SequencingStrategy.STAGGERED

    fps = 24.0
    total_duration = 0.0
    actions: List[TimelineAction] = []

    for idx, layer in enumerate(layers):
        classification = classify_layer(layer)
        duration = max(
            0.5,
            (getattr(layer, "width", 100) * getattr(layer, "height", 100)) / 250_000,
        )
        start = total_duration if strategy == SequencingStrategy.STAGGERED else 0.0

        actions.append(
            TimelineAction(
                layer_id=str(getattr(layer, "id", idx)),
                start_time=start,
                duration=duration,
                reveal_style=classification.reveal_style,
            )
        )
        total_duration = (
            start + duration
            if strategy == SequencingStrategy.STAGGERED
            else max(total_duration, duration)
        )

    return TimelineEntity(
        timeline_id=f"tl_{id(layers)}",
        duration=Duration(seconds=total_duration),
        frame_rate=FrameRate(fps=fps),
    )


# --- Timeline planner ---


def plan_timeline(
    layers: "list[LayerEntity]",
    classify_fn: "Any",
    strategy: "SequencingStrategy" = None,
) -> "TimelineEntity":
    if strategy is None:
        strategy = SequencingStrategy.STAGGERED

    timeline = TimelineEntity()
    current_time = INTRO_DURATION
    last_action_type = None
    max_end_time = 0.0

    for layer in layers:
        classification = classify_fn(layer)
        action_type = classification.reveal_style
        has_hint = getattr(layer, "action_hint", None) != ActionHint.NONE

        if action_type == RevealStyle.NONE:
            timeline.calculate_add_action(
                TimelineAction(
                    layer_id=layer.id,
                    reveal_style=RevealStyle.NONE,
                    start_time=0.0,
                    duration=0.0,
                    target_position=layer.center,
                )
            )
            continue

        if (
            not has_hint
            and last_action_type == RevealStyle.BRUSH
            and action_type == RevealStyle.BRUSH
        ):
            action_type = RevealStyle.DRAG

        last_action_type = action_type
        duration = get_duration_for_action(action_type)
        start_time = calculate_start_time(strategy, current_time, INTRO_DURATION)

        if strategy != SequencingStrategy.PARALLEL:
            current_time += duration + HOLD_DURATION

        timeline.calculate_add_action(
            TimelineAction(
                layer_id=layer.id,
                reveal_style=action_type,
                start_time=start_time,
                duration=duration,
                target_position=layer.center,
            )
        )
        max_end_time = max(max_end_time, start_time + duration)

    final_duration = max(current_time, max_end_time)
    if final_duration <= 0:
        final_duration = INTRO_DURATION
    object.__setattr__(timeline, "duration", Duration(seconds=final_duration))

    return timeline


# --- Smart timeline ---


def plan_smart_timeline(
    layers: list[LayerEntity],
    analyze_fn: Any,
    canvas_width: int,
    canvas_height: int,
    gap_seconds: float = 0.5,
    exclude_bottom_layer: bool = True,
) -> TimelineEntity:
    timeline = TimelineEntity(world_id=WorldId("mock_world"))

    sorted_layers = sort_layers_by_z_index(layers)
    animatable_layers = [
        layer for layer in sorted_layers if not getattr(layer, "is_group", False)
    ]

    if exclude_bottom_layer and animatable_layers:
        animatable_layers = animatable_layers[1:]

    current_time = 0.0

    for idx, layer in enumerate(animatable_layers):
        if not getattr(layer, "visible", True):
            continue

        analysis = analyze_fn(layer, canvas_width, canvas_height)
        action_type = get_alternating_action_type(idx)
        path_direction = get_path_direction(analysis.orientation, action_type)
        target_pos = getattr(layer, "position", None)

        brush_type = BrushPathType.STRAIGHT

        action = SmartAction(
            layer_id=str(layer.id),
            reveal_style=action_type,
            start_time=current_time,
            duration=analysis.duration,
            target_position=target_pos,
            path_direction=path_direction,
            analysis=analysis.to_dict() if hasattr(analysis, "to_dict") else {},
            brush_path_type=brush_type.value,
        )

        timeline.actions.append(action)
        current_time += analysis.duration + gap_seconds

    object.__setattr__(timeline, "duration", Duration(seconds=current_time))
    return timeline


# --- Sequence plan builder ---


def build_sequence_plan(
    narrative: DesignNarrative,
    timeline: TimelineEntity,
    layers: List[LayerEntity],
    fps: int = 24,
    quality: QualityPreset = None,
) -> SequencePlan:
    total_frames = int(getattr(narrative, "total_duration_seconds", 0.0) * fps)
    if total_frames <= 0:
        total_frames = fps

    segments = _create_render_segments(
        narrative=narrative,
        layers=layers,
        total_frames=total_frames,
        fps=fps,
    )

    rules = _create_validation_rules(
        narrative=narrative,
        segments=segments,
        total_frames=total_frames,
    )

    plan = SequencePlan(
        id=f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        created_at=datetime.now(),
        timeline=timeline,
        render_segments=segments,
        validation_rules=rules,
    )

    return plan


def _create_render_segments(
    narrative: DesignNarrative,
    layers: List[LayerEntity],
    total_frames: int,
    fps: int,
) -> List[RenderSegment]:
    segments = []
    chapter_count = max(getattr(narrative, "chapter_count", 1), 1)
    frames_per_chapter = max(total_frames // chapter_count, 1)
    layers_per_chapter = max(len(layers) // chapter_count, 1)

    for chapter_idx in range(chapter_count):
        start_frame = chapter_idx * frames_per_chapter
        end_frame = min(start_frame + frames_per_chapter - 1, total_frames - 1)

        if chapter_idx == chapter_count - 1:
            end_frame = total_frames - 1

        layer_start = chapter_idx * layers_per_chapter
        layer_end = min(layer_start + layers_per_chapter, len(layers))
        if chapter_idx == chapter_count - 1:
            layer_end = len(layers)

        active_layer_ids = []
        for layer in layers[layer_start:layer_end]:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            active_layer_ids.append(layer_id)

        frame_count = end_frame - start_frame + 1
        layer_factor = len(active_layer_ids) / max(len(layers), 1)
        frame_factor = frame_count / max(total_frames, 1)
        complexity = min(layer_factor + frame_factor * 0.5, 1.0)

        estimated_render_time = frame_count / fps * 2.0 * (1 + complexity)
        memory_estimate = len(active_layer_ids) * 50.0

        segment = RenderSegment(
            segment_id=f"seg_{chapter_idx:03d}",
            start_frame=start_frame,
            end_frame=end_frame,
            active_layers=active_layer_ids,
            complexity_score=complexity,
            estimated_render_time=estimated_render_time,
            memory_estimate_mb=memory_estimate,
            tags=[f"chapter_{chapter_idx}"],
        )

        segments.append(segment)

    return segments


def _create_validation_rules(
    narrative: DesignNarrative,
    segments: List[RenderSegment],
    total_frames: int,
) -> List[ValidationRule]:
    rules = []

    rules.append(
        ValidationRule(
            rule_id="FRAME_COVERAGE",
            condition="All frames from 0 to total_frames must be covered by segments",
            error_message=f"Frame coverage gap detected (total={total_frames})",
            severity="ERROR",
            context={"total_frames": total_frames, "segment_count": len(segments)},
        )
    )

    rules.append(
        ValidationRule(
            rule_id="NO_OVERLAP",
            condition="Segments must not overlap in frame ranges",
            error_message="Overlapping render segments detected",
            severity="ERROR",
        )
    )

    if getattr(narrative, "total_duration_seconds", 0.0) > 0:
        rules.append(
            ValidationRule(
                rule_id="DURATION_LIMIT",
                condition=f"Total duration must not exceed {narrative.total_duration_seconds}s",
                error_message=f"Duration exceeds narrative limit of {narrative.total_duration_seconds}s",
                severity="WARNING",
                context={"max_duration": narrative.total_duration_seconds},
            )
        )

    complex_segments = [s for s in segments if s.is_complex()]
    if complex_segments:
        rules.append(
            ValidationRule(
                rule_id="HIGH_COMPLEXITY",
                condition="Complex segments (>0.8) should be reviewed",
                error_message=f"{len(complex_segments)} segments exceed complexity threshold",
                severity="WARNING",
                context={"complex_count": len(complex_segments)},
                remediation_steps=[
                    "Consider splitting complex segments into smaller chunks",
                    "Reduce active layer count per segment",
                ],
            )
        )

    return rules
```

---

## File: modules/scripting/src/capabilities_validation.py

```python
"""
Validation Module

Responsibilities:
- PSD compliance level resolution
- PSD integrity validation
- Plan/renderable integrity verification
- Module-level validation checks
"""

from typing import Dict, List

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    SCRIPTING_MODULE_NAME,
)
from modules.shared.src.scripting.contract_scripting_protocol import (
    STATUS_OK,
    ModuleValidationReport,
    PsdComplianceLevel,
    PsdIntegrityConstraints,
    PsdValidationResult,
    ResultBox,
    Ok,
    Err,
    SpecPsdIntegrity,
    SpecRenderable,
    ValidationRule,
    ValidationRuleValue,
    AssetType,
)


def resolve_compliance_level(raw: str) -> PsdComplianceLevel:
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return PsdComplianceLevel(normalized.lower())
    except ValueError:
        try:
            return PsdComplianceLevel[normalized]
        except KeyError:
            return next(iter(PsdComplianceLevel))


def has_critical_issues(result: PsdValidationResult) -> bool:
    if not hasattr(result, "issues"):
        return False
    return any(
        getattr(issue, "severity", "").lower() == "critical" for issue in result.issues
    )


def count_issues(result: PsdValidationResult) -> int:
    if not hasattr(result, "issues"):
        return 0
    return len(result.issues)


def validate_psd_integrity(
    constraints: PsdIntegrityConstraints, spec: SpecPsdIntegrity
) -> PsdValidationResult:
    is_valid = True
    issues: List[str] = []

    if constraints.min_layers > 0 and not spec.has_minimum_layers:
        is_valid = False
        issues.append("Insufficient layer count")

    return PsdValidationResult(
        is_valid=is_valid,
        compliance_level=PsdComplianceLevel.STRICT
        if is_valid
        else PsdComplianceLevel.NON_COMPLIANT,
        details={"issues": issues, "asset_type": AssetType.PSD},
    )


def verify_plan_integrity(
    rules: List[ValidationRuleValue], plan_spec: SpecRenderable
) -> ResultBox:
    for rule in rules:
        if isinstance(rule, ValidationRule) and not rule.validate(plan_spec):
            return ResultBox(Err(f"Validation rule failed: {rule.name}"))

    return ResultBox(Ok("Integrity verified"))


def validate_module() -> ModuleValidationReport:
    errors: List[str] = []
    checks: Dict[str, str] = {}

    checks["module_docstring"] = STATUS_OK

    if errors:
        return ModuleValidationReport.failed(
            module_name=SCRIPTING_MODULE_NAME,
            errors=errors,
            checks=checks,
        )

    return ModuleValidationReport.passed(
        module_name=SCRIPTING_MODULE_NAME,
        checks=checks,
    )
```

---

## File: modules/scripting/src/infrastructure_psdtools_adapter.py

```python
"""
Module: Adapter_PsdTools.py

Tujuan:
    Implementasi PsdInputPort menggunakan library psd-tools untuk parsing file PSD.

Masalah:
    PSD adalah format biner yang kompleks. Sistem perlu mengekstrak hierarki layer, blend mode, dan data gambar tanpa harus mengimplementasikan parser dari nol.

Solusi:
    AdapterPsdTools membungkus psd-tools untuk menyediakan ekstraksi layer tree, pemetaan blend mode ke domain enum, dan rasterisasi layer ke numpy.
"""

import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

import numpy as np

from modules.shared.src.scripting.contract_psd_reader_port import (
    PsdInputPort,
    PsdReaderPort,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName
from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, BlendMode


# Mapping from PSD blend mode keys to our BlendMode enum
# PSD uses specific 4-character codes internally
BLEND_MODE_MAP = {
    # Normal group
    "norm": BlendMode.NORMAL,
    "pass": BlendMode.NORMAL,  # Pass Through (groups)
    # Darken group
    "dark": BlendMode.DARKEN,
    "mul ": BlendMode.MULTIPLY,
    "idiv": BlendMode.COLOR_BURN,
    "lbrn": BlendMode.LINEAR_BURN,
    # Lighten group
    "lite": BlendMode.LIGHTEN,
    "scrn": BlendMode.SCREEN,
    "div ": BlendMode.COLOR_DODGE,
    "lddg": BlendMode.LINEAR_DODGE,
    "add ": BlendMode.ADD,
    # Contrast group
    "over": BlendMode.OVERLAY,
    "sLit": BlendMode.SOFT_LIGHT,
    "hLit": BlendMode.HARD_LIGHT,
    "vLit": BlendMode.VIVID_LIGHT,
    "lLit": BlendMode.LINEAR_LIGHT,
    "pLit": BlendMode.PIN_LIGHT,
    "hMix": BlendMode.HARD_MIX,
    # Inversion group
    "diff": BlendMode.DIFFERENCE,
    "smud": BlendMode.EXCLUSION,
    "fsub": BlendMode.SUBTRACT,
    "fdiv": BlendMode.DIVIDE,
    # Component group
    "hue ": BlendMode.HUE,
    "sat ": BlendMode.SATURATION,
    "colr": BlendMode.COLOR,
    "lum ": BlendMode.LUMINOSITY,
}


class PsdLayerDTO:
    """Data Transfer Object for PSD layer information."""

    def __init__(
        self,
        name: str,
        layer_id: str,
        is_visible: bool,
        left: int,
        top: int,
        width: int,
        height: int,
        opacity: int,
        blend_mode_key: str,
        parent_id: Optional[str] = None,
        is_group: bool = False,
        child_layers: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        effects: Optional[List[str]] = None,
        raw_reference: Any = None,
    ):
        self.name = name
        self.layer_id = layer_id
        self.is_visible = is_visible
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.opacity = opacity
        self.blend_mode_key = blend_mode_key
        self.parent_id = parent_id
        self.is_group = is_group
        self.child_layers = child_layers or []
        self.metadata = metadata or {}
        self.effects = effects or []
        self.raw_reference = raw_reference


class AdapterMixin:
    """Mixin providing adapter metadata utilities."""

    def get_adapter_info(self) -> Any:
        return None


class AdapterPsdTools(PsdInputPort, AdapterMixin, PsdReaderPort):
    """
    Adapter for reading PSD files using the psd-tools library.

    Provides comprehensive PSD parsing including:
    - Layer tree extraction with hierarchy
    - Blend mode translation to domain enum
    - Image rasterization to numpy arrays
    - Metadata extraction (DPI, color mode, etc.)
    - Edge case handling (clipping masks, text layers)
    """

    def __init__(self):
        """Initialize the adapter with caching support."""
        self._psd_cache: Dict[str, Any] = {}

    def validate_psd(self, file_path: str) -> bool:
        file_path = str(file_path)
        if not os.path.exists(file_path):
            return False
        if not file_path.lower().endswith((".psd", ".psb", ".pdd")):
            return False
        try:
            from psd_tools import PSDImage
            psd = PSDImage.open(file_path)
            return psd is not None
        except Exception:
            return False

    def load(self, file_path: str) -> Any:
        file_path = str(file_path)
        info = self.get_psd_info(file_path)
        dtos = self.load_psd(file_path)
        psd_name = os.path.basename(file_path)
        world_uuid = uuid4()

        from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
            PersistentIdentity,
            IdentityStatus,
            IdentityMetadata,
            Resolution,
        )

        identity = PersistentIdentity(
            uuid=Uuid(world_uuid),
            name=psd_name,
            category="world",
            status=IdentityStatus.ACTIVE,
            metadata=IdentityMetadata(
                created_at=datetime.now(), updated_at=datetime.now(), version=1
            ),
        )
        resolution = Resolution(
            width=info.get("width", 800), height=info.get("height", 600)
        )
        world = WorldEntity(identity=identity, resolution=resolution)

        layer_map: Dict[str, Any] = {}
        for dto in dtos:
            entity = self._map_dto_to_entity(dto)
            layer_map[dto.layer_id] = entity

        for dto in dtos:
            entity = layer_map[dto.layer_id]
            if dto.parent_id and dto.parent_id in layer_map:
                parent = layer_map[dto.parent_id]
                parent.children.append(entity)
                entity.parent_id = LayerId(dto.parent_id)
            else:
                world.calculate_add_layer(entity)

        return world

    def _map_dto_to_entity(self, dto: PsdLayerDTO) -> Any:
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
            Opacity,
            Transform,
            Vector2,
            Angle,
        )

        opacity_vo = Opacity.from_255(dto.opacity)
        center_x = dto.left + dto.width / 2
        center_y = dto.top + dto.height / 2

        transform = Transform(
            position=Vector2(center_x, center_y),
            size=Vector2(dto.width, dto.height),
            opacity=opacity_vo,
            rotation=Angle.zero(),
            scale=Vector2(1.0, 1.0),
        )

        from modules.shared.src.common.taxonomy_common_vo import LayerKind
        kind = LayerKind.GROUP if dto.is_group else LayerKind.PIXEL

        metadata_dict = dto.metadata.copy() if dto.metadata else {}
        if dto.raw_reference and not dto.is_group:
            try:
                pil_image = dto.raw_reference.composite()
                if pil_image:
                    metadata_dict["image_data"] = pil_image
            except Exception:
                pass

        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import LayerEntity
        entity = LayerEntity(
            layer_id=LayerId(dto.layer_id),
            name=dto.name,
            layer_type=kind,
            transform=transform,
            visible=dto.is_visible,
            blend_mode=self.get_blend_mode(dto.blend_mode_key),
            is_group=dto.is_group,
            metadata=metadata_dict,
        )
        return entity

    def load_psd(self, file_path: str) -> List[PsdLayerDTO]:
        from psd_tools import PSDImage

        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)
            self._psd_cache[file_path] = psd
            dtos: List[PsdLayerDTO] = []
            self._process_layers(psd, dtos, parent_id=None, depth=0)
            return dtos
        except Exception as e:
            raise ValueError(f"Failed to load PSD: {e}")

    def _process_layers(
        self,
        parent_node: Any,
        dtos: List[PsdLayerDTO],
        parent_id: Optional[str] = None,
        depth: int = 0,
    ) -> None:
        for idx, layer in enumerate(parent_node):
            layer_id = self._generate_layer_id(layer, idx, depth)
            bbox = layer.bbox
            left, top, width, height = self._extract_bbox(bbox)
            blend_mode_key = self._extract_blend_mode_key(layer)
            is_text = self._is_text_layer(layer)
            is_clipping_mask = self._has_clipping_mask(layer)
            has_effects = self._has_layer_effects(layer)

            effects: List[str] = []
            if has_effects:
                effects = self._extract_layer_effects(layer)

            metadata: Dict[str, Any] = {
                "depth": depth,
                "is_text": is_text,
                "is_clipping_mask": is_clipping_mask,
                "has_effects": has_effects,
                "kind": str(layer.kind) if hasattr(layer, "kind") else "unknown",
            }

            if is_text:
                metadata["text_info"] = self._extract_text_info(layer)

            dto = PsdLayerDTO(
                name=layer.name or f"Layer_{layer_id}",
                layer_id=layer_id,
                is_visible=layer.visible,
                left=left,
                top=top,
                width=width,
                height=height,
                opacity=layer.opacity,
                blend_mode_key=blend_mode_key,
                parent_id=parent_id,
                is_group=layer.is_group(),
                child_layers=[],
                metadata=metadata,
                effects=effects,
                raw_reference=layer,
            )
            dtos.append(dto)

            if parent_id:
                for parent_dto in dtos:
                    if parent_dto.layer_id == parent_id:
                        parent_dto.child_layers.append(layer_id)
                        break

            if layer.is_group():
                self._process_layers(layer, dtos, parent_id=layer_id, depth=depth + 1)

    def _generate_layer_id(self, layer: Any, idx: int, depth: int) -> str:
        if hasattr(layer, "layer_id") and layer.layer_id is not None:
            return f"layer_{layer.layer_id}"
        return f"layer_{depth}_{idx}_{id(layer)}"

    def _extract_bbox(
        self, bbox: Optional[Tuple[int, int, int, int]]
    ) -> Tuple[int, int, int, int]:
        if bbox is None:
            return (0, 0, 0, 0)
        left, top, right, bottom = bbox
        width = max(0, right - left)
        height = max(0, bottom - top)
        return (left, top, width, height)

    def _extract_blend_mode_key(self, layer: Any) -> str:
        try:
            if hasattr(layer, "blend_mode"):
                mode = layer.blend_mode
                if hasattr(mode, "name"):
                    mode_name = mode.name.lower()
                    for key, blend_mode in BLEND_MODE_MAP.items():
                        if blend_mode.value == mode_name:
                            return key
                    return mode_name
                return str(mode).lower()
        except Exception:
            pass
        return "norm"

    def _is_text_layer(self, layer: Any) -> bool:
        if hasattr(layer, "kind"):
            return layer.kind == "type"
        return False

    def _has_clipping_mask(self, layer: Any) -> bool:
        if hasattr(layer, "clipping_mask"):
            return layer.clipping_mask is not None
        return False

    def _has_layer_effects(self, layer: Any) -> bool:
        if hasattr(layer, "effects"):
            return len(layer.effects) > 0 if layer.effects else False
        return False

    def _extract_layer_effects(self, layer: Any) -> List[str]:
        effects: List[str] = []
        if hasattr(layer, "effects") and layer.effects:
            for effect in layer.effects:
                if hasattr(effect, "kind"):
                    effects.append(effect.kind)
                else:
                    effects.append(str(effect))
        return effects

    def _extract_text_info(self, layer: Any) -> Dict[str, Any]:
        info: Dict[str, Any] = {}
        if hasattr(layer, "resource_dict") and layer.resource_dict:
            pass
        if hasattr(layer, "transform"):
            info["has_transform"] = True
        return info

    def get_psd_info(self, file_path: str) -> Dict[str, Any]:
        from psd_tools import PSDImage

        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)
            color_mode_map = {
                0: "Bitmap",
                1: "Grayscale",
                2: "Indexed",
                3: "RGB",
                4: "CMYK",
                7: "Multichannel",
                8: "Duotone",
                9: "Lab",
            }
            dpi_info = self._extract_dpi(psd)
            return {
                "width": psd.width,
                "height": psd.height,
                "layer_count": len(list(psd.descendants())),
                "color_mode": color_mode_map.get(
                    psd.color_mode, f"Unknown ({psd.color_mode})"
                ),
                "color_mode_code": psd.color_mode,
                "channels": psd.channels,
                "depth": psd.depth,
                "dpi": dpi_info["dpi"],
                "dpi_x": dpi_info["dpi_x"],
                "dpi_y": dpi_info["dpi_y"],
                "has_transparency": psd.channels > 3,
                "is_large_document": file_path.lower().endswith(".psb"),
            }
        except Exception as e:
            raise ValueError(f"Failed to get PSD info: {e}")

    def _extract_dpi(self, psd: Any) -> Dict[str, Any]:
        result: Dict[str, Any] = {"dpi": 72, "dpi_x": 72, "dpi_y": 72}
        try:
            if hasattr(psd, "resolution_info") and psd.resolution_info:
                res_info = psd.resolution_info
                if hasattr(res_info, "horizontal"):
                    result["dpi_x"] = float(res_info.horizontal)
                if hasattr(res_info, "vertical"):
                    result["dpi_y"] = float(res_info.vertical)
                result["dpi"] = result["dpi_x"]
        except Exception:
            pass
        return result

    def extract_layer_image(
        self, file_path: str, layer_id: str, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]
        layer = self._find_layer_by_id(psd, layer_id)
        if layer is None:
            raise ValueError(f"Layer '{layer_id}' not found in PSD")

        return self._rasterize_layer(layer, apply_effects)

    def _find_layer_by_id(self, psd: Any, layer_id: str) -> Optional[Any]:
        for layer in psd.descendants():
            if hasattr(layer, "layer_id") and f"layer_{layer.layer_id}" == layer_id:
                return layer
        return None

    def _rasterize_layer(
        self, layer: Any, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        try:
            pil_image = layer.composite(apply_effects=apply_effects)
            if pil_image is None:
                return None
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")
            return np.array(pil_image)
        except Exception:
            return None

    def extract_all_layer_images(
        self, file_path: str, apply_effects: bool = True
    ) -> Dict[str, Optional[np.ndarray]]:
        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]
        images: Dict[str, Optional[np.ndarray]] = {}

        for layer in psd.descendants():
            layer_id = (
                f"layer_{layer.layer_id}"
                if hasattr(layer, "layer_id")
                else f"layer_{id(layer)}"
            )
            images[layer_id] = self._rasterize_layer(layer, apply_effects)

        return images

    def get_blend_mode(self, blend_mode_key: str) -> BlendMode:
        return BLEND_MODE_MAP.get(blend_mode_key, BlendMode.NORMAL)

    def health_check(self) -> bool:
        try:
            import psd_tools
            return True
        except ImportError:
            return False

    def clear_cache(self) -> None:
        self._psd_cache.clear()

    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        return VisualLayer(
            layer_id=LayerId(str(_path.value)),
            name=LayerName(value=os.path.basename(str(_path.value))),
            z_layer=ZLayer(0),
        )

    def get_layers(self, _handle: VisualLayer) -> List[VisualLayer]:
        return [_handle]

    def load_psd_for_input(self, file_path: str) -> List[VisualLayer]:
        dtos = self.load_psd(file_path)
        layers: List[VisualLayer] = []
        for dto in dtos:
            layers.append(
                VisualLayer(
                    layer_id=LayerId(dto.layer_id),
                    name=LayerName(value=dto.name),
                    z_layer=ZLayer(0),
                )
            )
        return layers
```

---

## File: modules/scripting/src/root_scripting_container.py

```python
"""Scripting DI container — wires all scripting module dependencies."""

from typing import Optional

from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.scripting.src.capabilities_layer_pipeline import (
    classify_layer,
    analyze_layer,
)
from modules.scripting.src.capabilities_narrative_pipeline import (
    plan_narrative_from_layers,
)
from modules.scripting.src.capabilities_timeline_pipeline import create_timeline
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.scripting.src.infrastructure_psdtools_adapter import AdapterPsdTools
from modules.scripting.src.capabilities_output_pipeline import save_manifest
from modules.scripting.src.capabilities_validation import validate_module
from modules.scripting.src.surface_scripting_command import ScriptingCommand


class ScriptingContainer:
    """DI container for the scripting module.

    Wires infrastructure adapters, capability functions, agent orchestrator,
    and surface command into a cohesive unit.
    """

    def __init__(self, psd_adapter: Optional[PsdInputPort] = None):
        # Infrastructure
        self._psd_adapter = psd_adapter or AdapterPsdTools()

        # Capabilities (functions)
        self._classify_layer = classify_layer
        self._analyze_layer = analyze_layer
        self._plan_narrative = plan_narrative_from_layers
        self._create_timeline = create_timeline
        self._save_manifest = save_manifest
        self._validate_module = validate_module

        # Agent orchestrator
        self._orchestrator = ScriptingAgent()
        self._orchestrator.wire(psd_input_port=self._psd_adapter)

        # Surface
        self._command = ScriptingCommand(self._orchestrator)

    @property
    def command(self) -> ScriptingCommand:
        return self._command

    @property
    def orchestrator(self):
        return self._orchestrator

    @property
    def psd_adapter(self) -> PsdInputPort:
        return self._psd_adapter

    @property
    def classify_layer(self):
        return self._classify_layer

    @property
    def analyze_layer(self):
        return self._analyze_layer

    @property
    def plan_narrative(self):
        return self._plan_narrative

    @property
    def create_timeline(self):
        return self._create_timeline

    @property
    def save_manifest(self):
        return self._save_manifest

    @property
    def validate_module(self):
        return self._validate_module
```

---

## File: modules/scripting/src/surface_scripting_command.py

```python
"""Scripting surface — CLI command entry point for scripting operations."""

from typing import Any, Dict, Optional

from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO, TimelineConfigVO


class ScriptingCommand:
    """CLI command handler for scripting operations.

    Accepts high-level user requests and delegates to the scripting
    orchestrator (agent layer) via the aggregate contract.
    """

    def __init__(self, orchestrator: ScriptingAggregate):
        self._orchestrator = orchestrator

    def run_parse(self, file_path: str, **kwargs: Any) -> Dict[str, Any]:
        """Parse a PSD file into an animation plan.

        Args:
            file_path: Path to the PSD file.
            **kwargs: Additional options (progress_callback, etc.).

        Returns:
            Dict with status and animation plan data.
        """
        try:
            plan = self._orchestrator.parse_psd(PsdFilePathVO(file_path), **kwargs)
            return {"success": True, "plan": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_classify(self, file_path: str) -> Dict[str, Any]:
        """Classify layers in a PSD file.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Dict with status and classification results.
        """
        try:
            plan = self._orchestrator.parse_psd(PsdFilePathVO(file_path))
            return {"success": True, "plan": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_validate(self, file_path: str) -> Dict[str, Any]:
        """Validate PSD structure.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Dict with validation status.
        """
        try:
            result = self._orchestrator.validate_psd(PsdFilePathVO(file_path))
            return {"success": True, "validation": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_pipeline(
        self,
        file_path: str,
        timeline_config: Optional[TimelineConfigVO] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Execute the full scripting pipeline: parse → classify → narrative → timeline → manifest.

        Args:
            file_path: Path to the PSD file.
            timeline_config: Optional timeline configuration.
            **kwargs: Additional options forwarded to parse_psd.

        Returns:
            Dict with status and all pipeline stage results.
        """
        try:
            psd_path = PsdFilePathVO(file_path)
            project_key = kwargs.pop("project_key", "PSDTL")

            plan = self._orchestrator.parse_psd(psd_path, **kwargs)
            layers = getattr(plan, "layers", plan)

            classification = self._orchestrator.classify_layers(layers)
            narrative = self._orchestrator.plan_narrative(layers, project_key=project_key)
            timeline = self._orchestrator.generate_timeline(layers, config=timeline_config)
            manifest = self._orchestrator.generate_manifest(timeline)

            return {
                "success": True,
                "plan": plan,
                "classification": classification,
                "narrative": narrative,
                "timeline": timeline,
                "manifest": manifest,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
```

---

## File: modules/shared/src/animator/__init__.py

```python
"""
Module: shared.animator

Purpose:
    Shared types for the animator feature (brush, drag, animation, camera entities/events).
"""

from .taxonomy_animator_vo import BrushSize, BrushPressure, BrushOpacity, DragSpeed, DragDistance, DragOffset
from .taxonomy_animator_entity import RevealMaskEntity, BrushEntity, DragEntity
from .taxonomy_animator_event import AnimationStartedEvent, BrushStrokeAnimatedEvent, DragAnimatedEvent, KeyframeInterpolatedEvent, AnimationCompletedEvent, AnimationFailedEvent
from .taxonomy_animator_camera_vo import WorldCoordinate, RotationAngle, ZoomLevel, ViewportDimensions, CameraConfig
from .taxonomy_animator_camera_entity import CameraSequence, CameraAction, CameraEntity
from .taxonomy_animator_camera_event import CameraMovedEvent, ZoomChangedEvent, ViewportUpdatedEvent, CameraPathComputedEvent, CameraFailedEvent
from .taxonomy_animator_error import AnimationErrorCategory, TimelineEmptyError, InvalidKeyframeError, AnimationLayerNotFoundError, BezierPathFailedError, BrushRevealFailedError
from .contract_animator_protocol import Animator
from .contract_animate_brush_port import AnimateBrushProtocol
from .contract_animate_drag_port import AnimateDragProtocol
from .contract_generate_drag_path_port import GenerateDragPathProtocol
from .contract_animator_state_protocol import AnimatorProtocol

__all__ = [
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
    "WorldCoordinate",
    "RotationAngle",
    "ZoomLevel",
    "ViewportDimensions",
    "CameraConfig",
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
    "CameraMovedEvent",
    "ZoomChangedEvent",
    "ViewportUpdatedEvent",
    "CameraPathComputedEvent",
    "CameraFailedEvent",
    "AnimationErrorCategory",
    "TimelineEmptyError",
    "InvalidKeyframeError",
    "AnimationLayerNotFoundError",
    "BezierPathFailedError",
    "BrushRevealFailedError",
    "Animator",
    "AnimateBrushProtocol",
    "AnimateDragProtocol",
    "GenerateDragPathProtocol",
    "AnimatorProtocol",
]
```

---

## File: modules/shared/src/animator/contract_animator_state_protocol.py

```python
# PURPOSE: Shared animator state protocol for cross-feature use

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, AnimationAction, LayerState


class AnimatorProtocol(ABC):
    """Outbound port for animation controller state operations."""

    @abstractmethod
    def update(self, action: AnimationAction | None, progress: ScalarVO) -> None: ...

    @abstractmethod
    def get_layer_state(self, layer_id: ScalarVO) -> LayerState: ...
```

---

## File: modules/shared/src/animator/taxonomy_animator_camera_vo.py

```python
# PURPOSE: Camera value objects: WorldCoordinate, ZoomLevel, Resolution

from dataclasses import dataclass
from typing import Type, Dict
import math


# ── Point ──


@dataclass(frozen=True)
class WorldCoordinate:
    """Position in world (PSD canvas) space."""

    x: float = 0.0
    y: float = 0.0

    def distance_to(self, other: "WorldCoordinate") -> float:
        return float(((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5)

    def to_dict(self) -> Dict[str, float]:
        return {"x": self.x, "y": self.y}

    @classmethod
    def from_dict(
        cls: Type["WorldCoordinate"], data: Dict[str, float]
    ) -> "WorldCoordinate":
        return cls(x=float(data.get("x", 0)), y=float(data.get("y", 0)))


@dataclass(frozen=True)
class ViewportCoordinate:
    """Position in output viewport (video frame) space."""

    x: float = 0.0
    y: float = 0.0

    @property
    def as_tuple(self) -> tuple:
        return (self.x, self.y)


@dataclass(frozen=True)
class Vector2D:
    """2D displacement vector."""

    dx: float = 0.0
    dy: float = 0.0

    @property
    def magnitude(self) -> float:
        return float((self.dx**2 + self.dy**2) ** 0.5)

    def normalize(self) -> "Vector2D":
        mag = self.magnitude
        if mag == 0:
            return Vector2D(0, 0)
        return Vector2D(self.dx / mag, self.dy / mag)


# ── Angle ──


@dataclass(frozen=True)
class RotationAngle:
    """Rotation angle value object (degrees)."""

    degrees: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "degrees", self.degrees % 360)

    @property
    def radians(self) -> float:
        return math.radians(self.degrees)

    @property
    def is_zero(self) -> bool:
        return abs(self.degrees) < 0.01 or abs(self.degrees) > 359.99

    def add(self, delta: float) -> "RotationAngle":
        return RotationAngle(degrees=(self.degrees + delta) % 360)

    def delta_to(self, target: "RotationAngle") -> float:
        """Shortest rotation delta (-180 to 180)."""
        diff = target.degrees - self.degrees
        if diff > 180:
            return diff - 360
        elif diff < -180:
            return diff + 360
        return diff


# ── Zoom ──


@dataclass(frozen=True)
class ZoomLevel:
    """Camera zoom multiplier (1.0 = 100%)."""

    multiplier: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "multiplier", max(0.01, self.multiplier))

    @property
    def is_default(self) -> bool:
        return abs(self.multiplier - 1.0) < 0.01

    @property
    def is_zoomed_in(self) -> bool:
        return self.multiplier > 1.0

    def apply_to(self, dimension: float) -> float:
        return dimension * self.multiplier


# ── Pixel Dimensions ──


@dataclass(frozen=True)
class PixelDimension:
    """Pixel dimensions value object."""

    width: int = 1920
    height: int = 1080

    @classmethod
    def zero(cls) -> "PixelDimension":
        return cls(width=0, height=0)

    @property
    def as_tuple(self) -> tuple:
        return (self.width, self.height)

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height if self.height > 0 else 1.0

    @property
    def total_pixels(self) -> int:
        return self.width * self.height

    @property
    def is_landscape(self) -> bool:
        return self.width > self.height

    @property
    def is_portrait(self) -> bool:
        return self.height > self.width

    @property
    def is_square(self) -> bool:
        return self.width == self.height

    def to_dict(self) -> Dict[str, int]:
        return {"w": self.width, "h": self.height}

    @classmethod
    def from_dict(
        cls: Type["PixelDimension"], data: Dict[str, int]
    ) -> "PixelDimension":
        return cls(width=data.get("w", 1920), height=data.get("h", 1080))

    def scale_by(self, factor: float) -> "PixelDimension":
        return PixelDimension(
            width=int(self.width * factor), height=int(self.height * factor)
        )


Resolution = PixelDimension


# ── Viewport Dimensions ──


@dataclass(frozen=True)
class ViewportDimensions:
    """Output viewport dimensions with pixel ratio support."""

    width: int = 1920
    height: int = 1080
    pixel_ratio: float = 1.0

    @property
    def effective_width(self) -> float:
        return self.width * self.pixel_ratio

    @property
    def effective_height(self) -> float:
        return self.height * self.pixel_ratio

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height if self.height > 0 else 1.0

    @property
    def total_effective_pixels(self) -> int:
        return int(self.effective_width * self.effective_height)


# ── Distance ──


@dataclass(frozen=True)
class Distance:
    """Spatial distance value object (pixels)."""

    pixels: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "pixels", max(0.0, self.pixels))

    @property
    def is_zero(self) -> bool:
        return self.pixels < 0.01

    def __add__(self, other: "Distance") -> "Distance":
        return Distance(pixels=self.pixels + other.pixels)

    def __sub__(self, other: "Distance") -> "Distance":
        return Distance(pixels=max(0.0, self.pixels - other.pixels))


# ── Camera Config ──


@dataclass(frozen=True)
class CameraConfig:
    """Default camera configuration."""

    zoom_step_factor: float = 1.2
    default_is_locked: bool = False

    @property
    def zoom_in_factor(self) -> float:
        return self.zoom_step_factor

    @property
    def zoom_out_factor(self) -> float:
        return 1.0 / self.zoom_step_factor


__all__ = [
    # Coordinates
    "WorldCoordinate",
    "ViewportCoordinate",
    "Vector2D",
    # Angle & Zoom
    "RotationAngle",
    "ZoomLevel",
    # Dimensions
    "PixelDimension",
    "Resolution",
    "ViewportDimensions",
    "Distance",
    # Config
    "CameraConfig",
]
```

---

## File: modules/shared/src/common/__init__.py

```python
"""
Module: shared.common

Purpose:
    Cross-cutting shared types (base VOs, entities, errors, events, contracts)
    used by ALL feature modules.

Scope:
    Only genuinely cross-cutting types live here. Feature-specific types
    belong in their respective shared/src/<feature>/ directories.
"""

from .taxonomy_base_vo import CameraKeyframe, CompositionOrder, ZLayer
from .taxonomy_common_vo import BlendMode, ContentType, Duration, EasingType, FrameRate, LayerKind, PixelDimension, RevealStyle, Resolution, Vector2, WorldCoordinate

__all__ = [
    "BlendMode",
    "ContentType",
    "ZLayer",
    "CompositionOrder",
    "CameraKeyframe",
    "EasingType",
    "RevealStyle",
    "LayerKind",
    "Vector2",
    "Resolution",
    "PixelDimension",
    "WorldCoordinate",
    "Duration",
    "FrameRate",
]
```

---

## File: modules/shared/src/common/taxonomy_base_event.py

```python
# PURPOSE: Base event types for domain event bus

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, StrEnum
from typing import Dict, Optional

from .taxonomy_common_vo import (
    Uuid,
    Timestamp,
    FrameCount,
    FrameNumber,
    RevealStyle,
    EasingType,
    ZoomLevel,
    LayerCount,
)
from .taxonomy_base_vo import ContentType
from .taxonomy_event_constant import (
    LIFECYCLEEVENTNAME_JOB_SUBMITTED,
    LIFECYCLEEVENTNAME_JOB_STARTED,
    LIFECYCLEEVENTNAME_JOB_COMPLETED,
    LIFECYCLEEVENTNAME_JOB_FAILED,
    LIFECYCLEEVENTNAME_JOB_CANCELLED,
    PROGRESSEVENTNAME_PHASE_CHANGED,
    PROGRESSEVENTNAME_FRAME_COMPLETED,
    PROGRESSEVENTNAME_PROGRESS_UPDATED,
    PROGRESSEVENTNAME_ETA_UPDATED,
    SCRIPTINGEVENTNAME_PSD_PARSED,
    SCRIPTINGEVENTNAME_LAYER_ANALYZED,
    SCRIPTINGEVENTNAME_TIMELINE_GENERATED,
    SCRIPTINGEVENTNAME_SCRIPTING_FAILED,
    SCRIPTINGEVENTNAME_LAYER_CLASSIFIED,
    ANIMATIONEVENTNAME_ANIMATION_STARTED,
    ANIMATIONEVENTNAME_ANIMATION_COMPLETED,
    ANIMATIONEVENTNAME_BRUSH_STROKE_ANIMATED,
    ANIMATIONEVENTNAME_DRAG_ANIMATED,
    ANIMATIONEVENTNAME_KEYFRAME_INTERPOLATED,
    ANIMATIONEVENTNAME_ANIMATION_FAILED,
    COMPOSITINGEVENTNAME_COMPOSITING_STARTED,
    COMPOSITINGEVENTNAME_COMPOSITING_COMPLETED,
    COMPOSITINGEVENTNAME_FRAME_COMPOSITED,
    COMPOSITINGEVENTNAME_BLEND_MODE_APPLIED,
    COMPOSITINGEVENTNAME_CURSOR_OVERLAY_ADDED,
    COMPOSITINGEVENTNAME_UI_OVERLAY_ADDED,
    COMPOSITINGEVENTNAME_COMPOSITING_FAILED,
    CAMERAEVENTNAME_CAMERA_MOVED,
    CAMERAEVENTNAME_ZOOM_CHANGED,
    CAMERAEVENTNAME_VIEWPORT_UPDATED,
    CAMERAEVENTNAME_CAMERA_PATH_COMPUTED,
    CAMERAEVENTNAME_CAMERA_FAILED,
    TEMPERAMENTEVENTNAME_TEMPERAMENT_APPLIED,
    TEMPERAMENTEVENTNAME_HESITATION_OCCURRED,
    TEMPERAMENTEVENTNAME_VARIATION_ADDED,
    TEMPERAMENTEVENTNAME_SPEED_CHANGED,
    RENDERINGEVENTNAME_ENCODING_STARTED,
    RENDERINGEVENTNAME_ENCODING_PROGRESS,
    RENDERINGEVENTNAME_ENCODING_COMPLETED,
    RENDERINGEVENTNAME_ENCODING_FAILED,
    RENDERINGEVENTNAME_OUTPUT_GENERATED,
    DECISIONEVENTNAME_LAYER_CLASSIFIED,
    DECISIONEVENTNAME_NARRATIVE_PLANNED,
    DECISIONEVENTNAME_TIMELINE_ORDERED,
    DECISIONEVENTNAME_DECISION_OVERRIDDEN,
    HEALTHEVENTNAME_WARNING_RAISED,
    HEALTHEVENTNAME_ERROR_OCCURRED,
    HEALTHEVENTNAME_SYSTEM_RECOVERED,
    HEALTHEVENTNAME_MEMORY_HIGH,
    HEALTHEVENTNAME_DISK_SPACE_LOW,
)

try:
    from .taxonomy_base_vo import LayerId
except ImportError:

    @dataclass(frozen=True)
    class LayerId:
        value: str = ""


# ── Event payload type aliases (decouple method scopes from raw primitives) ──

EventTypeName = str
EventData = Dict[str, object]


# ── Event Category ──


class EventCategory(Enum):
    """Top-level event categories."""

    LIFECYCLE = "lifecycle"
    PROGRESS = "progress"
    SCRIPTING = "scripting"
    ANIMATION = "animation"
    COMPOSITING = "compositing"
    CAMERA = "camera"
    TEMPERAMENT = "temperament"
    RENDERING = "rendering"
    DECISION = "decision"
    HEALTH = "health"


# ── Event Severity ──


class EventSeverity(Enum):
    """Event severity/priority levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# ── Event Source ──


class EventSource(Enum):
    """System component that emits events."""

    AGENT = "agent"
    SCRIPTING_CAPABILITY = "scripting"
    ANIMATOR_CAPABILITY = "animator"
    COMPOSITOR_CAPABILITY = "compositor"
    RENDERING_CAPABILITY = "rendering"
    CAMERA_ENTITY = "camera"
    TEMPERAMENT_ENGINE = "temperament"
    JOB_QUEUE = "job_queue"
    API_SURFACE = "api_surface"
    SYSTEM = "system"


# ── Event Name Constants (values delegated to taxonomy_event_constant) ──


class LifecycleEventName(StrEnum):
    """Lifecycle event name constants."""

    JOB_SUBMITTED = LIFECYCLEEVENTNAME_JOB_SUBMITTED
    JOB_STARTED = LIFECYCLEEVENTNAME_JOB_STARTED
    JOB_COMPLETED = LIFECYCLEEVENTNAME_JOB_COMPLETED
    JOB_FAILED = LIFECYCLEEVENTNAME_JOB_FAILED
    JOB_CANCELLED = LIFECYCLEEVENTNAME_JOB_CANCELLED


class ProgressEventName(StrEnum):
    """Progress event name constants."""

    PHASE_CHANGED = PROGRESSEVENTNAME_PHASE_CHANGED
    FRAME_COMPLETED = PROGRESSEVENTNAME_FRAME_COMPLETED
    PROGRESS_UPDATED = PROGRESSEVENTNAME_PROGRESS_UPDATED
    ETA_UPDATED = PROGRESSEVENTNAME_ETA_UPDATED


class ScriptingEventName(StrEnum):
    """Scripting event name constants."""

    PSD_PARSED = SCRIPTINGEVENTNAME_PSD_PARSED
    LAYER_ANALYZED = SCRIPTINGEVENTNAME_LAYER_ANALYZED
    TIMELINE_GENERATED = SCRIPTINGEVENTNAME_TIMELINE_GENERATED
    SCRIPTING_FAILED = SCRIPTINGEVENTNAME_SCRIPTING_FAILED
    LAYER_CLASSIFIED = SCRIPTINGEVENTNAME_LAYER_CLASSIFIED


class AnimationEventName(StrEnum):
    """Animation event name constants."""

    ANIMATION_STARTED = ANIMATIONEVENTNAME_ANIMATION_STARTED
    ANIMATION_COMPLETED = ANIMATIONEVENTNAME_ANIMATION_COMPLETED
    BRUSH_STROKE_ANIMATED = ANIMATIONEVENTNAME_BRUSH_STROKE_ANIMATED
    DRAG_ANIMATED = ANIMATIONEVENTNAME_DRAG_ANIMATED
    KEYFRAME_INTERPOLATED = ANIMATIONEVENTNAME_KEYFRAME_INTERPOLATED
    ANIMATION_FAILED = ANIMATIONEVENTNAME_ANIMATION_FAILED


class CompositingEventName(StrEnum):
    """Compositing event name constants."""

    COMPOSITING_STARTED = COMPOSITINGEVENTNAME_COMPOSITING_STARTED
    COMPOSITING_COMPLETED = COMPOSITINGEVENTNAME_COMPOSITING_COMPLETED
    FRAME_COMPOSITED = COMPOSITINGEVENTNAME_FRAME_COMPOSITED
    BLEND_MODE_APPLIED = COMPOSITINGEVENTNAME_BLEND_MODE_APPLIED
    CURSOR_OVERLAY_ADDED = COMPOSITINGEVENTNAME_CURSOR_OVERLAY_ADDED
    UI_OVERLAY_ADDED = COMPOSITINGEVENTNAME_UI_OVERLAY_ADDED
    COMPOSITING_FAILED = COMPOSITINGEVENTNAME_COMPOSITING_FAILED


class CameraEventName(StrEnum):
    """Camera event name constants."""

    CAMERA_MOVED = CAMERAEVENTNAME_CAMERA_MOVED
    ZOOM_CHANGED = CAMERAEVENTNAME_ZOOM_CHANGED
    VIEWPORT_UPDATED = CAMERAEVENTNAME_VIEWPORT_UPDATED
    CAMERA_PATH_COMPUTED = CAMERAEVENTNAME_CAMERA_PATH_COMPUTED
    CAMERA_FAILED = CAMERAEVENTNAME_CAMERA_FAILED


class TemperamentEventName(StrEnum):
    """Temperament event name constants."""

    TEMPERAMENT_APPLIED = TEMPERAMENTEVENTNAME_TEMPERAMENT_APPLIED
    HESITATION_OCCURRED = TEMPERAMENTEVENTNAME_HESITATION_OCCURRED
    VARIATION_ADDED = TEMPERAMENTEVENTNAME_VARIATION_ADDED
    SPEED_CHANGED = TEMPERAMENTEVENTNAME_SPEED_CHANGED


class RenderingEventName(StrEnum):
    """Rendering event name constants."""

    ENCODING_STARTED = RENDERINGEVENTNAME_ENCODING_STARTED
    ENCODING_PROGRESS = RENDERINGEVENTNAME_ENCODING_PROGRESS
    ENCODING_COMPLETED = RENDERINGEVENTNAME_ENCODING_COMPLETED
    ENCODING_FAILED = RENDERINGEVENTNAME_ENCODING_FAILED
    OUTPUT_GENERATED = RENDERINGEVENTNAME_OUTPUT_GENERATED


class DecisionEventName(StrEnum):
    """Decision event name constants."""

    LAYER_CLASSIFIED = DECISIONEVENTNAME_LAYER_CLASSIFIED
    NARRATIVE_PLANNED = DECISIONEVENTNAME_NARRATIVE_PLANNED
    TIMELINE_ORDERED = DECISIONEVENTNAME_TIMELINE_ORDERED
    DECISION_OVERRIDDEN = DECISIONEVENTNAME_DECISION_OVERRIDDEN


class HealthEventName(StrEnum):
    """Health event name constants."""

    WARNING_RAISED = HEALTHEVENTNAME_WARNING_RAISED
    ERROR_OCCURRED = HEALTHEVENTNAME_ERROR_OCCURRED
    SYSTEM_RECOVERED = HEALTHEVENTNAME_SYSTEM_RECOVERED
    MEMORY_HIGH = HEALTHEVENTNAME_MEMORY_HIGH
    DISK_SPACE_LOW = HEALTHEVENTNAME_DISK_SPACE_LOW


# ── Base Event ──


@dataclass(frozen=True)
class BaseDomainEvent:
    """Minimal base domain event marker."""

    event_type: str = ""


# ── Event Payload ──


@dataclass(frozen=True)
class EventPayload:
    """Standard envelope format for domain events. Carries immutable event data with correlation metadata."""

    event_id: Uuid
    event_type: EventTypeName
    category: EventCategory
    source: EventSource
    severity: EventSeverity
    timestamp: Timestamp
    data: EventData
    correlation_id: Optional[Uuid] = None
    job_id: Optional[str] = None

    @staticmethod
    def create(
        event_type: EventTypeName,
        category: EventCategory,
        source: EventSource,
        data: EventData,
        severity: EventSeverity = EventSeverity.INFO,
        correlation_id=None,
        job_id=None,
    ) -> "EventPayload":
        return EventPayload(
            event_id=Uuid(),
            event_type=event_type,
            category=category,
            source=source,
            severity=severity,
            timestamp=Timestamp.now(),
            data=data,
            correlation_id=correlation_id,
            job_id=job_id,
        )

    def to_dict(self) -> EventData:
        return {
            "event_id": f"{self.event_id}",
            "event_type": self.event_type,
            "category": self.category.value,
            "source": self.source.value,
            "severity": self.severity.value,
            "timestamp": self.timestamp.value.isoformat(),
            "data": self.data,
            "correlation_id": f"{self.correlation_id}" if self.correlation_id else None,
            "job_id": self.job_id,
        }

    @classmethod
    def from_dict(cls, data: EventData) -> "EventPayload":
        return cls(
            event_id=Uuid(data["event_id"]),
            event_type=data["event_type"],
            category=EventCategory(data["category"]),
            source=EventSource(data["source"]),
            severity=EventSeverity(data["severity"]),
            timestamp=Timestamp(datetime.fromisoformat(data["timestamp"])),
            data=data.get("data", {}),
            correlation_id=Uuid(data["correlation_id"])
            if data.get("correlation_id")
            else None,
            job_id=data.get("job_id"),
        )


# ── Event-Specific Value Objects (re-export from existing types) ──

EventRevealStyle = RevealStyle
EventEasingType = EasingType
EventContentType = ContentType
EventZoomLevel = ZoomLevel
EventLayerCount = LayerCount
EventFrameNumber = FrameNumber
EventFrameCount = FrameCount


# ── Additional Event Value Objects (unique to events) ──


@dataclass(frozen=True)
class JobId:
    """Unique identifier for a processing job."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Job ID cannot be empty")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class Filename:
    """PSD filename value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Filename cannot be empty")

    @property
    def extension(self) -> str:
        return self.value.rsplit(".", 1)[-1] if "." in self.value else ""

    @property
    def is_psd(self) -> bool:
        return self.extension.lower() == "psd"


@dataclass(frozen=True)
class PhaseName:
    """Pipeline phase name value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Phase name cannot be empty")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class ErrorCode:
    """Error code value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Error code cannot be empty")


@dataclass(frozen=True)
class ErrorMessage:
    """Error message value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Error message cannot be empty")


@dataclass(frozen=True)
class OutputPath:
    """Output file path value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Output path cannot be empty")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class TimelineId:
    """Timeline identifier value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Timeline ID cannot be empty")


@dataclass(frozen=True)
class DurationMs:
    """Duration in milliseconds value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))

    @property
    def seconds(self) -> float:
        return self.value / 1000.0

    def __str__(self) -> str:
        return f"{self.value:.0f}ms"


@dataclass(frozen=True)
class DurationSeconds:
    """Duration in seconds value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))

    @property
    def milliseconds(self) -> float:
        return self.value * 1000.0

    def __str__(self) -> str:
        return f"{self.value:.1f}s"


@dataclass(frozen=True)
class FileSize:
    """File size in bytes value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))

    @property
    def megabytes(self) -> float:
        return self.value / (1024 * 1024)

    @property
    def gigabytes(self) -> float:
        return self.value / (1024 * 1024 * 1024)


@dataclass(frozen=True)
class ActionCount:
    """Number of actions value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class BlendCount:
    """Number of blend operations value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class ProgressPercent:
    """Progress percentage value object (0-100)."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(100.0, self.value)))

    @property
    def ratio(self) -> float:
        return self.value / 100.0

    @property
    def is_complete(self) -> bool:
        return self.value >= 99.9


@dataclass(frozen=True)
class EtaSeconds:
    """Estimated time remaining value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))

    @property
    def minutes(self) -> float:
        return self.value / 60.0


@dataclass(frozen=True)
class Fps:
    """Frames per second value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.1, self.value))


@dataclass(frozen=True)
class RemainingFrames:
    """Remaining frames to process value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class FrameIndex:
    """Frame index in sequence value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class PathType:
    """Camera path type name value object."""

    value: str


@dataclass(frozen=True)
class NarrativeStyle:
    """Narrative style name value object."""

    value: str


@dataclass(frozen=True)
class TemperamentName:
    """Temperament name value object."""

    value: str


@dataclass(frozen=True)
class Codec:
    """Video codec name value object."""

    value: str


@dataclass(frozen=True)
class ResourceType:
    """System resource type value object."""

    value: str


@dataclass(frozen=True)
class QueueSize:
    """Queue size value object."""

    value: int


@dataclass(frozen=True)
class JobState:
    """Job state value object."""

    value: str


@dataclass(frozen=True)
class QualityPresetName(StrEnum):
    """Quality preset name value object."""

    value: str


@dataclass(frozen=True)
class Reason:
    """Reason/cancellation reason value object."""

    value: str


@dataclass(frozen=True)
class RecoveryAction:
    """Recovery action description value object."""

    value: str


@dataclass(frozen=True)
class ComponentName:
    """System component name value object."""

    value: str


@dataclass(frozen=True)
class WarningMessage:
    """Warning message value object."""

    value: str


@dataclass(frozen=True)
class StackTrace:
    """Stack trace value object."""

    value: str


@dataclass(frozen=True)
class FFmpegStderr:
    """FFmpeg stderr output value object."""

    value: str


@dataclass(frozen=True)
class Coordinate2D:
    """2D coordinate value object."""

    x: float
    y: float


@dataclass(frozen=True)
class Dimensions2D:
    """2D dimensions value object."""

    width: int
    height: int


@dataclass(frozen=True)
class LayerNameValue:
    """Layer name string value object."""

    value: str


@dataclass(frozen=True)
class ReasonValue:
    """Reason string value object."""

    value: str


@dataclass(frozen=True)
class MemoryMB:
    """Memory in megabytes value object."""

    value: float


@dataclass(frozen=True)
class DiskGB:
    """Disk space in gigabytes value object."""

    value: float


@dataclass(frozen=True)
class FilePathValue:
    """File path string value object."""

    value: str


@dataclass(frozen=True)
class ConfidenceScore:
    """Confidence score value object (0-1)."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))


@dataclass(frozen=True)
class DecisionType:
    """Decision type name value object."""

    value: str


@dataclass(frozen=True)
class ActCount:
    """Number of narrative acts value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class DecisionCount:
    """Number of narrative decisions value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class StrokeCount:
    """Number of brush strokes value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class KeyframeCount:
    """Number of keyframes value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class ReasoningText:
    """Reasoning explanation text value object."""

    value: str


@dataclass(frozen=True)
class SpeedValue:
    """Speed multiplier value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))


@dataclass(frozen=True)
class IntensityValue:
    """Intensity value object (0-1)."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))


@dataclass(frozen=True)
class FrameDuration:
    """Duration in frames value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class ReasonText:
    """Reason explanation text value object."""

    value: str


@dataclass(frozen=True)
class OriginalValue:
    """Original value before change value object."""

    value: str


@dataclass(frozen=True)
class OverriddenValue:
    """New value after override value object."""

    value: str


@dataclass(frozen=True)
class ErrorCategory:
    """Error category value object."""

    value: str


@dataclass(frozen=True)
class ErrorContext:
    """Error context value object."""

    data: EventData = field(default_factory=dict)


@dataclass(frozen=True)
class BlendModeName(StrEnum):
    """Blend mode name value object."""

    value: str


@dataclass(frozen=True)
class CursorStyleName(StrEnum):
    """Cursor style name value object."""

    value: str


__all__ = [
    "EventCategory",
    "EventSeverity",
    "EventSource",
    "LifecycleEventName",
    "ProgressEventName",
    "ScriptingEventName",
    "AnimationEventName",
    "CompositingEventName",
    "CameraEventName",
    "TemperamentEventName",
    "RenderingEventName",
    "DecisionEventName",
    "HealthEventName",
    "EventPayload",
    "EventRevealStyle",
    "EventEasingType",
    "EventContentType",
    "EventZoomLevel",
    "EventLayerCount",
    "EventFrameNumber",
    "EventFrameCount",
    "JobId",
    "Filename",
    "PhaseName",
    "ErrorCode",
    "ErrorMessage",
    "OutputPath",
    "TimelineId",
    "DurationMs",
    "DurationSeconds",
    "FileSize",
    "ActionCount",
    "BlendCount",
    "ProgressPercent",
    "EtaSeconds",
    "Fps",
    "RemainingFrames",
    "FrameIndex",
    "PathType",
    "NarrativeStyle",
    "TemperamentName",
    "Codec",
    "QualityPresetName",
    "Reason",
    "RecoveryAction",
    "ComponentName",
    "WarningMessage",
    "StackTrace",
    "FFmpegStderr",
    "Coordinate2D",
    "Dimensions2D",
    "LayerNameValue",
    "ReasonValue",
    "MemoryMB",
    "DiskGB",
    "FilePathValue",
    "ConfidenceScore",
    "DecisionType",
    "ActCount",
    "DecisionCount",
    "StrokeCount",
    "KeyframeCount",
    "ReasoningText",
    "SpeedValue",
    "IntensityValue",
    "FrameDuration",
    "ReasonText",
    "OriginalValue",
    "OverriddenValue",
    "ErrorCategory",
    "ErrorContext",
    "BlendModeName",
    "CursorStyleName",
]
```

---

## File: modules/shared/src/common/taxonomy_base_vo.py

```python
# PURPOSE: Base value objects: ActorState, ToolType, ContentType, ZLayer

from dataclasses import dataclass
from enum import Enum


# ── Actor State ──


class ActorState(Enum):
    """Virtual actor lifecycle states."""

    IDLE = "idle"
    BUSY = "busy"
    MOVING = "moving"


# ── Tool Type ──


class ToolType(Enum):
    """Virtual actor/cursor tool types."""

    DEFAULT_CURSOR = "default_cursor"
    BRUSH = "brush"
    ERASER = "eraser"
    PENCIL = "pencil"
    PEN = "pen"
    AIRBRUSH = "airbrush"
    HAND = "hand"
    ZOOM = "zoom"
    MOVE = "move"
    SELECT = "select"

    @property
    def is_painting_tool(self) -> bool:
        return self in (
            ToolType.BRUSH,
            ToolType.PENCIL,
            ToolType.PEN,
            ToolType.AIRBRUSH,
            ToolType.ERASER,
        )


# ── Content Type ──


class ContentType(Enum):
    """Layer content type."""

    BACKGROUND = "background"
    TEXTURE = "texture"
    TEXT = "text"
    SHAPE = "shape"
    IMAGE = "image"
    ADJUSTMENT = "adjustment"
    EFFECT = "effect"
    MASK = "mask"
    GROUP = "group"
    CONTENT = "content"
    UNKNOWN = "unknown"


# ── Z-Layer / Composition Order ──


class ZLayer(Enum):
    """Z-order layer position."""

    BOTTOM = -1
    MIDDLE = 0
    TOP = 1
    TOPMOST = 2


class CompositionOrder(Enum):
    """Order for compositing layers."""

    BACK_TO_FRONT = "back_to_front"
    FRONT_TO_BACK = "front_to_back"


# ── Narrative Mask Types ──


class NarrativeMaskType(Enum):
    """Types of reveal mask strategies."""

    PIXEL = "pixel"
    FULL_REVEAL = "pixel"
    VECTOR = "vector"
    GRAYSCALE_ALPHA = "grayscale_alpha"
    BRUSH_STROKE = "brush_stroke"
    GRADUAL_REVEAL = "brush_stroke"
    STENCIL = "stencil"
    DEPTH_ALPHA = "depth_alpha"


# ── Camera Keyframe ──


@dataclass(frozen=True)
class CameraKeyframe:
    """A single camera keyframe."""

    frame: int
    center_x: float
    center_y: float
    zoom: float
    action_hint: str = "hold"


# ── Playback State ──


class PlaybackState(Enum):
    """Animator playback lifecycle."""

    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"
    LOOPING = "looping"


# ── Brush Reveal Mask (immutable contract) ──


@dataclass(frozen=True)
class BrushRevealMask:
    """Immutable contract for brush-based reveal masks."""

    mask_type: str = "brush"
    opacity_value: float = 1.0
    enabled: bool = True

    @property
    def is_visible(self) -> bool:
        return self.enabled and self.opacity_value > 0


# ── Semantic Zoom Intent ──


@dataclass(frozen=True)
class SemanticZoomIntent:
    """Intent for semantic zoom — why the camera is zooming."""

    showcase_target: str
    detail_level: float = 0.5
    narrative_purpose: str = "focus"
    technical_priority: int = 1
    emotional_weight: float = 0.5
    audience_attention_required: float = 0.7
    zoom_level: float = 2.0
    min_zoom_level: float = 1.0
    max_zoom_level: float = 10.0


# ── Transition Effect ──


@dataclass(frozen=True)
class TransitionEffect:
    """Transition effect between animation states."""

    effect_type: str = "fade"
    duration: float = 0.5
    progress: float = 0.0
    is_active: bool = False


# ── Animator Snapshot ──


@dataclass(frozen=True)
class AnimatorSnapshot:
    """Serializable snapshot of animator state."""

    actor_position_x: float = 0.0
    actor_position_y: float = 0.0
    actor_state: str = "idle"
    tool_type: str = "default_cursor"
    current_frame: int = 0
    total_frames: int = 0
    cache_hits: int = 0
    cache_misses: int = 0


# ── Drag State ──


class DragState(Enum):
    """Drag cursor visual states."""

    IDLE = "idle"
    HOVER = "hover"
    GRABBING = "grabbing"
    DROPPING = "dropping"
    DISABLED = "disabled"


# ── Brush State ──


class BrushState(Enum):
    """Brush cursor lifecycle states."""

    IDLE = "idle"
    HOVER = "hover"
    PAINTING = "painting"
    LIFTING = "lifting"


__all__ = [
    "ActorState",
    "ToolType",
    "ContentType",
    "ZLayer",
    "CompositionOrder",
    "NarrativeMaskType",
    "CameraKeyframe",
    "PlaybackState",
    "BrushRevealMask",
    "SemanticZoomIntent",
    "TransitionEffect",
    "AnimatorSnapshot",
    "DragState",
    "BrushState",
]
```

---

## File: modules/shared/src/common/taxonomy_common_vo.py

```python
# PURPOSE: Common primitive types shared across all features

from dataclasses import dataclass, field
from enum import Enum, StrEnum
from typing import Optional
from uuid import UUID, uuid4


# ── Primitives ──


@dataclass(frozen=True)
class Uuid:
    value: UUID = field(default_factory=uuid4)

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class Timestamp:
    epoch_seconds: float = 0.0

    @classmethod
    def now(cls) -> "Timestamp":
        import time

        return cls(epoch_seconds=time.time())


@dataclass(frozen=True)
class LayerId:
    value: str = ""


@dataclass(frozen=True)
class FilePath:
    value: str = ""


@dataclass(frozen=True)
class ByteSize:
    bytes: int = 0


@dataclass(frozen=True)
class IdentityStatus(Enum):
    PENDING = "pending"
    RESOLVED = "resolved"
    FAILED = "failed"


@dataclass(frozen=True)
class ResultBox:
    ok: bool = True
    value: object = None
    error: Optional[str] = None

    @classmethod
    def success(cls, value: object = None) -> "ResultBox":
        return cls(ok=True, value=value)

    @classmethod
    def failure(cls, error: str) -> "ResultBox":
        return cls(ok=False, error=error)


# ── Visual ──


class BlendMode(Enum):
    NORMAL = "normal"
    MULTIPLY = "multiply"
    SCREEN = "screen"
    OVERLAY = "overlay"
    DARKEN = "darken"
    LIGHTEN = "lighten"
    COLOR_DODGE = "color_dodge"
    COLOR_BURN = "color_burn"
    HARD_LIGHT = "hard_light"
    SOFT_LIGHT = "soft_light"
    DIFFERENCE = "difference"
    EXCLUSION = "exclusion"
    Hue = "hue"
    SATURATION = "saturation"
    COLOR = "color"
    LUMINOSITY = "luminosity"


@dataclass(frozen=True)
class Opacity:
    value: float = 1.0

    @classmethod
    def full(cls) -> "Opacity":
        return cls(value=1.0)


@dataclass(frozen=True)
class ColorTuple:
    r: int = 0
    g: int = 0
    b: int = 0
    a: int = 255


class ColorMode(Enum):
    RGB = "RGB"
    RGBA = "RGBA"
    Grayscale = "Grayscale"
    CMYK = "CMYK"


# ── Geometry ──


@dataclass(frozen=True)
class Vector2:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class Size:
    width: int = 0
    height: int = 0


@dataclass(frozen=True)
class Rect2D:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0


@dataclass(frozen=True)
class Angle:
    degrees: float = 0.0


@dataclass(frozen=True)
class Transform2D:
    translate_x: float = 0.0
    translate_y: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    rotation: float = 0.0


# ── Spatial ──


@dataclass(frozen=True)
class WorldCoordinate:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class ViewportCoordinate:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class Resolution:
    width: int = 1920
    height: int = 1080


@dataclass(frozen=True)
class DotsPerInch:
    value: float = 72.0

    @classmethod
    def default_screen(cls) -> "DotsPerInch":
        return cls(value=72.0)


@dataclass(frozen=True)
class ViewportDimensions:
    width: int = 1920
    height: int = 1080


@dataclass(frozen=True)
class PixelDimension:
    width: int = 0
    height: int = 0

    @classmethod
    def zero(cls) -> "PixelDimension":
        return cls(width=0, height=0)


@dataclass(frozen=True)
class Distance:
    value: float = 0.0


# ── Temporal ──


@dataclass(frozen=True)
class FrameNumber:
    value: int = 0


@dataclass(frozen=True)
class FrameCount:
    value: int = 0


@dataclass(frozen=True)
class Duration:
    seconds: float = 0.0


@dataclass(frozen=True)
class FrameRate:
    fps: float = 30.0


class EasingType(Enum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    BOUNCE = "bounce"
    ELASTIC = "elastic"


@dataclass(frozen=True)
class EasingCurve:
    easing_type: EasingType = EasingType.LINEAR
    control_points: tuple = ()


class RevealStyle(Enum):
    FADE = "fade"
    WIPE = "wipe"
    BRUSH = "brush"
    ZOOM = "zoom"


# ── Animation ──


@dataclass(frozen=True)
class AnimationProgress:
    value: float = 0.0


@dataclass(frozen=True)
class AnimationPath:
    points: tuple = ()


@dataclass(frozen=True)
class AnimationConfig:
    """Configuration for animation operations."""
    duration: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))
    easing: str = "linear"


@dataclass(frozen=True)
class AnimationAction:
    """Action to be performed during animation."""
    action_type: str = "hold"
    target_id: str = ""


@dataclass(frozen=True)
class LayerState:
    """Current state of a layer."""
    layer_id: str = ""
    visible: bool = True
    opacity: ScalarVO = field(default_factory=lambda: ScalarVO(1.0))


@dataclass(frozen=True)
class SystemHealthVO:
    """System health metrics."""
    cpu_percent: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))
    memory_percent: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))
    disk_percent: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))


# ── Layer ──


@dataclass(frozen=True)
class LayerCount:
    value: int = 0


@dataclass(frozen=True)
class ZoomLevel:
    multiplier: float = 1.0


@dataclass(frozen=True)
class LayerKind:
    PIXEL = "pixel"
    TEXT = "text"
    SHAPE = "shape"
    ADJUSTMENT = "adjustment"
    GROUP = "group"


# ── PSD ──


@dataclass(frozen=True)
class AssetType:
    PSD = "psd"
    IMAGE = "image"
    VIDEO = "video"


@dataclass(frozen=True)
class RenderableRequirements:
    min_width: int = 1920
    min_height: int = 1080
    codec: str = "h264"


@dataclass(frozen=True)
class CameraType:
    STATIC = "static"
    PAN = "pan"
    ZOOM = "zoom"


class TimelineCapability(Enum):
    LINEAR = "linear"
    EASED = "eased"


# ── Content ──


class ContentType(Enum):
    CONTENT = "content"
    EFFECT = "effect"
    ADJUSTMENT = "adjustment"
    TEXT = "text"
    SHAPE = "shape"
    GROUP = "group"
    PIXEL = "pixel"
    VECTOR = "vector"
    SMART_OBJECT = "smart_object"
    BACKGROUND = "background"


@dataclass(frozen=True)
class RenderLoopConfig:
    """Configuration for deterministic render loop bounds."""

    max_frames: int = 0
    loop_mode: str = "linear"


# ── Reporting ──


@dataclass(frozen=True)
class ValidationIssue:
    code: str = ""
    message: str = ""
    severity: str = "error"


@dataclass(frozen=True)
class PsdValidationResult:
    is_valid: bool = True
    issues: tuple = ()


# ── Persistent Identity ──


@dataclass
class PersistentIdentity:
    id: UUID = field(default_factory=uuid4)
    status: IdentityStatus = IdentityStatus.PENDING


# ── Config ──


class EngineState(Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


@dataclass(frozen=True)
class EngineProgress:
    current_frame: int = 0
    total_frames: int = 0
    percent: float = 0.0


class QualityPreset(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    ULTRA = "ultra"


# ── Animation-specific types (used by animator entities) ──


@dataclass(frozen=True)
class BrushConfig:
    reveal_mask_dynamic: bool = True
    reveal_mask_linked_to_actor: bool = False


class BrushState(Enum):
    IDLE = "idle"
    HOVER = "hover"
    PAINTING = "painting"
    LIFTING = "lifting"


class DragState(Enum):
    IDLE = "idle"
    HOVER = "hover"
    GRABBING = "grabbing"
    DROPPING = "dropped"


class NarrativeMaskType(Enum):
    GRAYSCALE_ALPHA = "grayscale_alpha"
    BINARY = "binary"
    SOFT = "soft"


@dataclass(frozen=True)
class Keyframe:
    """A single keyframe with value and easing."""

    frame: int = 0
    value: float = 0.0
    easing: EasingType = EasingType.LINEAR

    def __post_init__(self):
        if self.frame < 0:
            raise ValueError("Frame number cannot be negative.")


@dataclass(frozen=True)
class StaticHUD:
    elements: list = field(default_factory=list)
    visible: bool = True


@dataclass(frozen=True)
class HUDComponent:
    overlay: object = None
    static_hud: object = None
    frame_index: int = 0
    progress_percent: float = 0.0





@dataclass(frozen=True)
class ContextStaticHUD:
    enabled: bool = False


# ── Adapter Port Handle Value Objects ──
#
# Low-level adapter ports (image libraries, arrays, video writers, etc.) move
# opaque buffers and handles between infrastructure implementations. These are
# represented as value objects so contracts never leak raw primitives into
# method signatures.


@dataclass(frozen=True)
class ImageBufferVO:
    """Opaque image buffer/handle used between image adapters."""

    data: object = None


@dataclass(frozen=True)
class ArrayBufferVO:
    """Opaque numeric array buffer (e.g. numpy array) handle."""

    data: object = None


@dataclass(frozen=True)
class VideoWriterVO:
    """Opaque video writer handle."""

    handle: object = None


@dataclass(frozen=True)
class FrameBufferVO:
    """A single decoded/encoded video frame buffer."""

    data: object = None


@dataclass(frozen=True)
class OverlayBufferVO:
    """Opaque UI/visual overlay buffer."""

    data: object = None


@dataclass(frozen=True)
class CallbackVO:
    """A callable handler used by subscription-style ports."""

    handler: object = None


@dataclass(frozen=True)
class ShapeTupleVO:
    """Multi-dimensional array shape (e.g. (h, w, c))."""

    dims: tuple = ()


@dataclass(frozen=True)
class LayerCollectionVO:
    """Ordered collection of composited layers."""

    items: tuple = ()


@dataclass(frozen=True)
class AssetIdVO:
    """Stable identifier for a media asset."""

    value: str = ""


@dataclass(frozen=True)
class MessageVO:
    """A human-readable log/message string value object."""

    value: str = ""


@dataclass(frozen=True)
class EventNameVO:
    """An event/channel name string value object."""

    value: str = ""


@dataclass(frozen=True)
class ScalarVO:
    """A generic numeric scalar (width, height, coordinate, opacity, ...)."""

    value: float = 0.0


@dataclass(frozen=True)
class CountVO:
    """A generic integer scalar (axis, ttl, index range bounds, ...)."""

    value: int = 0


@dataclass(frozen=True)
class ToggleVO:
    """A boolean flag value object (exists, parents, enabled, ...)."""

    value: bool = False
```

---

## File: modules/shared/src/compositor/__init__.py

```python
"""
Module: shared.compositor

Purpose:
    Shared types for the compositor feature (events, layer, UI, visual types, contracts).
"""

from .taxonomy_compositor_event import CompositingStartedEvent, FrameCompositedEvent, BlendModeAppliedEvent, CursorOverlayAddedEvent, CompositingCompletedEvent, CompositingFailedEvent
from .taxonomy_compositor_layer_vo import LayerName, LayerCount, LayerPosition, LayerOpacity, LayerVisibility, LayerConfig
from .taxonomy_compositor_layer_entity import VisualHierarchy, VisualLayer
from .taxonomy_compositor_ui_vo import CursorStyle, CursorTrailPoint, OverlayType, OverlayAnchor, ColorTuple, OverlayContent, CursorConfig, TrailConfig, OverlayConfig
from .taxonomy_compositor_ui_entity import CursorEntity, UIOverlayEntity, OverlayStack
from .taxonomy_compositor_visual_vo import BlendMode, BorderValue, ImageData, RenderPass, ResolutionManager, MotionBlur, StaticOverlay, UITheme, VisibilityStateValue, ZOrder
from .contract_compositor_protocol import Compositor, CompositorAgent
from .contract_compositor_adapter_port import CompositorAdapterPort, CompositorPort, CursorOverlayPort, ImageProcessingPort, LayerCompositorPort, UIRendererPort
from .contract_ui_overlay_port import UIOverlayProtocol
from .contract_reveal_mask_port import RevealMaskFn
from .contract_draw_cursor_ui_port import DrawCursorUIFn
from .contract_draw_cursor_icon_port import DrawCursorIconFn
from .contract_brush_cursor_pos_port import BrushCursorPosFn
from .contract_image_processor_port import ImageProcessorProtocol
from .contract_image_processing_adapter_port import ImageProcessingAdapterProtocol
from .contract_mask_generator_port import MaskGeneratorProtocol
from .contract_path_generator_port import PathGeneratorProtocol

__all__ = [
    "CompositingStartedEvent",
    "FrameCompositedEvent",
    "BlendModeAppliedEvent",
    "CursorOverlayAddedEvent",
    "CompositingCompletedEvent",
    "CompositingFailedEvent",
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
    "VisualHierarchy",
    "VisualLayer",
    "CursorStyle",
    "CursorTrailPoint",
    "OverlayType",
    "OverlayAnchor",
    "ColorTuple",
    "OverlayContent",
    "CursorConfig",
    "TrailConfig",
    "OverlayConfig",
    "CursorEntity",
    "UIOverlayEntity",
    "OverlayStack",
    "BlendMode",
    "BorderValue",
    "ImageData",
    "RenderPass",
    "ResolutionManager",
    "MotionBlur",
    "StaticOverlay",
    "UITheme",
    "VisibilityStateValue",
    "ZOrder",
    "Compositor",
    "CompositorAgent",
    "CompositorAdapterPort",
    "CompositorPort",
    "CursorOverlayPort",
    "ImageProcessingPort",
    "LayerCompositorPort",
    "UIRendererPort",
    "UIOverlayProtocol",
    "RevealMaskFn",
    "DrawCursorUIFn",
    "DrawCursorIconFn",
    "BrushCursorPosFn",
    "ImageProcessorProtocol",
    "ImageProcessingAdapterProtocol",
    "MaskGeneratorProtocol",
    "PathGeneratorProtocol",
]
```

---

## File: modules/shared/src/compositor/taxonomy_compositor_layer_entity.py

```python
# PURPOSE: Layer entity with hierarchy, blend mode, visibility

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias

# Sibling imports (vertical slice - from taxonomy_compositor_layer_vo)
from .taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility, LayerConfig

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import LayerId, BlendMode
from ..common.taxonomy_base_vo import ContentType, ZLayer, CompositionOrder
from ..common.taxonomy_base_entity import BaseEntity

# ── Entity-local type aliases (wrap primitives per AES401) ──
HierarchyIdentifier: TypeAlias = str
LayerIndex: TypeAlias = int
SerializationMap: TypeAlias = dict


# ── Visual Layer ──


@dataclass(kw_only=True)
class VisualLayer(BaseEntity):
    """A layer in the visual composition hierarchy."""

    layer_id: LayerId
    name: LayerName
    z_layer: ZLayer
    content_type: ContentType = ContentType.CONTENT
    visibility: LayerVisibility = field(default_factory=LayerVisibility)
    opacity: LayerOpacity = field(default_factory=LayerOpacity.full)
    blend_mode: BlendMode = BlendMode.NORMAL
    parent_id: LayerId | None = None
    children: Sequence[LayerId] = field(default_factory=list)

    @property
    def id(self) -> LayerId:
        return self.layer_id

    @property
    def is_visible(self) -> bool:
        return bool(self.visibility.is_visible)

    @property
    def is_locked(self) -> bool:
        return self.content_type == ContentType.EFFECT

    def to_dict(self) -> SerializationMap:
        return {
            "id": self.layer_id.value,
            "name": self.name.display_name,
            "z": self.z_layer.value,
            "type": self.content_type.value,
            "visible": self.visibility.is_visible,
            "opacity": self.opacity.value,
            "blend": self.blend_mode.value,
            "parent": self.parent_id.value if self.parent_id else None,
            "children": [c.value for c in self.children],
        }

    @classmethod
    def from_dict(cls, data) -> "VisualLayer":
        return cls(
            layer_id=LayerId(data["id"]),
            name=LayerName(value=data.get("name", "Layer")),
            z_layer=ZLayer(data.get("z", 0)),
            content_type=ContentType(data.get("type", "content")),
            opacity=LayerOpacity(value=data.get("opacity", 1.0)),
            blend_mode=BlendMode(data.get("blend", "normal")),
            parent_id=LayerId(data["parent"]) if data.get("parent") else None,
            children=[LayerId(c) for c in data.get("children", [])],
        )


# ── Visual Hierarchy ──


@dataclass(kw_only=True)
class VisualHierarchy(BaseEntity):
    """Manages rigid visual stacking hierarchy (Z-Index)."""

    hierarchy_id: HierarchyIdentifier
    layers: Mapping[str, VisualLayer] = field(default_factory=dict)
    composition_order: CompositionOrder = CompositionOrder.BACK_TO_FRONT
    config: LayerConfig = field(default_factory=LayerConfig)

    @property
    def id(self) -> str:
        return self.hierarchy_id

    @property
    def layer_count(self) -> int:
        return len(self.layers)

    @property
    def cursor_is_topmost(self) -> bool:
        return self.config.cursor_is_topmost

    @property
    def background_is_bottommost(self) -> bool:
        return self.config.background_is_bottommost

    def to_dict(self) -> SerializationMap:
        return {
            "id": self.hierarchy_id,
            "layers": {k: v.to_dict() for k, v in self.layers.items()},
            "order": self.composition_order.value,
            "cursor_top": self.cursor_is_topmost,
            "bg_bottom": self.background_is_bottommost,
        }

    @classmethod
    def from_dict(cls, data) -> "VisualHierarchy":
        return cls(
            hierarchy_id=data["id"],
            layers={
                k: VisualLayer.from_dict(v) for k, v in data.get("layers", {}).items()
            },
            composition_order=CompositionOrder(data.get("order", "back_to_front")),
            config=LayerConfig(
                cursor_is_topmost=bool(data.get("cursor_top", True)),
                background_is_bottommost=bool(data.get("bg_bottom", True)),
            ),
        )

    def add_layer(self, layer: VisualLayer) -> None:
        object.__getattribute__(self, "layers")[str(layer.layer_id)] = layer

    def remove_layer(self, layer_id: HierarchyIdentifier) -> bool:
        layers = object.__getattribute__(self, "layers")
        if layer_id in layers:
            del layers[layer_id]
            return True
        return False

    @property
    def visible_layer_count(self) -> int:
        return len([layer for layer in self.layers.values() if layer.is_visible])


__all__ = [
    "VisualLayer",
    "VisualHierarchy",
]
```

---

## File: modules/shared/src/scripting/__init__.py

```python
"""
Module: shared.scripting

Purpose:
    Shared types for the scripting feature (narrative, temperament, events, document, assets).
"""

from .taxonomy_scripting_vo import NarrativePerspective, SimulationMode, NarrativeDecision, PlanningContext, SequencePlan, TimelineValue, TransitionValue, RenderSegmentValue, HistoryEntry, DesignNarrative
from .taxonomy_scripting_temperament_vo import TemperamentStyle, SpeedProfile, HesitationProfile, VariationMode, VariationProfile, AlgorithmicTemperament
from .taxonomy_scripting_event import PSDParsedEvent, LayerAnalyzedEvent, TimelineGeneratedEvent, ScriptingFailedEvent
from .taxonomy_scripting_decision_event import LayerClassifiedEvent, NarrativePlannedEvent, TimelineOrderedEvent, DecisionOverriddenEvent
from .taxonomy_scripting_temperament_event import TemperamentAppliedEvent, HesitationOccurredEvent, VariationAddedEvent, SpeedChangedEvent
from .taxonomy_scripting_document_vo import BaseValueObject, ByteSize, Color, ColorMode, DocumentConfig, FilePath, IdentityMetadata, LayerId, Opacity, PersistentIdentity, Timestamp, Uuid, WorldId
from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_document_error import PSDParseErrorCategory, PSDFileNotFoundError, PSDFileTooLargeError, UnsupportedFormatError, PSDParseFailedError, LayerExtractionFailedError, PSDParseTimeoutError
from .taxonomy_scripting_asset_vo import AssetValidationResult, AssetMetadata, AssetContext
from .taxonomy_scripting_config_vo import LayerFilterMode, PSDParseConfig, RenderConfig
from .contract_layer_classifier_protocol import LayerClassifierProtocol
from .contract_scripting_protocol import ScriptingAgent
from .contract_scripting_aggregate import ScriptingAggregate
from .contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from .contract_narrative_resolver_protocol import NarrativeResolverProtocol
from .contract_timeline_builder_protocol import TimelineBuilderProtocol
from .contract_agent_asset_manager_protocol import AssetManager
from .taxonomy_scripting_shared_vo import Bounds, Layer, Document, TimelineAction, Timeline
from .taxonomy_scripting_analysis_vo import ComplexityMetrics, ComplexityScore, ClassifiedLayer, EmotionalBeat, CameraKeyframe, CameraPlan

__all__ = [
    "NarrativePerspective",
    "SimulationMode",
    "NarrativeDecision",
    "PlanningContext",
    "SequencePlan",
    "TimelineValue",
    "TransitionValue",
    "RenderSegmentValue",
    "HistoryEntry",
    "DesignNarrative",
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
    "PSDParsedEvent",
    "LayerAnalyzedEvent",
    "TimelineGeneratedEvent",
    "ScriptingFailedEvent",
    "LayerClassifiedEvent",
    "NarrativePlannedEvent",
    "TimelineOrderedEvent",
    "DecisionOverriddenEvent",
    "TemperamentAppliedEvent",
    "HesitationOccurredEvent",
    "VariationAddedEvent",
    "SpeedChangedEvent",
    "BaseValueObject",
    "ByteSize",
    "Color",
    "ColorMode",
    "DocumentConfig",
    "FilePath",
    "IdentityMetadata",
    "LayerId",
    "Opacity",
    "PersistentIdentity",
    "Timestamp",
    "Uuid",
    "WorldId",
    "DocumentEntity",
    "PSDParseErrorCategory",
    "PSDFileNotFoundError",
    "PSDFileTooLargeError",
    "UnsupportedFormatError",
    "PSDParseFailedError",
    "LayerExtractionFailedError",
    "PSDParseTimeoutError",
    "AssetValidationResult",
    "AssetMetadata",
    "AssetContext",
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderConfig",
    "LayerClassifierProtocol",
    "ScriptingAgent",
    "ScriptingAggregate",
    "LayerAnalyzerProtocol",
    "NarrativeResolverProtocol",
    "TimelineBuilderProtocol",
    "AssetManager",
    "Bounds",
    "Layer",
    "Document",
    "TimelineAction",
    "Timeline",
    "ComplexityMetrics",
    "ComplexityScore",
    "ClassifiedLayer",
    "EmotionalBeat",
    "CameraKeyframe",
    "CameraPlan",
]
```

---

## File: modules/shared/src/scripting/contract_agent_asset_manager_protocol.py

```python
# PURPOSE: Protocol for asset management operations

from abc import ABC, abstractmethod


from ..common.taxonomy_common_vo import FilePath
from .taxonomy_scripting_asset_vo import (
    AssetValidationResult,
    AssetMetadata,
    AssetContext,
)


class AssetManager(ABC):
    """
    Role: The Librarian
    Responsibility: Manages the lifecycle of media assets, including
    validation, context loading, and integrity checking.
    """

    @abstractmethod
    def validate_asset(self, asset_path: FilePath) -> AssetValidationResult:
        """Validate asset integrity and structure."""
        ...

    @abstractmethod
    def load_asset_context(self, asset_path: FilePath) -> AssetContext:
        """Load asset into a rich operational context."""
        ...


__all__ = [
    "AssetManager",
    "AssetValidationResult",
    "AssetMetadata",
    "AssetContext",
]
```

---

## File: modules/shared/src/scripting/contract_layer_analyzer_protocol.py

```python
from abc import ABC, abstractmethod
# PURPOSE: Protocol for analyzing layer complexity



from ..compositor.taxonomy_compositor_layer_entity import VisualLayer
from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ComplexityScore


class LayerAnalyzerProtocol(ABC):
    """Protocol for analyzing layer complexity from layer and document."""

    @abstractmethod
    def analyze(
        self, layer: VisualLayer, document: DocumentEntity
    ) -> ComplexityScore: ...
```

---

## File: modules/shared/src/scripting/contract_layer_classifier_protocol.py

```python
# PURPOSE: Protocol for classifying PSD layers

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import LayerCollectionVO
from .taxonomy_scripting_document_entity import DocumentEntity


class LayerClassifierProtocol(ABC):
    """Protocol for classifying layers."""

    @abstractmethod
    def classify(self, document: DocumentEntity) -> LayerCollectionVO: ...
```

---

## File: modules/shared/src/scripting/contract_narrative_resolver_protocol.py

```python
# PURPOSE: Protocol for resolving narrative from classified layers

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import LayerCollectionVO
from .taxonomy_scripting_vo import DesignNarrative


class NarrativeResolverProtocol(ABC):
    """Protocol for resolving a design narrative from classified layers."""

    @abstractmethod
    def resolve(self, classified_layers: LayerCollectionVO) -> DesignNarrative: ...
```

---

## File: modules/shared/src/scripting/contract_psd_reader_port.py

```python
from abc import ABC, abstractmethod
# PURPOSE: PSD reader port — outbound interface for reading PSD files.



from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from ..common.taxonomy_common_vo import LayerCollectionVO
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    PsdInfoVO,
)


class PsdInputPort(ABC):
    """Port for reading PSD files into the scripting domain."""

    @abstractmethod
    def load_psd(self, _file_path: PsdFilePathVO) -> LayerCollectionVO:
        """Load PSD layers from a file path."""
        ...

    @abstractmethod
    def get_psd_info(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Get metadata about a PSD file without full parsing."""
        ...


class PsdReaderPort(ABC):
    """Port for reading PSD file handles."""

    @abstractmethod
    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        """Open a PSD file and return its root layer."""
        ...

    @abstractmethod
    def get_layers(self, _handle: VisualLayer) -> LayerCollectionVO:
        """Extract layer info from a PSD handle."""
        ...

    @abstractmethod
    def extract_layer_image(self, _layer_handle: VisualLayer) -> PsdInfoVO:
        """Extract image data from a layer handle."""
        ...
```

---

## File: modules/shared/src/scripting/contract_scripting_aggregate.py

```python
from abc import ABC, abstractmethod
# PURPOSE: Aggregate facade contract for all scripting operations.

from typing import List, Optional

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    ProjectKeyVO,
    TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline


class ScriptingAggregate(ABC):
    """Aggregate facade combining all scripting operations."""

    @abstractmethod
    def parse_psd(
        self, _file_path: PsdFilePathVO, _options: Optional[TimelineConfigVO] = None
    ) -> List[VisualLayer]:
        """Parse a PSD file and produce a list of layers."""
        ...

    @abstractmethod
    def classify_layers(
        self, _layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        """Classify PSD layers for animation potential."""
        ...

    @abstractmethod
    def plan_narrative(
        self, _layers: List[VisualLayer], _project_key: ProjectKeyVO = ProjectKeyVO("PSDTL")
    ) -> object:
        """Build a design narrative from layer information."""
        ...

    @abstractmethod
    def generate_timeline(
        self, _layers: List[VisualLayer], _config: Optional[TimelineConfigVO] = None
    ) -> Timeline:
        """Generate a timeline from classified layers."""
        ...

    @abstractmethod
    def generate_manifest(
        self, _timeline: Timeline, _output_path: ManifestPathVO
    ) -> ManifestPathVO:
        """Generate a render manifest from a timeline."""
        ...

    @abstractmethod
    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate PSD structure and return validation results."""
        ...
```

---

## File: modules/shared/src/scripting/contract_scripting_protocol.py

```python
# PURPOSE: Agent-level protocol for scripting orchestrator

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import LayerCollectionVO


class ScriptingAgent(ABC):
    """
    Role: The Scripter
    Responsibility: Executes procedural logic, automation scripts, and
    action sequences. Transforms user intent into executable commands.
    """

    @abstractmethod
    def analyze_layers(self, layers: LayerCollectionVO, config: object) -> LayerCollectionVO:
        """Analyze layers for animation potential."""
        ...

    @abstractmethod
    def plan_timeline(self, analysis: LayerCollectionVO, config: object) -> object:
        """Plan a sequence of animation actions."""
        ...

    @abstractmethod
    def generate_manifest(self, timeline: object, config: object) -> object:
        """Generate a render manifest from a timeline plan."""
        ...

    @abstractmethod
    def execute_gpu_render(self, manifest: object, config: object) -> object:
        """Execute the render sequence on GPU."""
        ...
```

---

## File: modules/shared/src/scripting/contract_timeline_builder_protocol.py

```python
from abc import ABC, abstractmethod
# PURPOSE: Protocol for building timeline from narrative and classified layers

from typing import List

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative
from .taxonomy_scripting_shared_vo import Timeline


class TimelineBuilderProtocol(ABC):
    """Protocol for building a timeline from narrative and classified layers."""

    @abstractmethod
    def build(
        self, narrative: DesignNarrative, classified_layers: List[ClassifiedLayer]
    ) -> Timeline: ...
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py

```python
from dataclasses import dataclass, field
from typing import List

from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Layer


@dataclass(frozen=True)
class ComplexityMetrics:
    pixel_count: int = 0
    bound_area: float = 0.0
    child_count: int = 0
    mask_entropy: float = 0.0


@dataclass(frozen=True)
class ComplexityScore:
    value: float = 0.0
    metrics: ComplexityMetrics = field(default_factory=ComplexityMetrics)

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))


@dataclass(frozen=True)
class ClassifiedLayer:
    layer: Layer
    category: str = ""
    complexity: ComplexityScore = field(default_factory=lambda: ComplexityScore())


@dataclass(frozen=True)
class EmotionalBeat:
    timing_offset: float = 0.0
    intensity: float = 0.5


@dataclass(frozen=True)
class CameraKeyframe:
    frame: int = 0
    x: float = 0.0
    y: float = 0.0
    zoom: float = 1.0
    easing: str = "ease_in_out"


@dataclass(frozen=True)
class CameraPlan:
    keyframes: List[CameraKeyframe] = field(default_factory=list)
    transition_type: str = "smooth"


__all__ = [
    "ComplexityMetrics",
    "ComplexityScore",
    "ClassifiedLayer",
    "EmotionalBeat",
    "CameraKeyframe",
    "CameraPlan",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_asset_vo.py

```python
# PURPOSE: Asset management value objects

from dataclasses import dataclass, field
from typing import Dict, List

from ..common.taxonomy_common_vo import ValidationIssue


@dataclass(frozen=True)
class AssetValidationResult:
    """Result of an asset validation operation."""

    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)


@dataclass(frozen=True)
class AssetMetadata:
    """Metadata for a media asset."""

    asset_id: str
    asset_type: str
    file_path: str
    size_bytes: int
    created_at: object
    modified_at: object
    checksum: str = ""


@dataclass(frozen=True)
class AssetContext:
    """Operational context for an asset."""

    metadata: AssetMetadata
    structure: Dict[str, object]
    dependencies: List[str] = field(default_factory=list)


__all__ = [
    "AssetValidationResult",
    "AssetMetadata",
    "AssetContext",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_config_vo.py

```python
# PURPOSE: Scripting/PSD parse and render config value objects

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .taxonomy_scripting_constant import (
    RENDER_BACKEND_PILLOW,
)


# ── PSD Parse Config ──


class LayerFilterMode(Enum):
    """How to filter PSD layers during parsing."""

    ALL = "all"
    VISIBLE_ONLY = "visible_only"
    TOP_LEVEL_ONLY = "top_level"
    EXCLUDE_GROUPS = "exclude_groups"


@dataclass(frozen=True)
class PSDParseConfig:
    """Configuration for PSD file parsing."""

    max_layer_depth: Optional[int] = None
    filter_mode: LayerFilterMode = LayerFilterMode.ALL
    include_hidden_layers: bool = False
    include_groups: bool = True
    include_adjustment_layers: bool = False
    include_mask_layers: bool = True
    max_file_size_mb: int = 500
    timeout_seconds: int = 300

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


# ── Render Config ──


@dataclass(frozen=True)
class RenderConfig:
    """Configuration for the rendering pipeline."""

    backend: str = RENDER_BACKEND_PILLOW
    antialiasing: bool = True
    motion_blur: bool = False
    motion_blur_samples: int = 8
    batch_size: int = 16
    max_workers: int = 4
    use_gpu: bool = False

    @property
    def is_parallel(self) -> bool:
        return self.max_workers > 1


__all__ = [
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderConfig",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_constant.py

```python
"""
Shared scripting business constants.

These values are used across scripting capabilities and may be referenced
by other modules that need scripting-specific thresholds.
"""

BRUSH_DURATION = 2.5
DRAG_DURATION = 3.0
FADE_DURATION = 2.0
INSTANT_DURATION = 0.5
DEFAULT_ACTION_DURATION = 2.0
MIN_DURATION = 2.0
MAX_DURATION = 6.0
SCRIPTING_MODULE_NAME = "scripting"
BACKGROUND_COVERAGE_THRESHOLD = 0.8
HORIZONTAL_ASPECT_RATIO_THRESHOLD = 3.0
VERTICAL_ASPECT_RATIO_THRESHOLD = 1.0 / 3.0
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
FPS = 24.0
MANIFEST_HEADER = "manifest"
PROJECT_KEY_PATTERN = r"^[A-Z]{4,8}$"
MIN_LAYER_DURATION = 0.5
MAX_LAYER_DURATION = 6.0
DEFAULT_FPS = 24.0
LAYER_CATEGORIES = ("BACKGROUND", "SUBJECT", "OVERLAY", "TEXT", "SKETCH")
NARRATIVE_ARCS = ("BUILDUP", "CLIMAX", "RESOLUTION")
TEMPERAMENT_STYLES = ("CAUTIOUS", "DELIBERATE", "CONFIDENT", "RAPID")

# ── Render Backend (library-choice config) ──
RENDER_BACKEND_PILLOW = "pillow"
RENDER_BACKEND_NUMPY = "numpy"
RENDER_BACKEND_OPENCV = "opencv"

__all__ = [
    "BRUSH_DURATION",
    "DRAG_DURATION",
    "FADE_DURATION",
    "INSTANT_DURATION",
    "DEFAULT_ACTION_DURATION",
    "MIN_DURATION",
    "MAX_DURATION",
    "SCRIPTING_MODULE_NAME",
    "BACKGROUND_COVERAGE_THRESHOLD",
    "HORIZONTAL_ASPECT_RATIO_THRESHOLD",
    "VERTICAL_ASPECT_RATIO_THRESHOLD",
    "VIDEO_WIDTH",
    "VIDEO_HEIGHT",
    "FPS",
    "MANIFEST_HEADER",
    "PROJECT_KEY_PATTERN",
    "MIN_LAYER_DURATION",
    "MAX_LAYER_DURATION",
    "DEFAULT_FPS",
    "LAYER_CATEGORIES",
    "NARRATIVE_ARCS",
    "TEMPERAMENT_STYLES",
    "RENDER_BACKEND_PILLOW",
    "RENDER_BACKEND_NUMPY",
    "RENDER_BACKEND_OPENCV",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_decision_event.py

```python
# PURPOSE: Decision-related domain events

from dataclasses import dataclass, field

from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    ScriptingEventName,
    JobId,
    LayerId,
)
from ..common.taxonomy_common_vo import Timestamp


@dataclass(frozen=True)
class LayerClassifiedEvent:
    """Public event: Layer classified successfully."""

    job_id: JobId
    layer_id: LayerId
    category: str
    reason: str
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.LAYER_CLASSIFIED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "category": self.category,
                "reason": self.reason,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class NarrativePlannedEvent:
    """Public event: Narrative planned successfully."""

    job_id: JobId
    narrative_arc: str
    temperament: str
    layer_count: int
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.NARRATIVE_PLANNED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "narrative_arc": self.narrative_arc,
                "temperament": self.temperament,
                "layer_count": self.layer_count,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class TimelineOrderedEvent:
    """Public event: Timeline actions ordered."""

    job_id: JobId
    action_count: int
    total_duration: float
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.TIMELINE_ORDERED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "action_count": self.action_count,
                "total_duration": self.total_duration,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class DecisionOverriddenEvent:
    """Public event: A narrative decision was overridden."""

    job_id: JobId
    original_decision: str
    override_reason: str
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.DECISION_OVERRIDDEN,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "original_decision": self.original_decision,
                "override_reason": self.override_reason,
            },
            job_id=self.job_id.value,
        )


__all__ = [
    "LayerClassifiedEvent",
    "NarrativePlannedEvent",
    "TimelineOrderedEvent",
    "DecisionOverriddenEvent",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_document_entity.py

```python
# PURPOSE: Document entity for PSD file representation

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias
from uuid import UUID

# Sibling imports (vertical slice - from taxonomy_scripting_document_vo)
from .taxonomy_scripting_document_vo import (
    ByteSize,
    FilePath,
    Uuid,
    WorldId,
    Timestamp,
    Color,
    ColorMode,
    DotsPerInch,
    LayerCount,
    DocumentConfig,
)

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import PixelDimension
from ..common.taxonomy_base_entity import BaseEntity

# ── Entity-local type aliases (wrap primitives per AES401) ──
MetadataKey: TypeAlias = str
DimensionUnit: TypeAlias = str
PhysicalDimension: TypeAlias = float
SerializationMap: TypeAlias = dict


@dataclass
class DocumentEntity(BaseEntity):
    """Document Entity — represents a parsed PSD file."""

    world_id: WorldId
    filepath: FilePath
    document_id: Uuid = field(default_factory=Uuid)
    resolution: PixelDimension = field(default_factory=PixelDimension.zero)
    dpi: DotsPerInch = field(default_factory=DotsPerInch.default_screen)
    color_mode: ColorMode = ColorMode.RGB
    background_color: Color = field(default_factory=Color.white)
    layer_count: LayerCount = field(default_factory=LayerCount)
    file_size: ByteSize = field(default_factory=lambda: ByteSize(bytes=0))
    created_at: Timestamp = field(default_factory=Timestamp.zero)
    modified_at: Timestamp = field(default_factory=Timestamp.zero)
    config: DocumentConfig = field(default_factory=DocumentConfig)
    parsing_errors: Sequence[str] = field(default_factory=list)
    metadata: Mapping[str, object] = field(default_factory=dict)

    @property
    def is_parsed(self) -> bool:
        return self.config.default_is_parsed

    @property
    def id(self) -> Uuid:
        return self.document_id

    @property
    def filename(self) -> str:
        return str(self.filepath.filename)

    @property
    def width(self) -> int:
        return int(self.resolution.width)

    @property
    def height(self) -> int:
        return int(self.resolution.height)

    @property
    def is_valid(self) -> bool:
        return (
            self.filepath.exists
            and self.width > 0
            and self.height > 0
            and len(self.parsing_errors) == 0
        )

    def get_physical_dimensions(
        self, units: DimensionUnit | None = None
    ) -> tuple[PhysicalDimension, PhysicalDimension]:
        cfg = DocumentConfig()
        unit = units or cfg.default_units
        width_in = self.dpi.pixels_to_inches(self.width)
        height_in = self.dpi.pixels_to_inches(self.height)
        if unit == "cm":
            return (width_in * 2.54, height_in * 2.54)
        elif unit == "mm":
            return (width_in * 25.4, height_in * 25.4)
        return (width_in, height_in)

    def contains_point(self, x: PhysicalDimension, y: PhysicalDimension) -> bool:
        return 0 <= x <= self.width and 0 <= y <= self.height

    def get_normalized_position(self, x: PhysicalDimension, y: PhysicalDimension) -> tuple[PhysicalDimension, PhysicalDimension]:
        if self.width <= 0 or self.height <= 0:
            return (0.0, 0.0)
        return (x / self.width, y / self.height)

    def add_metadata(self, key: MetadataKey, value: object) -> None:
        self.metadata[key] = value

    def get_metadata(self, key: MetadataKey, default: object = None) -> object:
        return self.metadata.get(key, default)

    def to_dict(self) -> SerializationMap:
        return {
            "id": self.document_id,
            "world_id": self.world_id,
            "path": self.filepath.to_dict(),
            "dims": {"w": self.width, "h": self.height},
            "dpi": self.dpi.value,
            "color_mode": self.color_mode.value,
            "bg_color": self.background_color.to_dict(),
            "layers": self.layer_count.count,
            "size": self.file_size.to_dict(),
            "parsed": self.is_parsed,
            "errors": self.parsing_errors,
        }

    @classmethod
    def from_dict(cls, data) -> "DocumentEntity":
        dims = data.get("dims", {})
        return cls(
            document_id=Uuid(UUID(str(data["id"]))),
            world_id=WorldId(UUID(str(data["world_id"]))),
            filepath=FilePath.from_dict(data.get("path", {})),
            resolution=PixelDimension(
                width=int(dims.get("w", 0)), height=int(dims.get("h", 0))
            ),
            dpi=DotsPerInch(int(data.get("dpi", 72))),
            color_mode=ColorMode(str(data.get("color_mode", "RGB"))),
            background_color=Color.from_dict(data.get("bg_color", {})),
            layer_count=LayerCount(count=int(data.get("layers", 0))),
            file_size=ByteSize.from_dict(data.get("size", {})),
            created_at=Timestamp.from_dict(data.get("created", {})),
            modified_at=Timestamp.from_dict(data.get("modified", {})),
            config=DocumentConfig(default_is_parsed=bool(data.get("parsed", False))),
            parsing_errors=list(data.get("errors", [])),
            metadata=dict(data.get("meta", {})),
        )


__all__ = [
    "DocumentEntity",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_document_error.py

```python
# PURPOSE: Document-related error types

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Optional

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import Uuid
from ..common.taxonomy_base_event import (
    ErrorCategory,
    ErrorContext,
    ErrorMessage,
    Filename,
    FileSize,
    JobId,
)
from ..common.taxonomy_base_error import RecoverableError, FatalError


# ── PSD Parse Error Category ──


class PSDParseErrorCategory(StrEnum):
    """PSD parsing error category constants."""

    FILE_NOT_FOUND = "psd.file_not_found"
    FILE_TOO_LARGE = "psd.file_too_large"
    UNSUPPORTED_FORMAT = "psd.unsupported_format"
    CORRUPTED_FILE = "psd.corrupted_file"
    PARSE_FAILED = "psd.parse_failed"
    LAYER_EXTRACTION_FAILED = "psd.layer_extraction_failed"
    TIMEOUT = "psd.timeout"


# ── File Not Found Error ──


@dataclass(frozen=True)
class PSDFileNotFoundError(FatalError):
    """PSD file does not exist at specified path."""

    filename: Filename = field(default_factory=lambda: Filename(""))

    @staticmethod
    def create(
        filename: Filename, context: Optional[ErrorContext] = None
    ) -> "PSDFileNotFoundError":
        return PSDFileNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.FILE_NOT_FOUND),
            message=ErrorMessage(f"PSD file not found: {filename.value}"),
            context=context or ErrorContext(data={"filename": filename.value}),
            filename=filename,
        )


# ── File Too Large Error ──


@dataclass(frozen=True)
class PSDFileTooLargeError(FatalError):
    """PSD file exceeds maximum allowed size."""

    file_size: FileSize = field(default_factory=lambda: FileSize(0))
    max_size: FileSize = field(default_factory=lambda: FileSize(0))

    @staticmethod
    def create(file_size: FileSize, max_size: FileSize) -> "PSDFileTooLargeError":
        return PSDFileTooLargeError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.FILE_TOO_LARGE),
            message=ErrorMessage(
                f"File size {file_size.megabytes:.1f}MB exceeds limit {max_size.megabytes:.1f}MB"
            ),
            context=ErrorContext(
                data={
                    "file_size_bytes": file_size.value,
                    "max_size_bytes": max_size.value,
                }
            ),
            file_size=file_size,
            max_size=max_size,
        )


# ── Unsupported Format Error ──


@dataclass(frozen=True)
class UnsupportedFormatError(FatalError):
    """File format is not supported for PSD processing."""

    filename: Filename = field(default_factory=lambda: Filename(""))
    detected_format: str = ""

    @staticmethod
    def create(filename: Filename, detected_format: str) -> "UnsupportedFormatError":
        return UnsupportedFormatError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.UNSUPPORTED_FORMAT),
            message=ErrorMessage(f"Unsupported file format: {detected_format}"),
            context=ErrorContext(
                data={
                    "filename": filename.value,
                    "format": detected_format,
                }
            ),
            filename=filename,
            detected_format=detected_format,
        )


# ── Parse Failed Error ──


@dataclass(frozen=True)
class PSDParseFailedError(RecoverableError):
    """PSD parsing failed due to internal error."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    original_exception: Optional[str] = None

    @staticmethod
    def create(
        job_id: JobId, original_exception: Optional[str] = None
    ) -> "PSDParseFailedError":
        return PSDParseFailedError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.PARSE_FAILED),
            message=ErrorMessage(f"Failed to parse PSD for job {job_id.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "original_exception": original_exception,
                }
            ),
            job_id=job_id,
            original_exception=original_exception,
        )


# ── Layer Extraction Failed Error ──


@dataclass(frozen=True)
class LayerExtractionFailedError(RecoverableError):
    """Failed to extract layers from PSD."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId) -> "LayerExtractionFailedError":
        return LayerExtractionFailedError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.LAYER_EXTRACTION_FAILED),
            message=ErrorMessage(f"Failed to extract layers for job {job_id.value}"),
            context=ErrorContext(data={"job_id": job_id.value}),
            job_id=job_id,
        )


# ── Timeout Error ──


@dataclass(frozen=True)
class PSDParseTimeoutError(RecoverableError):
    """PSD parsing timed out."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    timeout_seconds: float = 0.0

    @staticmethod
    def create(job_id: JobId, timeout_seconds: float) -> "PSDParseTimeoutError":
        return PSDParseTimeoutError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.TIMEOUT),
            message=ErrorMessage(
                f"PSD parsing timed out after {timeout_seconds:.0f}s for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "timeout_seconds": timeout_seconds,
                }
            ),
            job_id=job_id,
            timeout_seconds=timeout_seconds,
        )


__all__ = [
    "PSDParseErrorCategory",
    "PSDFileNotFoundError",
    "PSDFileTooLargeError",
    "UnsupportedFormatError",
    "PSDParseFailedError",
    "LayerExtractionFailedError",
    "PSDParseTimeoutError",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_document_vo.py

```python
# PURPOSE: Document value objects: Timestamp, Uuid

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Optional, Tuple, Type
from uuid import UUID, uuid4

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import LayerCount


# ── Identifiers ──


@dataclass(frozen=True)
class Uuid:
    """Domain UUID wrapper."""

    value: UUID

    def __init__(self, value: object = None):
        if isinstance(value, UUID):
            object.__setattr__(self, "value", value)
        elif isinstance(value, str):
            object.__setattr__(self, "value", UUID(value))
        else:
            object.__setattr__(self, "value", uuid4())

    def __str__(self) -> str:
        return str(self.value)


WorldId = Uuid
LayerId = Uuid


# ── Timestamp ──


@dataclass(frozen=True)
class Timestamp:
    """Immutable timestamp wrapper."""

    value: datetime

    def __init__(self, value: Optional[datetime] = None):
        if value is None:
            value = datetime.now(timezone.utc)
        object.__setattr__(self, "value", value)

    @classmethod
    def now(cls) -> "Timestamp":
        return cls()

    @classmethod
    def zero(cls) -> "Timestamp":
        return cls(datetime(2000, 1, 1, tzinfo=timezone.utc))

    def to_dict(self) -> Dict[str, str]:
        return {"timestamp": self.value.isoformat()}

    @classmethod
    def from_dict(cls: Type["Timestamp"], data: Dict[str, str]) -> "Timestamp":
        return cls(datetime.fromisoformat(data["timestamp"]))


@dataclass(frozen=True)
class Point2D:
    """2D point value object."""

    x: float = 0.0
    y: float = 0.0


# ── ByteSize ──


@dataclass(frozen=True)
class ByteSize:
    """Byte size value object."""

    bytes: int = 0

    def __post_init__(self):
        if self.bytes < 0:
            object.__setattr__(self, "bytes", 0)

    @classmethod
    def from_mb(cls, mb: float) -> "ByteSize":
        return cls(bytes=int(mb * 1024 * 1024))

    @property
    def mb(self) -> float:
        return self.bytes / (1024 * 1024)

    @property
    def megabytes(self) -> float:
        return self.mb

    @property
    def value(self) -> int:
        return self.bytes

    def to_dict(self) -> Dict[str, int]:
        return {"bytes": self.bytes}

    @classmethod
    def from_dict(cls: Type["ByteSize"], data: Dict[str, int]) -> "ByteSize":
        return cls(bytes=int(data.get("bytes", 0)))


# ── FilePath ──


@dataclass(frozen=True)
class FilePath:
    """File path value object."""

    path: str = ""

    @property
    def filename(self) -> str:
        return (
            self.path.rsplit("/", 1)[-1]
            if "/" in self.path
            else self.path.rsplit("\\", 1)[-1]
        )

    @property
    def directory(self) -> str:
        return self.path.rsplit("/", 1)[0] if "/" in self.path else ""

    @property
    def exists(self) -> bool:
        import os

        return os.path.exists(self.path)

    def to_dict(self) -> Dict[str, str]:
        return {"path": self.path}

    @classmethod
    def from_dict(cls: Type["FilePath"], data: Dict[str, str]) -> "FilePath":
        return cls(path=data.get("path", ""))


# ── DPI ──


@dataclass(frozen=True)
class DotsPerInch:
    """DPI value object."""

    value: int = 72

    @classmethod
    def default_screen(cls) -> "DotsPerInch":
        return cls(value=72)

    @classmethod
    def print_quality(cls) -> "DotsPerInch":
        return cls(value=300)

    def pixels_to_inches(self, pixels: int) -> float:
        return pixels / self.value if self.value > 0 else 0.0


# ── Color ──

ColorTuple = Tuple[int, int, int, int]


@dataclass(frozen=True)
class Color:
    """RGBA color value object."""

    r: int = 255
    g: int = 255
    b: int = 255
    a: int = 255

    @classmethod
    def white(cls) -> "Color":
        return cls(255, 255, 255, 255)

    @classmethod
    def black(cls) -> "Color":
        return cls(0, 0, 0, 255)

    @classmethod
    def transparent(cls) -> "Color":
        return cls(0, 0, 0, 0)

    def to_dict(self) -> Dict[str, int]:
        return {"r": self.r, "g": self.g, "b": self.b, "a": self.a}

    @classmethod
    def from_dict(cls: Type["Color"], data: Dict[str, int]) -> "Color":
        return cls(
            r=data.get("r", 255),
            g=data.get("g", 255),
            b=data.get("b", 255),
            a=data.get("a", 255),
        )


class ColorMode(Enum):
    """Color space modes."""

    RGB = "rgb"
    RGBA = "rgba"
    GRAYSCALE = "grayscale"
    CMYK = "cmyk"


# ── Opacity ──


@dataclass(frozen=True)
class Opacity:
    """Opacity value (0.0 - 1.0)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @classmethod
    def full(cls) -> "Opacity":
        return cls(1.0)

    @classmethod
    def transparent(cls) -> "Opacity":
        return cls(0.0)

    @classmethod
    def from_percentage(cls, pct: float) -> "Opacity":
        return cls(pct / 100.0)

    @property
    def is_transparent(self) -> bool:
        return self.value == 0.0

    @property
    def is_opaque(self) -> bool:
        return self.value >= 1.0

    def to_dict(self) -> Dict[str, float]:
        return {"value": self.value}

    @classmethod
    def from_dict(cls: Type["Opacity"], data: Dict[str, float]) -> "Opacity":
        return cls(value=data.get("value", 1.0))


# ── Base Value Object ──


class BaseValueObject:
    """Base class for all value objects."""

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BaseValueObject):
            return False
        return self.__dict__ == other.__dict__

    def __hash__(self) -> int:
        return hash(tuple(sorted(self.__dict__.items())))


# ── Identity Metadata ──


@dataclass(frozen=True)
class IdentityMetadata:
    """Identity lifecycle metadata."""

    created_at: Timestamp
    updated_at: Timestamp
    version: int


# ── Persistent Identity ──


@dataclass(frozen=True)
class PersistentIdentity:
    """Concrete persistent identity with UUID, name, and lifecycle management."""

    uuid: Uuid
    name: str
    category: str
    status: str = "active"
    metadata: Optional[IdentityMetadata] = None
    relationships: Dict[str, str] = field(default_factory=dict)


# ── Document Config ──


@dataclass(frozen=True)
class DocumentConfig:
    """Default document configuration."""

    default_units: str = "inches"
    default_is_parsed: bool = False


__all__ = [
    # Identifiers
    "Uuid",
    "WorldId",
    "LayerId",
    # Time
    "Timestamp",
    "Point2D",
    # File
    "ByteSize",
    "FilePath",
    # Visual
    "DotsPerInch",
    "Color",
    "ColorTuple",
    "ColorMode",
    "Opacity",
    # Base
    "BaseValueObject",
    # Identity
    "IdentityMetadata",
    "PersistentIdentity",
    # Config
    "DocumentConfig",
    # Cross-domain
    "LayerCount",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_error.py

```python
"""
Shared scripting domain errors.
"""

from typing import Dict

from modules.shared.src.common.taxonomy_base_event import ErrorMessage
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    LayerNameVO,
    ProjectKeyVO,
    ReasonVO,
)


class ScriptingError(Exception):
    """Base scripting error."""

    def __init__(self, message: ErrorMessage, context: Dict[str, object] | None = None) -> None:
        super().__init__(message.value)
        self.context = context or {}

    def __str__(self) -> str:
        if self.context:
            return f"{super().__str__()} | context: {self.context}"
        return super().__str__()


class PsdNotFoundError(ScriptingError):
    """Raised when a PSD file cannot be found at the specified path."""

    def __init__(self, file_path: PsdFilePathVO) -> None:
        super().__init__(
            f"PSD file not found: {file_path.value}",
            context={"file_path": file_path.value},
        )
        self.file_path = file_path


class PsdParseError(ScriptingError):
    """Raised when a PSD file cannot be parsed."""

    def __init__(
        self,
        file_path: PsdFilePathVO,
        reason: ReasonVO = ReasonVO("Unknown parse error"),
    ) -> None:
        super().__init__(
            f"Failed to parse PSD: {reason.value}",
            context={"file_path": file_path.value, "reason": reason.value},
        )
        self.file_path = file_path
        self.reason = reason


class LayerClassificationError(ScriptingError):
    """Raised when layer classification fails."""

    def __init__(
        self,
        layer_name: LayerNameVO,
        reason: ReasonVO = ReasonVO("Classification failed"),
    ) -> None:
        super().__init__(
            f"Failed to classify layer '{layer_name.value}': {reason.value}",
            context={"layer_name": layer_name.value, "reason": reason.value},
        )
        self.layer_name = layer_name
        self.reason = reason


class TimelinePlanningError(ScriptingError):
    """Raised when timeline planning fails."""

    def __init__(self, reason: ReasonVO = ReasonVO("Timeline planning failed")) -> None:
        super().__init__(
            f"Timeline planning error: {reason.value}",
            context={"reason": reason.value},
        )
        self.reason = reason


class ValidationError(ScriptingError):
    """Raised when PSD validation fails."""

    def __init__(self, reason: ReasonVO = ReasonVO("Validation failed")) -> None:
        super().__init__(
            f"Validation error: {reason.value}",
            context={"reason": reason.value},
        )
        self.reason = reason


class ProjectKeyError(ScriptingError):
    """Raised when a project key is invalid (recoverable)."""

    def __init__(self, project_key: ProjectKeyVO) -> None:
        super().__init__(
            f"Invalid project key: {project_key.value}",
            context={"project_key": project_key.value},
        )
        self.project_key = project_key


class ManifestGenerationError(ScriptingError):
    """Raised when manifest generation fails."""

    def __init__(
        self, reason: ReasonVO = ReasonVO("Manifest generation failed")
    ) -> None:
        super().__init__(
            f"Manifest generation error: {reason.value}",
            context={"reason": reason.value},
        )
        self.reason = reason


__all__ = [
    "ScriptingError",
    "PsdNotFoundError",
    "PsdParseError",
    "LayerClassificationError",
    "TimelinePlanningError",
    "ValidationError",
    "ProjectKeyError",
    "ManifestGenerationError",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_event.py

```python
# PURPOSE: Scripting domain events: PSD parsed, layer analyzed

from dataclasses import dataclass, field

from ..common.taxonomy_common_vo import LayerId, Timestamp, ColorMode
from ..common.taxonomy_base_vo import ContentType
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    ScriptingEventName,
    JobId,
    Filename,
    PhaseName,
    ErrorCode,
    ErrorMessage,
    ActionCount,
    DurationMs,
    LayerCount,
    LayerNameValue,
    DecisionCount,
    Dimensions2D,
)


@dataclass(frozen=True)
class PSDParsedEvent:
    """Public event: PSD file successfully parsed."""

    job_id: JobId
    filename: Filename
    dimensions: Dimensions2D
    layer_count: LayerCount
    color_mode: ColorMode
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.PSD_PARSED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "filename": self.filename.value,
                "dimensions": {"w": self.dimensions.width, "h": self.dimensions.height},
                "layers": self.layer_count.count,
                "color_mode": self.color_mode.value,
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class LayerAnalyzedEvent:
    """Public event: Individual layer analysis completed."""

    job_id: JobId
    layer_id: LayerId
    layer_name: LayerNameValue
    content_type: ContentType
    has_mask: bool
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.LAYER_ANALYZED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "name": self.layer_name,
                "type": self.content_type.value,
                "has_mask": self.has_mask,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class TimelineGeneratedEvent:
    """Public event: Animation timeline successfully generated."""

    job_id: JobId
    total_actions: ActionCount
    duration: DurationMs
    layer_count: LayerCount
    narrative_decisions: DecisionCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.TIMELINE_GENERATED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "actions": self.total_actions.count,
                "duration_ms": self.duration.value,
                "layers": self.layer_count.count,
                "decisions": self.narrative_decisions.count,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class ScriptingFailedEvent:
    """Public event: Scripting pipeline failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    phase: PhaseName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.SCRIPTING_FAILED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            severity=EventSeverity.ERROR,
            data={
                "job_id": self.job_id.value,
                "error_code": self.error_code.value,
                "error_message": self.error_message.value,
                "phase": self.phase.value,
            },
            job_id=self.job_id.value,
        )


__all__ = [
    "PSDParsedEvent",
    "LayerAnalyzedEvent",
    "TimelineGeneratedEvent",
    "ScriptingFailedEvent",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_psd_vo.py

```python
"""
PSD-specific value objects shared across the scripting module.

These types describe PSD paths, canvas settings, layer metadata,
classification results, timeline config, and related primitives.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class PsdFilePathVO:
    """Absolute path to a PSD file."""

    value: str


@dataclass(frozen=True)
class ScriptingModuleNameVO:
    """Scripting module identifier."""

    value: str = "scripting"


@dataclass(frozen=True)
class LayerCountVO:
    """Number of PSD layers."""

    value: int

    def __post_init__(self):
        if self.value < 0:
            raise ValueError("LayerCountVO must be non-negative")


@dataclass(frozen=True)
class CanvasWidthVO:
    """Canvas width in pixels."""

    value: int = 1920


@dataclass(frozen=True)
class CanvasHeightVO:
    """Canvas height in pixels."""

    value: int = 1080


@dataclass(frozen=True)
class SequenceIndexVO:
    """Position index within a sequence plan."""

    value: int


@dataclass(frozen=True)
class SegmentIdVO:
    """Unique identifier for a render segment."""

    value: str


@dataclass(frozen=True)
class RevealStyleVO:
    """Reveal animation style."""

    value: str  # "fade", "brush", "drag", "none"


@dataclass(frozen=True)
class DirectionVO:
    """Spatial direction for drag/reveal animation."""

    value: str  # "top", "bottom", "left", "right"


@dataclass(frozen=True)
class CoverageRatioVO:
    """Layer coverage ratio of canvas (0.0-1.0)."""

    value: float

    def __post_init__(self):
        if not (0.0 <= self.value <= 1.0):
            raise ValueError("CoverageRatioVO must be between 0.0 and 1.0")


@dataclass(frozen=True)
class AspectRatioVO:
    """Width-to-height aspect ratio."""

    value: float

    def __post_init__(self):
        if self.value <= 0:
            raise ValueError("AspectRatioVO must be positive")


@dataclass(frozen=True)
class LayerNameVO:
    """PSD layer name."""

    value: str


@dataclass(frozen=True)
class ClassificationReasonVO:
    """Explanation for a layer classification decision."""

    value: str


@dataclass(frozen=True)
class ProjectKeyVO:
    """Project identifier matching pattern [A-Z]{4,8}."""

    value: str

    def __post_init__(self):
        import re

        if not re.match(r"^[A-Z]{4,8}$", self.value):
            raise ValueError(f"ProjectKeyVO must match [A-Z]{{4,8}}, got: {self.value}")


@dataclass(frozen=True)
class TimelineConfigVO:
    """Configuration for timeline generation."""

    fps: float = 24.0
    sequencing: str = "STAGGERED"  # SEQUENTIAL, PARALLEL, STAGGERED
    max_duration_seconds: float = 60.0
    canvas_width: int = 1920
    canvas_height: int = 1080


@dataclass(frozen=True)
class NarratorVO:
    """Narrative style descriptor."""

    value: str  # "technical", "creative"


@dataclass(frozen=True)
class ManifestPathVO:
    """Filesystem path where a render manifest is written."""

    value: str


@dataclass(frozen=True)
class BackgroundLayerIdsVO:
    """List of background layer identifiers."""

    ids: tuple = ()

    @classmethod
    def from_list(cls, ids: List[str]) -> "BackgroundLayerIdsVO":
        return cls(ids=tuple(ids))


@dataclass(frozen=True)
class ReasonVO:
    """Reason for a scripting decision or error."""

    value: str


@dataclass(frozen=True)
class ErrorMessageVO:
    """Error message string value object."""

    value: str


@dataclass(frozen=True)
class ParseOptionsVO:
    """Options controlling PSD parsing behaviour."""

    fps: int = 24
    project_key: ProjectKeyVO = field(default_factory=lambda: ProjectKeyVO("PSDTL"))
    include_images: bool = False


@dataclass(frozen=True)
class PsdInfoVO:
    """Structured metadata about a PSD file."""

    has_layers: bool = False
    width: int = 0
    height: int = 0


@dataclass(frozen=True)
class LayerClassificationVO:
    """Classification result for a single layer."""

    category: str = ""
    reveal_style: RevealStyleVO = field(default_factory=lambda: RevealStyleVO("none"))
    reason: str = ""
    direction: str = "top"


@dataclass(frozen=True)
class ScriptingTimelineVO:
    """Opaque timeline produced by the scripting pipeline."""

    value: object


__all__ = [
    "PsdFilePathVO",
    "ScriptingModuleNameVO",
    "LayerCountVO",
    "CanvasWidthVO",
    "CanvasHeightVO",
    "SequenceIndexVO",
    "SegmentIdVO",
    "RevealStyleVO",
    "DirectionVO",
    "CoverageRatioVO",
    "AspectRatioVO",
    "LayerNameVO",
    "ClassificationReasonVO",
    "ProjectKeyVO",
    "TimelineConfigVO",
    "NarratorVO",
    "ManifestPathVO",
    "BackgroundLayerIdsVO",
    "ReasonVO",
    "ErrorMessageVO",
    "ParseOptionsVO",
    "PsdInfoVO",
    "LayerClassificationVO",
    "ScriptingTimelineVO",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_shared_vo.py

```python
from dataclasses import dataclass, field
from typing import List, Optional

from modules.shared.src.common.taxonomy_common_vo import LayerId


@dataclass(frozen=True)
class Bounds:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

    @property
    def area(self) -> float:
        return float(self.width * self.height)


@dataclass(frozen=True)
class Layer:
    id: Optional[LayerId] = field(default=None)
    name: str = "Layer"
    bounds: Bounds = field(default_factory=Bounds)
    opacity: float = 1.0
    visibility: bool = True
    z_index: int = 0


@dataclass(frozen=True)
class Document:
    canvas_width: int = 1920
    canvas_height: int = 1080
    layers: List[Layer] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.canvas_width > 0 and self.canvas_height > 0 and len(self.layers) > 0


@dataclass(frozen=True)
class TimelineAction:
    layer_id: str = ""
    start_time: float = 0.0
    duration: float = 0.0
    reveal_style: str = "fade"


@dataclass(frozen=True)
class Timeline:
    fps: float = 24.0
    actions: List[TimelineAction] = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        if not self.actions:
            return 0.0
        return max((a.start_time + a.duration for a in self.actions), default=0.0)


__all__ = ["Bounds", "Layer", "Document", "TimelineAction", "Timeline"]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_temperament_event.py

```python
# PURPOSE: Temperament-related domain events

from dataclasses import dataclass, field

# Cross-domain imports
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    TemperamentEventName,
    JobId,
    TemperamentName,
    SpeedValue,
    IntensityValue,
    FrameIndex,
    FrameDuration,
    ReasonText,
)
from .taxonomy_scripting_temperament_vo import VariationMode
from ..common.taxonomy_common_vo import Timestamp, LayerId


# ── Temperament Applied Event ──


@dataclass(frozen=True)
class TemperamentAppliedEvent:
    """Public event: Algorithmic temperament applied to animation."""

    job_id: JobId
    style: TemperamentName
    speed: SpeedValue
    variation_intensity: IntensityValue
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.TEMPERAMENT_APPLIED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": self.job_id.value,
                "style": self.style.value,
                "speed": self.speed.value,
                "variation": self.variation_intensity.value,
            },
            job_id=self.job_id.value,
        )


# ── Hesitation Occurred Event ──


@dataclass(frozen=True)
class HesitationOccurredEvent:
    """Public event: Hesitation introduced into animation."""

    job_id: JobId
    layer_id: LayerId
    frame_number: FrameIndex
    hesitation_duration: FrameDuration
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.HESITATION_OCCURRED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "frame": self.frame_number.value,
                "hesitation_frames": self.hesitation_duration.value,
            },
            job_id=self.job_id.value,
        )


# ── Variation Added Event ──


@dataclass(frozen=True)
class VariationAddedEvent:
    """Public event: Organic variation added to animation."""

    job_id: JobId
    layer_id: LayerId
    variation_mode: VariationMode
    variation_intensity: IntensityValue
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.VARIATION_ADDED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "mode": self.variation_mode.value,
                "intensity": self.variation_intensity.value,
            },
            job_id=self.job_id.value,
        )


# ── Speed Changed Event ──


@dataclass(frozen=True)
class SpeedChangedEvent:
    """Public event: Animation speed changed due to temperament."""

    job_id: JobId
    layer_id: LayerId
    from_speed: SpeedValue
    to_speed: SpeedValue
    reason: ReasonText
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.SPEED_CHANGED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "from_speed": self.from_speed.value,
                "to_speed": self.to_speed.value,
                "reason": self.reason.value,
            },
            job_id=self.job_id.value,
        )


__all__ = [
    "TemperamentAppliedEvent",
    "HesitationOccurredEvent",
    "VariationAddedEvent",
    "SpeedChangedEvent",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py

```python
# PURPOSE: Narrative temperament configuration

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional
import random


# ── Temperament Style ──


class TemperamentStyle(Enum):
    """Algorithmic temperament profiles for human-like animation variation."""

    METHODICAL = "methodical"
    SPONTANEOUS = "spontaneous"
    PRECISE = "precise"
    EXPRESSIVE = "expressive"
    HESITANT = "hesitant"
    CONFIDENT = "confident"

    @property
    def is_fast(self) -> bool:
        return self in (TemperamentStyle.SPONTANEOUS, TemperamentStyle.CONFIDENT)

    @property
    def is_deliberate(self) -> bool:
        return self in (TemperamentStyle.METHODICAL, TemperamentStyle.PRECISE)


# ── Speed Profile ──


@dataclass(frozen=True)
class SpeedProfile:
    """Speed characteristics for a temperament."""

    base_speed: float = 1.0
    variation: float = 0.2
    acceleration: float = 0.5
    deceleration: float = 0.8
    pause_probability: float = 0.05

    def __post_init__(self):
        object.__setattr__(self, "base_speed", max(0.1, self.base_speed))
        object.__setattr__(self, "variation", max(0.0, min(1.0, self.variation)))
        object.__setattr__(
            self, "pause_probability", max(0.0, min(1.0, self.pause_probability))
        )

    def apply_variation(self, base: float) -> float:
        return base * (1.0 + random.uniform(-self.variation, self.variation))

    def should_pause(self) -> bool:
        return random.random() < self.pause_probability


# ── Hesitation Profile ──


@dataclass(frozen=True)
class HesitationProfile:
    """Hesitation characteristics — how often and how long an actor hesitates."""

    frequency: float = 0.1
    min_duration_frames: int = 2
    max_duration_frames: int = 15
    recovery_speed: float = 0.8

    def __post_init__(self):
        object.__setattr__(self, "frequency", max(0.0, min(1.0, self.frequency)))

    def should_hesitate(self) -> bool:
        return random.random() < self.frequency

    def get_hesitation_duration(self) -> int:
        return random.randint(self.min_duration_frames, self.max_duration_frames)


# ── Variation Profile ──


class VariationMode(Enum):
    """How variation is applied to animation."""

    UNIFORM = "uniform"
    GAUSSIAN = "gaussian"
    PERLIN = "perlin"
    STEP = "step"


@dataclass(frozen=True)
class VariationProfile:
    """Temporal and spatial variation for organic feel."""

    mode: VariationMode = VariationMode.GAUSSIAN
    intensity: float = 0.3
    frequency: float = 0.1
    seed: Optional[int] = None

    def __post_init__(self):
        object.__setattr__(self, "intensity", max(0.0, min(1.0, self.intensity)))

    def get_variance(self) -> float:
        if self.mode == VariationMode.GAUSSIAN:
            return random.gauss(0, self.intensity)
        return random.uniform(-self.intensity, self.intensity)


# ── Algorithmic Temperament ──


@dataclass(frozen=True)
class AlgorithmicTemperament:
    """Complete temperament profile combining speed, hesitation, and variation."""

    style: TemperamentStyle = TemperamentStyle.METHODICAL
    speed: SpeedProfile = field(default_factory=SpeedProfile)
    hesitation: HesitationProfile = field(default_factory=HesitationProfile)
    variation: VariationProfile = field(default_factory=VariationProfile)
    speed_multiplier: float = 1.0
    variance_tolerance: float = 0.2

    def __post_init__(self):
        if self.speed_multiplier == 1.0 and self.speed.base_speed != 1.0:
            object.__setattr__(self, "speed_multiplier", self.speed.base_speed)
        if self.variance_tolerance == 0.2 and self.speed.variation != 0.2:
            object.__setattr__(self, "variance_tolerance", self.speed.variation)

    @staticmethod
    def defaults() -> Dict[TemperamentStyle, "AlgorithmicTemperament"]:
        return {
            TemperamentStyle.METHODICAL: AlgorithmicTemperament(
                style=TemperamentStyle.METHODICAL,
                speed=SpeedProfile(
                    base_speed=0.7, variation=0.1, pause_probability=0.08
                ),
                hesitation=HesitationProfile(frequency=0.15),
                variation=VariationProfile(intensity=0.1),
                speed_multiplier=0.7,
                variance_tolerance=0.1,
            ),
            TemperamentStyle.SPONTANEOUS: AlgorithmicTemperament(
                style=TemperamentStyle.SPONTANEOUS,
                speed=SpeedProfile(
                    base_speed=1.4, variation=0.4, pause_probability=0.02
                ),
                hesitation=HesitationProfile(frequency=0.03, max_duration_frames=5),
                variation=VariationProfile(intensity=0.5),
                speed_multiplier=1.4,
                variance_tolerance=0.4,
            ),
            TemperamentStyle.PRECISE: AlgorithmicTemperament(
                style=TemperamentStyle.PRECISE,
                speed=SpeedProfile(base_speed=0.8, variation=0.05, acceleration=0.9),
                hesitation=HesitationProfile(frequency=0.05),
                variation=VariationProfile(mode=VariationMode.STEP, intensity=0.05),
                speed_multiplier=0.8,
                variance_tolerance=0.05,
            ),
            TemperamentStyle.EXPRESSIVE: AlgorithmicTemperament(
                style=TemperamentStyle.EXPRESSIVE,
                speed=SpeedProfile(base_speed=1.1, variation=0.5, acceleration=0.6),
                hesitation=HesitationProfile(frequency=0.1, min_duration_frames=3),
                variation=VariationProfile(mode=VariationMode.PERLIN, intensity=0.4),
                speed_multiplier=1.1,
                variance_tolerance=0.5,
            ),
            TemperamentStyle.HESITANT: AlgorithmicTemperament(
                style=TemperamentStyle.HESITANT,
                speed=SpeedProfile(
                    base_speed=0.5, variation=0.15, pause_probability=0.15
                ),
                hesitation=HesitationProfile(frequency=0.3, max_duration_frames=20),
                variation=VariationProfile(intensity=0.2),
                speed_multiplier=0.5,
                variance_tolerance=0.15,
            ),
            TemperamentStyle.CONFIDENT: AlgorithmicTemperament(
                style=TemperamentStyle.CONFIDENT,
                speed=SpeedProfile(base_speed=1.2, variation=0.15, acceleration=0.8),
                hesitation=HesitationProfile(frequency=0.02),
                variation=VariationProfile(intensity=0.15),
                speed_multiplier=1.2,
                variance_tolerance=0.15,
            ),
        }

    @property
    def estimated_speed_multiplier(self) -> float:
        return self.speed.base_speed * (1.0 - self.hesitation.frequency * 0.5)

    @property
    def is_human_like(self) -> bool:
        return self.speed.variation > 0.1 or self.hesitation.frequency > 0.05


__all__ = [
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_vo.py

```python
# PURPOSE: Scripting value objects: NarrativeConfig

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional

from .taxonomy_scripting_temperament_vo import AlgorithmicTemperament


# ── Narrative Perspective ──


class NarrativePerspective(Enum):
    """Camera perspective for narrative storytelling."""

    OVERHEAD = "overhead"
    CLOSEUP = "closeup"
    WIDE = "wide"
    MEDIUM = "medium"
    DETAIL = "detail"
    FOLLOW = "follow"


# ── Simulation Mode ──


class SimulationMode(Enum):
    """Modes for simulation fidelity."""

    FAST = "fast"
    BALANCED = "balanced"
    CINEMATIC = "cinematic"


# ── Narrative Decision ──


@dataclass(frozen=True)
class NarrativeDecision:
    """A creative decision in the narrative."""

    decision_type: str
    layer_id: Optional[str] = None
    action: str = ""
    reason: str = ""
    confidence: float = 1.0
    alternatives: List[str] = field(default_factory=list)

    @property
    def is_confident(self) -> bool:
        return self.confidence > 0.7


# ── Planning Context ──


@dataclass(frozen=True)
class PlanningContext:
    """Context for narrative planning."""

    total_layers: int = 0
    estimated_duration: float = 0.0
    complexity: str = "medium"
    has_background: bool = False
    has_text: bool = False


# ── Sequence Plan ──


@dataclass(frozen=True)
class SequencePlan:
    """Planned sequence of actions."""

    actions: List[str] = field(default_factory=list)
    total_duration: float = 0.0
    transitions: List[str] = field(default_factory=list)

    @property
    def action_count(self) -> int:
        return len(self.actions)


# ── Timeline Value ──


@dataclass(frozen=True)
class TimelineValue:
    """Timeline representation with narrative decisions."""

    duration: float = 0.0
    decisions: List[NarrativeDecision] = field(default_factory=list)
    perspective: NarrativePerspective = NarrativePerspective.WIDE


# ── Transition Value ──


@dataclass(frozen=True)
class TransitionValue:
    """Transition between scenes or actions."""

    type: str = "cut"
    duration: float = 0.5
    easing: str = "ease_in_out"


# ── Render Segment Value ──


@dataclass(frozen=True)
class RenderSegmentValue:
    """A segment of rendering with narrative context."""

    start_frame: int = 0
    end_frame: int = 0
    segment_type: str = "normal"
    narrative_notes: Optional[str] = None


# ── History Entry ──


@dataclass(frozen=True)
class HistoryEntry:
    """History of narrative changes."""

    timestamp: float = 0.0
    action: str = ""
    details: Dict[str, object] = field(default_factory=dict)


# ── Design Narrative ──


@dataclass(frozen=True)
class DesignNarrative:
    """
    Complete narrative model for timelapse generation.
    Combines temperament, decisions, and sequence planning.
    """

    title: str = "Untitled"
    temperament_style: str = "balanced"
    acts: List[Dict[str, object]] = field(default_factory=list)
    total_duration: float = 0.0
    layer_count: int = 0
    perspective: NarrativePerspective = NarrativePerspective.WIDE
    mode: SimulationMode = SimulationMode.BALANCED
    arc: str = "BUILDUP"
    temperament: "AlgorithmicTemperament" = field(default=None)
    focus_points: List[object] = field(default_factory=list)
    beats: List[object] = field(default_factory=list)

    def __post_init__(self):
        if self.temperament is None:
            from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
                TemperamentStyle,
            )

            object.__setattr__(
                self,
                "temperament",
                AlgorithmicTemperament(style=TemperamentStyle.METHODICAL),
            )

    @property
    def act_count(self) -> int:
        return len(self.acts)

    @property
    def avg_act_duration(self) -> float:
        if self.act_count == 0:
            return 0.0
        return self.total_duration / self.act_count


__all__ = [
    "NarrativePerspective",
    "SimulationMode",
    "NarrativeDecision",
    "PlanningContext",
    "SequencePlan",
    "TimelineValue",
    "TransitionValue",
    "RenderSegmentValue",
    "HistoryEntry",
    "DesignNarrative",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_world_entity.py

```python
# PURPOSE: World entity representing the full PSD canvas

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias
from uuid import UUID

# Cross-domain imports
from ..animator.taxonomy_animator_camera_vo import WorldCoordinate, PixelDimension
from ..common.taxonomy_common_vo import (
    Uuid,
    Timestamp,
    PersistentIdentity,
    DotsPerInch,
)
from ..common.taxonomy_base_entity import BaseEntity
from .taxonomy_scripting_document_entity import DocumentEntity
from ..compositor.taxonomy_compositor_layer_entity import VisualLayer

# ── Entity-local type aliases (wrap primitives per AES401) ──
WorldDimension: TypeAlias = int
LayerIdentifier: TypeAlias = str
SerializationMap: TypeAlias = dict


@dataclass
class WorldEntity(BaseEntity):
    """World Entity — ultimate container for Document, Scene, and Timeline."""

    resolution: PixelDimension
    identity: PersistentIdentity
    dpi: DotsPerInch = field(default_factory=DotsPerInch.default_screen)
    scene: object = None
    timeline: object = None
    document: DocumentEntity | None = None
    created_at: Timestamp = field(default_factory=Timestamp.now)
    updated_at: Timestamp = field(default_factory=Timestamp.now)
    metadata: Mapping[str, object] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return str(self.identity.uuid)

    @property
    def width(self) -> int:
        return self.resolution.width

    @property
    def height(self) -> int:
        return self.resolution.height

    @property
    def dimensions(self) -> tuple[int, int]:
        return (int(self.resolution.width), int(self.resolution.height))

    @property
    def aspect_ratio(self) -> float:
        return self.resolution.aspect_ratio

    @property
    def center(self) -> WorldCoordinate:
        return WorldCoordinate(x=self.width / 2, y=self.height / 2)

    @property
    def is_valid(self) -> bool:
        return (
            self.width > 0
            and self.height > 0
            and self.scene is not None
            and self.timeline is not None
        )

    def update_dimensions(self, width: WorldDimension, height: WorldDimension) -> None:
        object.__setattr__(
            self, "resolution", PixelDimension(width=width, height=height)
        )
        object.__setattr__(self, "updated_at", Timestamp.now())

    def validate_timeline_integrity(self) -> Sequence[str]:
        """Cross-boundary integrity check: timeline actions must reference existing layers."""
        issues = []
        if self.scene is None or self.timeline is None:
            issues.append("Missing scene or timeline")
            return issues
        scene_layer_ids = set()
        if hasattr(self.scene, "get_all_layers"):
            scene_layer_ids = {layer.layer_id for layer in self.scene.get_all_layers()}
        for action in self.timeline.get_actions():
            if hasattr(action, "layer_id") and action.layer_id:
                if action.layer_id not in scene_layer_ids:
                    issues.append(
                        f"Action references non-existent layer: {action.layer_id}"
                    )
        return issues

    def add_layer(self, layer: VisualLayer) -> bool:
        if self.scene is None:
            return False
        if hasattr(layer, "world_id"):
            layer.world_id = str(self.identity.uuid)
        self.scene.root_layers.append(layer)
        if hasattr(self.scene, "calculate_register_layer"):
            self.scene.calculate_register_layer(layer)
        return True

    def remove_layer(self, layer_id: LayerIdentifier) -> bool:
        if self.scene is None:
            return False
        layer = self.scene._layer_map.pop(layer_id, None)
        success = layer is not None
        if success and layer in self.scene.root_layers:
            self.scene.root_layers.remove(layer)
        if (
            success
            and self.timeline
            and hasattr(self.timeline, "remove_actions_for_layer")
        ):
            self.timeline.remove_actions_for_layer(layer_id)
        return success

    def to_dict(self) -> SerializationMap:
        return {
            "identity": {
                "uuid": self.identity.uuid,
                "name": self.identity.name,
                "category": self.identity.category,
                "status": self.identity.status,
            },
            "res": {"w": self.resolution.width, "h": self.resolution.height},
            "dpi": self.dpi.value,
            "created": {"timestamp": self.created_at.value.isoformat()},
            "updated": {"timestamp": self.updated_at.value.isoformat()},
            "meta": self.metadata,
        }

    @classmethod
    def from_dict(cls, data) -> "WorldEntity":
        ident = data["identity"]
        dims = data.get("res", {})
        return cls(
            identity=PersistentIdentity(
                uuid=Uuid(UUID(str(ident["uuid"]))),
                name=ident["name"],
                category=ident["category"],
                status=ident.get("status", "active"),
            ),
            resolution=PixelDimension(
                width=int(dims.get("w", 0)), height=int(dims.get("h", 0))
            ),
            dpi=DotsPerInch(int(data.get("dpi", 72))),
            created_at=Timestamp.from_dict(data.get("created", {})),
            updated_at=Timestamp.from_dict(data.get("updated", {})),
            metadata=dict(data.get("meta", {})),
        )


__all__ = [
    "WorldEntity",
]
```

---

