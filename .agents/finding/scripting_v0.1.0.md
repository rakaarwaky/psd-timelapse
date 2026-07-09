# Module: scripting (v0.1.0)

This document contains the source code for feature module `scripting` along with its corresponding and imported definitions from the `shared` module.

## Problem Statement

The following issues were detected by `lint-arwaky-cli scan`:

```
============================================================
  AES Architecture Compliance Report
============================================================
  Project: /home/raka/Projects/psd-timelapse/modules/scripting
  Violations: 297
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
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
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES304] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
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
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES201 FORBIDDEN_IMPORT: Layer 'capabilities' is importing from forbidden layer 'capabilities'.
WHY? Capabilities implement domain business logic and must never depend on infrastructure adapters, agents, or UI/surfaces.
FIX: Remove the import or refactor to use one of the allowed layers: [none] This layer is fully isolated — move the imported code into this layer or remove the dependency entirely.
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES201 FORBIDDEN_IMPORT: Layer 'capabilities' is importing from forbidden layer 'capabilities'.
WHY? Capabilities implement domain business logic and must never depend on infrastructure adapters, agents, or UI/surfaces.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract]
  [AES201] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES201 FORBIDDEN_IMPORT: Layer 'capabilities' is importing from forbidden layer 'capabilities'.
WHY? Capabilities implement domain business logic and must never depend on infrastructure adapters, agents, or UI/surfaces.
FIX: Remove the import or refactor to use one of the allowed layers: [taxonomy, contract]
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'capabilities' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'capabilities' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'capabilities' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'capabilities' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES204 IMPORT_INTENT: '__doc__' import in layer 'capabilities' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES204 IMPORT_INTENT: 'WorldCoordinate' import in layer 'infrastructure' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES204 IMPORT_INTENT: 'CameraEntity' import in layer 'infrastructure' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES204 IMPORT_INTENT: 'ContentType' import in layer 'infrastructure' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'WorldCoordinate' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'CameraEntity' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'ContentType' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `LayerAnalysis`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `LayerAnalysis`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `DRAG_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `BRUSH_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `FADE_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `DRAG_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `BRUSH_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `INTRO_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `OUTRO_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `INTRO_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `HOLD_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `OUTRO_DURATION`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py - Undefined name `LayerAnalysis`
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - `modules.shared.src.scripting.taxonomy_scripting_vo.NarrativePerspective` imported but unused
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `LegacySimulationMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `PsdLayerInfo`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `PROJECT_KEY_PATTERN`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `BaseRenderSegment`
  [F841] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Local variable `easing` is assigned to but never used
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `CameraEntity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `SpatialDimension`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `MaskSample`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `Vector2D`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `Opacity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `BaseRenderSegment`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `uuid5`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `NAMESPACE_URL`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `TimelineId`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `TimelineEntity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `Duration`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `PsdLayerInfo`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `RoleValidationResult`
  [F841] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Local variable `status` is assigned to but never used
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `RoleValidationResult`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `PsdReaderPort`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py - Undefined name `PsdLayerInfo`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `NarrativeMaskType`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `NarrativeMaskType`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `NarrativeDecision`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `NarrativeRevelation`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `PolicyTangibleRevelation`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ContextPlanning`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `RevealStrategy`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `get_temperament_from_string`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `temperament_to_dict`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `PsychologicalTimingParams`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `EmotionalState`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ActorProfile`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ActorRole`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `BaseZoomIntent`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ZoomNarrativePurpose`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ZoomNarrativePurpose`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ZoomNarrativePurpose`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ZoomExecutionResult`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ZoomNarrativePurpose`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ContentType`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ContentType`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ClassificationType`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ClassificationType`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `SystemConfig`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `AnimatorConfig`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `SubstrateCapabilities`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ExecutionSubstrate`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `ExecutionSubstrate`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `SubstrateCapabilities`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `PerformanceLogicSpec`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `GuardIntentOverride`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `IntentArbiter`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `SubstrateCapabilities`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `Timeline`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `LayerId`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `LayerKind`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `LayerKind`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py - Undefined name `RenderManifest`
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `modules.shared.src.scripting.contract_scripting_protocol.AnimatorProtocol` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `modules.shared.src.scripting.contract_scripting_protocol.CompositorProtocol` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `modules.shared.src.scripting.contract_scripting_protocol.LayerAnalysis` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - `.capabilities_layer_pipeline.analyze_layer` imported but unused
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - Undefined name `FrameRate`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py - Undefined name `ActionHint`
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.RevealStyleVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.LayerNameVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.ProjectKeyVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.ReasonVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.ErrorMessageVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.CoverageRatioVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.AspectRatioVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.CanvasWidthVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.CanvasHeightVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.LayerCountVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.NarratorVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.ManifestPathVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.BackgroundLayerIdsVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.SequenceIndexVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.SegmentIdVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.DirectionVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_psd_vo.ScriptingModuleNameVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.NarrativePerspective` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.SimulationMode` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.NarrativeDecision` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.PlanningContext` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.SequencePlan` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.TimelineValue` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.TransitionValue` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.RenderSegmentValue` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.HistoryEntry` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_narrative_vo.DesignNarrative` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_temperament_vo.TemperamentStyle` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_temperament_vo.SpeedProfile` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_temperament_vo.HesitationProfile` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_temperament_vo.VariationMode` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_temperament_vo.VariationProfile` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_temperament_vo.AlgorithmicTemperament` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.PSDParsedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.LayerAnalyzedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.TimelineGeneratedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.ScriptingFailedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.LayerClassifiedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.NarrativePlannedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.TimelineOrderedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.DecisionOverriddenEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.TemperamentAppliedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.HesitationOccurredEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.VariationAddedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_domain_event.SpeedChangedEvent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.ScriptingError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.PsdNotFoundError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.PsdParseError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.LayerClassificationError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.TimelinePlanningError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.ValidationError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.ProjectKeyError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_error.ManifestGenerationError` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.BRUSH_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.DRAG_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.FADE_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.HOLD_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.INTRO_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.OUTRO_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.DEFAULT_ACTION_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.MIN_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.MAX_DURATION` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.SCRIPTING_MODULE_NAME` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.BACKGROUND_COVERAGE_THRESHOLD` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.HORIZONTAL_ASPECT_RATIO_THRESHOLD` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.VERTICAL_ASPECT_RATIO_THRESHOLD` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.VIDEO_WIDTH` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.VIDEO_HEIGHT` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.FPS` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.MANIFEST_HEADER` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.taxonomy_scripting_constant.PROJECT_KEY_PATTERN` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.contract_scripting_orchestrator_protocol.ScriptingAgent` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.scripting.contract_layer_classify_protocol.LayerClassifierProtocol` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_camera_vo.WorldCoordinate` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_camera_entity.CameraEntity` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_base_event.EventPayload` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_base_event.EventCategory` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_base_event.EventSource` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_base_event.EventSeverity` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_base_event.ScriptingEventName` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.taxonomy_base_vo.ContentType` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `modules.shared.src.common.contract_ports.PsdReaderPort` imported but unused
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `AdapterMixin`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `PersistentIdentity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `IdentityStatus`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `IdentityMetadata`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `Resolution`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `LayerEntity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `PsdLayerDTO`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `LayerEntity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `Opacity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `Transform`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `Vector2`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `Vector2`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `Angle`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `Vector2`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `LayerKind`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `LayerKind`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `LayerEntity`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `PsdLayerDTO`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `PsdLayerDTO`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `PsdLayerDTO`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `BlendMode`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `AdapterInfo`
  [F821] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Undefined name `AdapterInfo`
  [F401] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - `psd_tools` imported but unused; consider using `importlib.util.find_spec` to test for availability
  [B110] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Try, Except, Pass detected.
  [B110] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Try, Except, Pass detected.
  [B110] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - Try, Except, Pass detected.
  [AES404] /home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py - AES404 INFRASTRUCTURE_ROLE: Infrastructure file has no port trait/protocol implementation.
WHY? file has 'infrastructure_' prefix but no port/protocol import — this file is broken/useless. Either it is not real infrastructure (rename or delete), or a proper contract port requirement has not been created yet (create the port first, then implement it here)
FIX: Rename the file if it is not infrastructure, delete if obsolete, or create the required contract port/protocol first then implement it here.
```

---

## File List

- [modules/scripting/FRD.md](file:///home/raka/Projects/psd-timelapse/modules/scripting/FRD.md)
- [modules/scripting/pyproject.toml](file:///home/raka/Projects/psd-timelapse/modules/scripting/pyproject.toml)
- [modules/scripting/src/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__init__.py)
- [modules/scripting/src/__pycache__/__init__.cpython-311.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/__init__.cpython-311.pyc)
- [modules/scripting/src/__pycache__/__init__.cpython-314.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/__init__.cpython-314.pyc)
- [modules/scripting/src/__pycache__/agent_scripting_orchestrator.cpython-311.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/agent_scripting_orchestrator.cpython-311.pyc)
- [modules/scripting/src/__pycache__/agent_scripting_orchestrator.cpython-314.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/agent_scripting_orchestrator.cpython-314.pyc)
- [modules/scripting/src/__pycache__/capabilities_layer_pipeline.cpython-311.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/capabilities_layer_pipeline.cpython-311.pyc)
- [modules/scripting/src/__pycache__/capabilities_layer_pipeline.cpython-314.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/capabilities_layer_pipeline.cpython-314.pyc)
- [modules/scripting/src/__pycache__/capabilities_validation.cpython-311.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/capabilities_validation.cpython-311.pyc)
- [modules/scripting/src/__pycache__/infrastructure_psd_tools_adapter.cpython-314.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/infrastructure_psd_tools_adapter.cpython-314.pyc)
- [modules/scripting/src/__pycache__/infrastructure_psdtools_adapter.cpython-311.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/infrastructure_psdtools_adapter.cpython-311.pyc)
- [modules/scripting/src/__pycache__/infrastructure_psdtools_adapter.cpython-314.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/infrastructure_psdtools_adapter.cpython-314.pyc)
- [modules/scripting/src/__pycache__/root_scripting_container.cpython-311.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/root_scripting_container.cpython-311.pyc)
- [modules/scripting/src/__pycache__/root_scripting_container.cpython-314.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/root_scripting_container.cpython-314.pyc)
- [modules/scripting/src/__pycache__/surface_scripting_command.cpython-314.pyc](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/__pycache__/surface_scripting_command.cpython-314.pyc)
- [modules/scripting/src/agent_scripting_orchestrator.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/agent_scripting_orchestrator.py)
- [modules/scripting/src/capabilities_layer_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py)
- [modules/scripting/src/capabilities_narrative_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_narrative_pipeline.py)
- [modules/scripting/src/capabilities_output_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_output_pipeline.py)
- [modules/scripting/src/capabilities_timeline_pipeline.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_timeline_pipeline.py)
- [modules/scripting/src/capabilities_validation.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_validation.py)
- [modules/scripting/src/infrastructure_psdtools_adapter.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py)
- [modules/scripting/src/root_scripting_container.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/root_scripting_container.py)
- [modules/scripting/src/surface_scripting_command.py](file:///home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py)
- [modules/shared/src/common/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/__init__.py)
- [modules/shared/src/common/contract_animator_port_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_animator_port_protocol.py)
- [modules/shared/src/common/taxonomy_base_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_event.py)
- [modules/shared/src/common/taxonomy_base_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_vo.py)
- [modules/shared/src/common/taxonomy_camera_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_camera_vo.py)
- [modules/shared/src/common/taxonomy_common_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_common_vo.py)
- [modules/shared/src/common/taxonomy_config_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_config_vo.py)
- [modules/shared/src/common/taxonomy_document_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_document_vo.py)
- [modules/shared/src/common/taxonomy_layer_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_layer_entity.py)
- [modules/shared/src/common/taxonomy_layer_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_layer_vo.py)
- [modules/shared/src/common/taxonomy_world_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_world_entity.py)
- [modules/shared/src/scripting/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/__init__.py)
- [modules/shared/src/scripting/contract_layer_analyzer_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_analyzer_protocol.py)
- [modules/shared/src/scripting/contract_layer_classifier_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py)
- [modules/shared/src/scripting/contract_narrative_resolver_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py)
- [modules/shared/src/scripting/contract_psd_reader_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_psd_reader_port.py)
- [modules/shared/src/scripting/contract_scripting_aggregate.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_aggregate.py)
- [modules/shared/src/scripting/contract_scripting_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py)
- [modules/shared/src/scripting/contract_timeline_builder_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_timeline_builder_protocol.py)
- [modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_constant.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_constant.py)
- [modules/shared/src/scripting/taxonomy_scripting_decision_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_decision_event.py)
- [modules/shared/src/scripting/taxonomy_scripting_error.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_error.py)
- [modules/shared/src/scripting/taxonomy_scripting_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_event.py)
- [modules/shared/src/scripting/taxonomy_scripting_psd_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_psd_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_shared_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_shared_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_temperament_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_temperament_event.py)
- [modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_temperament_vo.py)
- [modules/shared/src/scripting/taxonomy_scripting_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_vo.py)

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
requires-python = ">=3.9"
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

## File: modules/scripting/src/__pycache__/__init__.cpython-311.pyc

```python
�

    9vOjq  �                   �:   � d Z ddlmZmZ ddlmZ ddlmZ g d�ZdS )u+   Scripting module — AES-compliant exports.�   )�
analyze_layer�classify_layer)�plan_narrative_from_layers)�create_timeline)r   r   r   r   N)	�__doc__�capabilities_layer_pipeliner   r   �capabilities_narrative_pipeliner   �capabilities_timeline_pipeliner   �__all__� �    �!modules/scripting/src/__init__.py�<module>r      s\   �� 1� 1� F� F� F� F� F� F� F� F� G� G� G� G� G� G� ;� ;� ;� ;� ;� ;�� � ���r
   
```

---

## File: modules/scripting/src/__pycache__/__init__.cpython-314.pyc

```python
+
    �]Oj�  �                   �F   � R t ^RIHtHt ^RIHt ^RIHt ^RIH	t	 . ROt
R# )u+   Scripting module — AES-compliant exports.)�
analyze_layer�classify_layer)�plan_narrative_from_layers)�create_timeline)�
save_manifestN)r   r   r   r   r   )�__doc__�capabilities_layer_pipeliner   r   �capabilities_narrative_pipeliner   �capabilities_timeline_pipeliner   �capabilities_output_pipeliner   �__all__� �    �!modules/scripting/src/__init__.py�<module>r      s   �� 1� F� G� ;� 7��r   
```

---

## File: modules/scripting/src/__pycache__/agent_scripting_orchestrator.cpython-311.pyc

```python
�

    v_OjF
  �                   �   � d Z ddlmZmZ ddlmZ ddlmZ ddlm	Z	 ddl
mZ ddlm
Z
 ddlmZ dd	lmZmZmZmZmZmZ dd
lmZ ddlmZ  G d� d
e�  �        ZdS )u?   Scripting agent orchestrator — implements ScriptingAggregate.�    )�List�Optional)�classify_layer)�plan_narrative_from_layers)�create_timeline)�
save_manifest)�PsdInputPort)�ScriptingAggregate)�LayerClassificationVO�ManifestPathVO�
PsdFilePathVO�	PsdInfoVO�ProjectKeyVO�TimelineConfigVO)�VisualLayer)�Timelinec                   �  � e Zd ZdZdd�Z	 ddee         ddfd�Z	 ddedee	         de
e         fd	�Zd
e
e         de
e
         fd�Z e�   �         fd
e
e         dedefd
�Z	 dd
e
e         dee	         defd�Zdededefd�Zdedefd�ZdS )�ScriptingAgentz%Orchestrator for scripting workflows.�returnNc                 �   � d | _         d S �N��_psd_input_port)�selfs    �5modules/scripting/src/agent_scripting_orchestrator.py�__init__zScriptingAgent.__init__   s   � �7;�����    �psd_input_portc                 �   � || _         d S r   r   )r   r   �kwargss      r   �wirezScriptingAgent.wire   s   � �  .����r   �
_file_path�_optionsc                 ��   � g }| j         �;	 t          | j         �                    |�  �        �  �        }n# t          $ r g }Y nw xY wt	          |dd��  �         t          |�  �         d� |D �   �         S )N�   �PSDTL��fps�project_keyc                 �<   � g | ]}t          |t          �  �        �|��S � )�
isinstancer   )�.0�layers     r   �
<listcomp>z,ScriptingAgent.parse_psd.<locals>.<listcomp>1   s'   � �L�L�L�%�Z��{�-K�-K�L��L�L�Lr   )r   �list�load_psd�	Exceptionr   r   )r   r"   r#   �layerss       r   �	parse_psdzScriptingAgent.parse_psd$   s�   � �
  "����+�
��d�2�;�;�J�G�G�H�H����� 
� 
� 
�����
����"�6�r�w�G�G�G�G������L�L�6�L�L�L�Ls   �'3 �A�A�_layersc           	      �   � g }|D ]K}t          |�  �        }|�                    t          |j        |j        |j        |j        ��  �        �  �         �L|S )N)�category�reveal_style�reason�	direction)r   �appendr   r7   r8   r9   r:   )r   r5   �resultsr.   �classifications        r   �classify_layerszScriptingAgent.classify_layers3   sq   � � 02��� 		� 		�E�+�E�2�2�N��N�N�%�+�4�!/�!<�)�0�,�6�	� � �
� 
� 
� 
� �r   �_project_keyc                 �J   � t          t          |�  �        d|j        ��  �        S )Nr%   r'   )r   r0   �value)r   r5   r?   s      r   �plan_narrativezScriptingAgent.plan_narrativeC   s+   � � *���M�M�r�|�/A�
� 
� 
� 	
r   �_configc                 �>   � t          t          |�  �        |��  �        S )N)�config)r   r0   )r   r5   rC   s      r   �generate_timelinez ScriptingAgent.generate_timelineJ   s   � �
 �t�G�}�}�W�=�=�=�=r   �	_timeline�_output_pathc                 �L   � t          ||j        �  �        }t          |��  �        S )N)rA   )r   rA   r   )r   rG   rH   �writtens       r   �generate_manifestz ScriptingAgent.generate_manifestQ   s'   � �  �	�<�+=�>�>���G�,�,�,�,r   c                 �   � | j         �9	 | j         �                    |�  �        S # t          $ r t          �   �         cY S w xY wt          �   �         S r   )r   �get_psd_infor2   r   )r   r"   s     r   �validate_psdzScriptingAgent.validate_psdW   s\   � ���+�
#��+�8�8��D�D�D��� 
#� 
#� 
#� �{�{�"�"�"�
#�����{�{�s   �# �>�>)r   Nr   )�__name__�
__module__�__qualname__�__doc__r   r   r	   r!   r
   r   r   r   r4   r   r>   r   �objectrB   r   rF   r   rK   r   rN   r+   r   r   r   r      s�  � � � � � �/�/�<� <� <� <� 8<�.� .�&�|�4�.�	
�.� .� .� .� 04�
M� 
M�!�
M� �+�,�
M� 
�k�	�	
M� 
M� 
M� 
M���K�(��	
�#�	$�� � � �" HT�|�~�~�
� 
��K�(�
�8D�
�	�
� 
� 
� 
� /3�>� >��k�"�>� �*�+�>� 
�	>� >� >� >�-�!�-�1?�-�	�-� -� -� -��}� �� � � � � � r   r   N)rR   �typingr   r   �1modules.scripting.src.capabilities_layer_pipeliner   �5modules.scripting.src.capabilities_narrative_pipeliner   �4modules.scripting.src.capabilities_timeline_pipeliner   �2modules.scripting.src.capabilities_output_pipeliner   �5modules.shared.src.scripting.contract_psd_reader_portr	   �9modules.shared.src.scripting.contract_scripting_aggregater
   �6modules.shared.src.scripting.taxonomy_scripting_psd_vor   r   r
   r   r   r   �/modules.shared.src.common.taxonomy_layer_entityr   �9modules.shared.src.scripting.taxonomy_scripting_shared_vor   r   r+   r   r   �<module>r^      sT  �� E� E� !� !� !� !� !� !� !� !� L� L� L� L� L� L�� � � � � � Q� P� P� P� P� P� L� L� L� L� L� L� N� N� N� N� N� N� X� X� X� X� X� X�� � � � � � � � � � � � � � � � H� G� G� G� G� G� N� N� N� N� N� N�D� D� D� D� D�'� D� D� D� D� Dr   
```

---

## File: modules/scripting/src/__pycache__/agent_scripting_orchestrator.cpython-314.pyc

```python
+
    v_OjF
  �                   �   � R t ^ RIHtHt ^ RIHt ^ RIHt ^ RIH	t	 ^ RI
Ht ^ RIH
t
 ^ RIHt ^ RIHtHtHtHtHtHt ^ R	IHt ^ R
IHt  ! R R]4      tR
# )u?   Scripting agent orchestrator — implements ScriptingAggregate.)�List�Optional)�classify_layer)�plan_narrative_from_layers)�create_timeline)�
save_manifest)�PsdInputPort)�ScriptingAggregate)�LayerClassificationVO�ManifestPathVO�
PsdFilePathVO�	PsdInfoVO�ProjectKeyVO�TimelineConfigVO)�VisualLayer)�Timelinec                   ��   a � ] tR t^t o RtV 3R lR ltRV 3R lR lltRV 3R lR lltV 3R	 lR
 lt]	! 4       3V 3R lR llt
RV 3R
 lR lltV 3R lR ltV 3R lR lt
RtV tR# )�ScriptingAgentz%Orchestrator for scripting workflows.c                �   <� V ^8�  d   QhRR/# )�   �returnN� )�format�
__classdict__s   "��5modules/scripting/src/agent_scripting_orchestrator.py�__annotate__�ScriptingAgent.__annotate__   s   �� � <� <�$� <�    c                �   � R V n         R # �N��_psd_input_port)�selfs   &r   �__init__�ScriptingAgent.__init__   s
   � �7;��r   Nc                �4   <� V ^8�  d   QhRS[ S[,          RR/# )r   �psd_input_portr   N)r   r   )r   r   s   "�r   r   r      s"   �� � .� .�&�|�4�.�	
�.r   c                �   � Wn         R # r   r    )r"   r&   �kwargss   &&,r   �wire�ScriptingAgent.wire   s
   � �  .�r   c                �L   <� V ^8�  d   QhRS[ RS[S[,          RS[S[,          /# )r   �
_file_path�_optionsr   )r   r   r   r   r   )r   r   s   "�r   r   r   $   s9   �� � 
M� 
M�!�
M� �+�,�
M� 
�k�	�	
Mr   c                �"  � . pV P                   e&    \        V P                   P                  V4      4      p\	        V^RR7       \        V4       V Uu. uF  p\
        V\        4      '       g   K  VNK  	  up#   \         d    . p LRi ; iu upi )N�PSDTL��fps�project_key)r!   �list�load_psd�	Exceptionr   r   �
isinstancer   )r"   r,   r-   �layers�layers   &&&  r   �	parse_psd�ScriptingAgent.parse_psd$   s�   � �
  "�����+�
��d�2�2�;�;�J�G�H�� 	#�6�r�w�G����#)�L�6�%�Z��{�-K���6�L�L��	 � 
���
�� Ms   �$A9 �B�0B�9
B	�B	c                �F   <� V ^8�  d   QhRS[ S[,          RS[ S[,          /# )r   �_layersr   )r   r   r
   )r   r   s   "�r   r   r   3   s(   �� � � ��K�(��	
�#�	$�r   c           
     �   � . pV FT  p\        V4      pVP                  \        VP                  VP                  VP
                  VP                  R 7      4       KV  	  V# ))�category�reveal_style�reason�	direction)r   �appendr
   r>   r?   r@   rA   )r"   r<   �resultsr8   �classifications   &&   r   �classify_layers�ScriptingAgent.classify_layers3   s\   � � 02���E�+�E�2�N��N�N�%�+�4�4�!/�!<�!<�)�0�0�,�6�6�	�
� � �r   c                �<   <� V ^8�  d   QhRS[ S[,          RS[RS[/# )r   r<   �_project_keyr   )r   r   r   �object)r   r   s   "�r   r   r   C   s*   �� � 
� 
��K�(�
�8D�
�	�
r   c                �D   � \        \        V4      ^VP                  R7      # )�   r0   )r   r3   �value)r"   r<   rH   s   &&&r   �plan_narrative�ScriptingAgent.plan_narrativeC   s"   � � *���M�r�|�/A�/A�
� 	
r   c                �L   <� V ^8�  d   QhRS[ S[,          RS[S[,          RS[/# )r   r<   �_configr   )r   r   r   r   r   )r   r   s   "�r   r   r   J   s4   �� � >� >��k�"�>� �*�+�>� 
�	>r   c                �.   � \        \        V4      VR 7      # ))�config)r   r3   )r"   r<   rP   s   &&&r   �generate_timeline� ScriptingAgent.generate_timelineJ   s   � �
 �t�G�}�W�=�=r   c                �,   <� V ^8�  d   QhRS[ RS[RS[/# )r   �	_timeline�_output_pathr   )r   r   )r   r   s   "�r   r   r   Q   s%   �� � -� -�!�-�1?�-�	�-r   c                �D   � \        WP                  4      p\        VR 7      # ))rL   )r   rL   r   )r"   rV   rW   �writtens   &&& r   �generate_manifest� ScriptingAgent.generate_manifestQ   s   � �  �	�+=�+=�>���G�,�,r   c                �&   <� V ^8�  d   QhRS[ RS[/# )r   r,   r   )r   r
   )r   r   s   "�r   r   r   W   s   �� � � �}� �� r   c                �   � V P                   e    V P                   P                  V4      # \        4       #   \         d    \        4       u # i ; ir   )r!   �get_psd_infor5   r
   )r"   r,   s   &&r   �validate_psd�ScriptingAgent.validate_psdW   sM   � ����+�
#��+�+�8�8��D�D� �{��� � 
#� �{�"�
#�s   �5 �A
�A
r    r   )�__name__�
__module__�__qualname__�__firstlineno__�__doc__r#   r)   r9   rE   r   rM   rS   rZ   r_   �__static_attributes__�__classdictcell__)r   s   @r   r   r      sc   �� � �/�<� <�.� .�

M� 
M�� �" HT�~�
� 
�>� >�-� -�� r   r   N)re   �typingr   r   �1modules.scripting.src.capabilities_layer_pipeliner   �5modules.scripting.src.capabilities_narrative_pipeliner   �4modules.scripting.src.capabilities_timeline_pipeliner   �2modules.scripting.src.capabilities_output_pipeliner   �5modules.shared.src.scripting.contract_psd_reader_portr   �9modules.shared.src.scripting.contract_scripting_aggregater	   �6modules.shared.src.scripting.taxonomy_scripting_psd_vor
   r   r   r
   r   r   �/modules.shared.src.common.taxonomy_layer_entityr   �9modules.shared.src.scripting.taxonomy_scripting_shared_vor   r   r   r   r   �<module>rr      sD   �� E� !� L�� Q� L� N� X�� � H� N�D�'� Dr   
```

---

## File: modules/scripting/src/__pycache__/capabilities_layer_pipeline.cpython-311.pyc

```python
�

    _KOjZ  �                  �
  � d Z ddlmZ ddlmZ ddlmZmZmZm	Z	m
Z
 ddlmZ ddl
mZmZmZ ddlmZmZmZmZmZmZmZ ddlmZ eZd5d
�Zd6d�Zd7d�Zd8d�Zd9d�Z d:d�Z!d;d"�Z"d<d%�Z#d=d&�Z$d>d'�Z%d?d(�Z&d@d,�Z'dAd/�Z(dBd1�Z)dCd3�Z*d4S )Dz�
Layer Pipeline Module

Responsibilities:
- PSD layer classification
- Layer analysis and orientation/path direction
- Hierarchy analysis
- PSD input validation
- Duration estimation
�    )�annotations)�List)�BACKGROUND_COVERAGE_THRESHOLD�!HORIZONTAL_ASPECT_RATIO_THRESHOLD�MAX_DURATION�MIN_DURATION�VERTICAL_ASPECT_RATIO_THRESHOLD)�
RevealStyleVO)�LayerClassification�Orientation�
PathDirection)�ClassificationResult�LayerEntity�	ResultBox�Err�Ok�HierarchyResult�SequencingStrategy)�VisualLayer�layer�
'VisualLayer'�return�'ClassificationResult'c                �^  � d}| j         j        | j         j        z  }|dk    r||z  nd}| j        j        dk    r'|t
          k    rt
          dt          j        d��  �        S | j         j        dk    r�| j         j        dk    r�| j         j        | j         j        z  }|t          k    r+t
          | j
        j        t          j        d|d�d���  �        S |t          k     r.t
          | j
        j        t          j        d	d
|z  d�d���  �        S t
          | j
        j        t          j        dd
��  �        S )N� � r   �
BACKGROUNDz%Background layer (z=0, >80% coverage))�category�reveal_style�reasonzHorizontal texture (aspect z.1fz:1)zVertical texture (aspect 1:�   �)zStandard element�top)r   r   r   �	direction)�bounds�width�height�z_layer�valuer   r   �
ActionType�NONEr   �name�display_name�BRUSHr	   �DRAG)r   �canvas_area�
layer_area�layer_coverage�aspect_ratios        �V/home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py�classify_layerr4   .   s[  � ��K���#�e�l�&9�9�J�1<�q���Z�+�-�-�a�N��}��a���N�5R�$R�$R�#�!�#��:�
� 
� 
� 	
� 
�|��A���%�,�"5��"9�"9��|�)�E�L�,?�?���;�;�;�'���0�'�-�J�\�J�J�J�J�� � � 
�
 �9�9�9�'���0�'�-�L�Q��5E�L�L�L�L�� � � 
�  ���(��_�!��	� � � �    r   r   c                �   � | j         j        }| j         j        }||k    rt          j        S ||k    rt          j        S t          j        S �N)r$   r%   r&   r   �
HORIZONTAL�VERTICAL�SQUARE)r   r%   r&   s      r3   �get_orientationr;   U   sC   � ��L��E�
�\�
 �F��v�~�~��%�%�	�%����#�#��!�!r5   �orientation�action_typer)   r
   c                �   � | t           j        t           j        fv }|t          j        k    r|rt
          j        nt
          j        S |rt
          j        nt
          j        S r7   )r   r8   r:   r)   r.   r
   r9   )r<   r=   �
is_horizontals      r3   �get_path_directionr@   a   sR   � �  �K�$:�K�<N�#O�O�M��j�o�%�%�)6�T�}�%�%�M�<T�T�+8�T�}�'�'�m�>T�Tr5   �layers�list[LayerEntity]c                �&   � t          | d� ��  �        S )Nc                �   � | j         j        S r7   )�z_indexr(   )r   s    r3   �<lambda>z(sort_layers_by_z_index.<locals>.<lambda>m   s   � �E�M�,?� r5   )�key)�sorted�rA   s    r3   �sort_layers_by_z_indexrJ   l   s   � ��&�?�?�@�@�@�@r5   �List[VisualLayer]c                �   � d� | D �   �         S )Nc                �   � g | ]}|�|��S r7   � ��.0r   s     r3   �
<listcomp>z'validate_psd_layers.<locals>.<listcomp>q   s   � �;�;�;�e��):�E�):�):�):r5   rN   rI   s    r3   �validate_psd_layersrR   p   s   � �;�;�v�;�;�;�;r5   r   �floatc                �n   � d}| j         j        | j         j        z  }|dk    rt          d||z  �  �        ndS )Nr   r   �      �?�        )r$   r%   r&   �min)r   r/   r0   s      r3   �calculate_complexityrX   t   s=   � ��K���#�e�l�&9�9�J�1<�q���3�s�J��,�-�-�-�c�Ir5   �canvas_width�int�
canvas_height�'LayerAnalysis'c           	     ��   � | j         j        | j         j        z  }||z  }|dk    r||z  nd}t          | j        t          | �  �        t
          | ||�  �        t          |d�  �        ��  �        S )Nr   rV   �   )�layer_idr<   �duration�
area_ratio)r$   r%   r&   �
LayerAnalysis�idr;   �calculate_duration�round)r   rY   r[   r0   r/   ra   s         r3   �
analyze_layerrf   z   s|   � � ��#�e�l�&9�9�J���.�K�-8�1�_�_��k�)�)�#�J����#�E�*�*�#�E�<��G�G���Q�'�'�	� � � r5   �
list[dict]r   c           
     ��   � | st          d�  �        S d� | D �   �         }d� | D �   �         }t          t          t          | �  �        t          |�  �        t          |�  �        t	          | �  �        ��  �        �  �        S )NzNo layers found in documentc                �<   � g | ]}|�                     d �  �        �|��S ��	parent_id��getrO   s     r3   rQ   z+analyze_layer_hierarchy.<locals>.<listcomp>�   s)   � �O�O�O�U��	�	�+�0F�0F�0N�5�0N�0N�0Nr5   c                �<   � g | ]}|�                     d �  �        �|��S rj   rl   rO   s     r3   rQ   z+analyze_layer_hierarchy.<locals>.<listcomp>�   s)   � �T�T�T�e����;�1G�1G�1S�E�1S�1S�1Sr5   )�total_layers�root_layers�child_layers�	max_depth)r   r   r   �len�_calculate_max_depth)rA   rp   rq   s      r3   �analyze_layer_hierarchyru   �   s�   � �� 2��0�1�1�1�O�O�f�O�O�O�K�T�T�v�T�T�T�L�
���V����K�(�(��\�*�*�*�6�2�2�		
� 	
� 	
�� � r5   c                ��   � | sdS d� | D �   �         }d}|D ]M}d}|}|�                     |�  �        �"|dz
  }||         }|�                     |�  �        �"t          ||�  �        }�N|dz   S )Nr   c                �`   � i | ]+}|�                     d �  �        |�                     d�  �        ��,S )rc   rk   rl   rO   s     r3   �
<dictcomp>z(_calculate_max_depth.<locals>.<dictcomp>�   s0   � �K�K�K�5�u�y�y�����	�	�+� 6� 6�K�K�Kr5   r    )rm   �max)rA   �parentsrr   r_   �depth�currents         r3   rt   rt   �   s�   � �� ��q�K�K�F�K�K�K�G��I�� *� *�������k�k�'�"�"�.��Q�J�E��g�&�G� �k�k�'�"�"�.� �	�5�)�)�	�	��q�=�r5   c                �l   � | t           j        k    rt          S | t           j        k    rt          S t
          S r7   )r)   r.   �
DRAG_DURATIONr-   �BRUSH_DURATION�
FADE_DURATION)r=   s    r3   �get_duration_for_actionr�   �   s/   � ��j�o�%�%���	�
�(�	(�	(����r5   c                ��   � | j         j        | j         j        z  }||z  }|dk    rt          S t	          d||z  �  �        }t          |t
          t          z
  z  z   }t
          |d�  �        S )Nr   rU   �   )r$   r%   r&   r   rW   r   re   )r   rY   r[   r0   r/   �ratior`   s          r3   rd   rd   �   sk   � � ��#�e�l�&9�9�J���.�K��a�������Z�+�-�.�.�E��u��|�(C�D�E�H���1���r5   �layer_count�strategyr   c                �   � t           t          z   dz  }|t          j        k    rt          |z   t
          z   S t          | |t          z   z  z   t
          z   S )Nr�   )r~   r   r   �PARALLEL�INTRO_DURATION�OUTRO_DURATION�
HOLD_DURATION)r�   r�   �avg_durations      r3   �estimate_durationr�   �   sT   � �!�N�2�a�7�L��%�.�.�.���,�~�=�=� 
��\�M�9�:�
;��
�	
r5   �current_time�intro_durationc                �*   � | t           j        k    r|S |S r7   )r   r�   )r�   r�   r�   s      r3   �calculate_start_timer�   �   s   � � �%�.�.�.����r5   � dict[str, 'LayerClassification']c                �   � d� | D �   �         S )Nc                �8   � i | ]}|j         t          |�  �        ��S rN   )rc   r4   rO   s     r3   rx   z'classify_all_layers.<locals>.<dictcomp>�   s$   � �@�@�@��E�H�n�U�+�+�@�@�@r5   rN   rI   s    r3   �classify_all_layersr�   �   s   � �@�@��@�@�@�@r5   �list['LayerAnalysis']c                �$   ��� ��fd�| D �   �         S )Nc                �2   �� g | ]}t          |���  �        ��S rN   )rf   )rP   r   r[   rY   s     ��r3   rQ   z"analyze_layers.<locals>.<listcomp>�   s%   �� �R�R�R�%�M�%��}�=�=�R�R�Rr5   rN   )rA   rY   r[   s    ``r3   �analyze_layersr�   �   s$   ��� � S�R�R�R�R�6�R�R�R�Rr5   N)r   r   r   r   )r   r   r   r   )r<   r   r=   r)   r   r
   )rA   rB   r   rB   )rA   rK   r   rK   )r   r   r   rS   )r   r   rY   rZ   r[   rZ   r   r\   )rA   rg   r   r   )rA   rg   r   rZ   )r=   r)   r   rS   )r   r   rY   rZ   r[   rZ   r   rS   )r�   rZ   r�   r   r   rS   )r�   r   r�   rS   r�   rS   r   rS   )rA   rB   r   r�   )rA   rB   rY   rZ   r[   rZ   r   r�   )+�__doc__�
__future__r   �typingr   �8modules.shared.src.scripting.taxonomy_scripting_constantr   r   r   r   r	   �6modules.shared.src.scripting.taxonomy_scripting_psd_vor
   �<modules.shared.src.scripting.taxonomy_scripting_narrative_vor   r   r
   �8modules.shared.src.scripting.contract_scripting_protocolr   r   r   r   r   r   r   �/modules.shared.src.common.taxonomy_layer_entityr   r)   r4   r;   r@   rJ   rR   rX   rf   ru   rt   r�   rd   r�   r�   r�   r�   rN   r5   r3   �<module>r�      s�  ��	� 	� #� "� "� "� "� "� � � � � � �� � � � � � � � � � � � � � Q� P� P� P� P� P�� � � � � � � � � �
� � � � � � � � � � � � � � � � � � H� G� G� G� G� G�
�
�!� !� !� !�N	"� 	"� 	"� 	"�U� U� U� U�A� A� A� A�<� <� <� <�J� J� J� J�� � � �$� � � �"� � � �$� � � �� � � �

� 

� 

� 

�� � � �A� A� A� A�S� S� S� S� S� Sr5   
```

---

## File: modules/scripting/src/__pycache__/capabilities_layer_pipeline.cpython-314.pyc

```python
+
    _KOjZ  �                  �F  � R t ^ RIHt ^ RIHt ^ RIHtHtHtH	t	H
t
 ^ RIHt ^ RI
HtHtHt ^ RIHtHtHtHtHtHtHt ^ RIHt ]tR R	 ltR
 R ltR R
 ltR R ltR R lt R R lt!R R lt"R R lt#R R lt$R R lt%R R lt&R R lt'R  R! lt(R" R# lt)R$ R% lt*R&# )'z�
Layer Pipeline Module

Responsibilities:
- PSD layer classification
- Layer analysis and orientation/path direction
- Hierarchy analysis
- PSD input validation
- Duration estimation
)�annotations)�List)�BACKGROUND_COVERAGE_THRESHOLD�!HORIZONTAL_ASPECT_RATIO_THRESHOLD�MAX_DURATION�MIN_DURATION�VERTICAL_ASPECT_RATIO_THRESHOLD)�
RevealStyleVO)�LayerClassification�Orientation�
PathDirection)�ClassificationResult�LayerEntity�	ResultBox�Err�Ok�HierarchyResult�SequencingStrategy)�VisualLayerc               �    � V ^8�  d   QhRRRR/# )�   �layerz
'VisualLayer'�returnz'ClassificationResult'� )�formats   "�V/home/raka/Projects/psd-timelapse/modules/scripting/src/capabilities_layer_pipeline.py�__annotate__r   .   s   � � !� !�-� !�,B� !�    c                �L  � RpV P                   P                  V P                   P                  ,          pV^ 8�  d	   W!,          M^ pV P                  P                  ^ 8X  d(   V\
        8�  d   \
        R\        P                  RR7      # V P                   P                  ^ 8�  d�   V P                   P                  ^ 8�  d�   V P                   P                  V P                   P                  ,          pV\        8�  d6   \
        V P                  P                  \        P                  RVR
 R2R7      # V\        8  d=   \
        V P                  P                  \        P                  R^V,          R
 R2R7      # \
        V P                  P                  \        P                  R	R
R7      # )
�  �
BACKGROUNDz%Background layer (z=0, >80% coverage))�category�reveal_style�reasonzHorizontal texture (aspect z.1fz:1)zVertical texture (aspect 1:�)zStandard element�top)r!   r"   r#   �	direction� � )�bounds�width�height�z_layer�valuer   r
   �
ActionType�NONEr   �name�display_name�BRUSHr   �DRAG)r   �canvas_area�
layer_area�layer_coverage�aspect_ratios   &    r   �classify_layerr7   .   sR  � ��K����#�#�e�l�l�&9�&9�9�J�1<�q��Z�-�a�N��}�}���a��N�5R�$R�#�!�#���:�
� 	
� 
�|�|���A��%�,�,�"5�"5��"9��|�|�)�)�E�L�L�,?�,?�?���;�;�'����0�0�'�-�-�4�\�#�4F�c�J�� 
�
 �9�9�'����0�0�'�-�-�4�Q��5E�c�4J�!�L�� 
�  ����(�(��_�_�!��	� r   c               �    � V ^8�  d   QhRRRR/# )r   r   r   r   r   r   )r   s   "r   r   r   U   s   � � 	"� 	"�;� 	"�;� 	"r   c                ��   � V P                   P                  pV P                   P                  pW8�  d   \        P                  # W!8�  d   \        P
                  # \        P                  # �N)r(   r)   r*   r   �
HORIZONTAL�VERTICAL�SQUARE)r   r)   r*   s   &  r   �get_orientationr>   U   sN   � ��L�L���E�
�\�\�
 �
 �F��~��%�%�%�	���#�#�#��!�!�!r   c               �$   � V ^8�  d   QhRRRRRR/# )r   �orientationr   �action_typer-   r   r   r   )r   s   "r   r   r   a   s)   � � U� U��U�+5�U��Ur   c                �  � V \         P                  \         P                  39   pV\        P                  8X  d)   V'       d   \
        P                  # \
        P                  # V'       d   \
        P                  # \
        P                  # r:   )r   r;   r=   r-   r2   r   r<   )r@   rA   �
is_horizontals   && r   �get_path_directionrD   a   s]   � �  �K�$:�$:�K�<N�<N�#O�O�M��j�o�o�%�)6�}�%�%�T�M�<T�<T�T�+8�}�'�'�T�m�>T�>T�Tr   c               �    � V ^8�  d   QhRRRR/# )r   �layers�list[LayerEntity]r   r   )r   s   "r   r   r   l   s    � � A� A�#4� A�9J� Ar   c                �   � \        V R  R7      # )c                �.   � V P                   P                  # r:   )�z_indexr,   )r   s   &r   �<lambda>�(sort_layers_by_z_index.<locals>.<lambda>m   s   � �E�M�M�,?�,?r   )�key)�sorted)rF   s   &r   �sort_layers_by_z_indexrO   l   s   � ��&�?�@�@r   c               �    � V ^8�  d   QhRRRR/# )r   rF   zList[VisualLayer]r   r   )r   s   "r   r   r   p   s   � � <� <� 1� <�6G� <r   c                �:   � V  Uu. uF
  qf   K  VNK  	  up# u upi r:   r   �rF   r   s   & r   �validate_psd_layersrS   p   s   � �%�;�v�e�E�E�v�;�;��;s   ��c               �    � V ^8�  d   QhRRRR/# )r   r   r   r   �floatr   )r   s   "r   r   r   t   s   � � J� J�� J�� Jr   c                �   � RpV P                   P                  V P                   P                  ,          pV^ 8�  d   \        RW!,          4      # R# )r   �      �?�        r'   )r(   r)   r*   �min)r   r3   r4   s   &  r   �calculate_complexityrZ   t   s@   � ��K����#�#�e�l�l�&9�&9�9�J�1<�q��3�s�J�,�-�I�c�Ir   c               �(   � V ^8�  d   QhRRRRRRRR/# )r   r   r   �canvas_width�int�
canvas_heightr   z'LayerAnalysis'r   )r   s   "r   r   r   z   s,   � � � ���&)��:=���r   c           	     �  � V P                   P                  V P                   P                  ,          pW,          pV^ 8�  d	   W4,          MRp\        V P                  \        V 4      \
        WV4      \        V^4      R7      # )�    rX   )�layer_idr@   �duration�
area_ratio)r(   r)   r*   �
LayerAnalysis�idr>   �calculate_duration�round)r   r\   r^   r4   r3   rc   s   &&&   r   �
analyze_layerrh   z   sj   � � ���#�#�e�l�l�&9�&9�9�J��.�K�-8�1�_��)�#�J�����#�E�*�#�E��G���Q�'�	� r   c               �    � V ^8�  d   QhRRRR/# )r   rF   �
list[dict]r   r   r   )r   s   "r   r   r   �   s   � � � �J� �9� r   c           
     �H  � V '       g   \        R 4      # V  Uu. uF  qP                  R4      e   K  VNK  	  ppV  Uu. uF  qP                  R4      f   K  VNK  	  pp\        \        \	        V 4      \	        V4      \	        V4      \        V 4      R7      4      # u upi u upi )zNo layers found in document�	parent_id)�total_layers�root_layers�child_layers�	max_depth)r   �getr   r   �len�_calculate_max_depth)rF   r   rn   ro   s   &   r   �analyze_layer_hierarchyrt   �   s�   � ���0�1�1�&,�O�f�U�	�	�+�0F�5�5�f�K�O�'-�T�v�e���;�1G�E�E�v�L�T�
���V���K�(��\�*�*�6�2�		
�� �� P��Ts   �B�B�B�Bc               �    � V ^8�  d   QhRRRR/# )r   rF   rj   r   r]   r   )r   s   "r   r   r   �   s   � � � �� �� r   c                �  � V '       g   ^ # V  Uu/ uF#  qP                  R4      VP                  R4      bK%  	  pp^ pV F8  p^ pTpVP                  V4      e   V^,
          pW&,          pK&  \        W54      pK:  	  V^,           # u upi )r`   re   rl   )rq   �max)rF   r   �parentsrp   ra   �depth�currents   &      r   rs   rs   �   s�   � ���DJ�K�F�5�y�y����	�	�+� 6�6�F�G�K��I��������k�k�'�"�.��Q�J�E��&�G��	�)�	�
 � �q�=��� Ls   �)Bc               �    � V ^8�  d   QhRRRR/# )r   rA   r-   r   rU   r   )r   s   "r   r   r   �   s   � � � �� �� r   c                �z   � V \         P                  8X  d   \        # V \         P                  8X  d   \        # \
        # r:   )r-   r2   �
DRAG_DURATIONr1   �BRUSH_DURATION�
FADE_DURATION)rA   s   &r   �get_duration_for_actionr�   �   s.   � ��j�o�o�%���	�
�(�(�	(����r   c               �(   � V ^8�  d   QhRRRRRRRR/# )r   r   r   r\   r]   r^   r   rU   r   )r   s   "r   r   r   �   s,   � � � ���&)��:=��
�r   c                �  � V P                   P                  V P                   P                  ,          pW,          pV^ 8X  d   \        # \	        RW4,          4      p\        V\
        \        ,
          ,          ,           p\
        V^4      # )r`   rW   )r(   r)   r*   r   rY   r   rg   )r   r\   r^   r4   r3   �ratiorb   s   &&&    r   rf   rf   �   sh   � � ���#�#�e�l�l�&9�&9�9�J��.�K��a������Z�-�.�E��u��|�(C�D�E�H���1��r   c               �$   � V ^8�  d   QhRRRRRR/# )r   �layer_countr]   �strategyr   r   rU   r   )r   s   "r   r   r   �   s"   � � 

� 

�3� 

�2D� 

�� 

r   c                ��   � \         \        ,           ^,          pV\        P                  8X  d   \        V,           \
        ,           # \        W\        ,           ,          ,           \
        ,           # )r   )r}   r~   r   �PARALLEL�INTRO_DURATION�OUTRO_DURATION�
HOLD_DURATION)r�   r�   �avg_durations   && r   �estimate_durationr�   �   sR   � �!�N�2�a�7�L��%�.�.�.���,�~�=�=� 
��M�9�:�
;��
�	
r   c               �(   � V ^8�  d   QhRRRRRRRR/# )r   r�   r   �current_timerU   �intro_durationr   r   )r   s   "r   r   r   �   s,   � � � � ��05��GL��
�r   c                �4   � V \         P                  8X  d   V# V# r:   )r   r�   )r�   r�   r�   s   &&&r   �calculate_start_timer�   �   s   � � �%�.�.�.����r   c               �    � V ^8�  d   QhRRRR/# )r   rF   rG   r   z dict[str, 'LayerClassification']r   )r   s   "r   r   r   �   s    � � A� A� 1� A�6V� Ar   c                �V   � V  Uu/ uF  qP                   \        V4      bK  	  up# u upi r:   )re   r7   rR   s   & r   �classify_all_layersr�   �   s&   � �9?�@���H�H�n�U�+�+��@�@��@s   �&c               �(   � V ^8�  d   QhRRRRRRRR/# )r   rF   rG   r\   r]   r^   r   zlist['LayerAnalysis']r   )r   s   "r   r   r   �   s2   � � S� S��S�-0�S�AD�S��Sr   c                �D   � V  Uu. uF  p\        W1V4      NK  	  up# u upi r:   )rh   )rF   r\   r^   r   s   &&& r   �analyze_layersr�   �   s%   � � LR�R�6�%�M�%�}�=�6�R�R��Rs   �N)+�__doc__�
__future__r   �typingr   �8modules.shared.src.scripting.taxonomy_scripting_constantr   r   r   r   r   �6modules.shared.src.scripting.taxonomy_scripting_psd_vor	   �<modules.shared.src.scripting.taxonomy_scripting_narrative_vor
   r   r   �8modules.shared.src.scripting.contract_scripting_protocolr
   r   r   r   r   r   r   �/modules.shared.src.common.taxonomy_layer_entityr   r-   r7   r>   rD   rO   rS   rZ   rh   rt   rs   r�   rf   r�   r�   r�   r�   r   r   r   �<module>r�      s�   ��	� #� �� � Q�� �
� � � H�
�
�!�N	"�U�A�<�J��$�"�$��

��A�Sr   
```

---

## File: modules/scripting/src/__pycache__/capabilities_validation.cpython-311.pyc

```python
�

    ^Oj0  �                  �   � d Z ddlmZ ddlmZmZmZ ddlmZ ddl	m
Z
mZmZm
Z
mZmZmZmZmZmZmZmZmZmZ d"d
�Zd#d�Zd$d�Zd%d�Zd&d�Zd'd�Zd'd�Zd(d �Zd!S ))z�
Validation Module

Responsibilities:
- PSD compliance level resolution
- PSD integrity validation
- Plan/renderable integrity verification
- Module-level validation checks
�    )�annotations)�Dict�List�Tuple)�SCRIPTING_MODULE_NAME)�STATUS_ERROR�	STATUS_OK�ModuleValidationReport�PsdComplianceLevel�PsdIntegrityConstraints�PsdValidationResult�	ResultBox�Ok�Err�SpecPsdIntegrity�SpecRenderable�ValidationRule�ValidationRuleValue�	AssetType�raw�str�return�'PsdComplianceLevel'c                �  � | �                     �   �         �                    �   �         �                    dd�  �        �                    dd�  �        }	 t          |�                    �   �         �  �        S # t
          $ rD 	 t          |         cY S # t          $ r& t          t          t          �  �        �  �        cY cY S w xY ww xY w)N�-�_� )	�strip�upper�replacer   �lower�
ValueError�KeyError�next�iter)r   �
normalizeds     �0modules/scripting/src/capabilities_validation.py�resolve_compliance_levelr(   $   s�   � ������"�"�$�$�,�,�S�#�6�6�>�>�s�C�H�H�J�2�!�*�"2�"2�"4�"4�5�5�5��� 2� 2� 2�	2�%�j�1�1�1�1��� 	2� 	2� 	2���/�0�0�1�1�1�1�1�1�1�	2����2���s0   � A1 �1
B?�<B�B?�+B;�6B?�:B;�;B?�result�'PsdValidationResult'�boolc                �b   � t          | d�  �        sdS t          d� | j        D �   �         �  �        S )N�issuesFc              3  �d   K  � | ]+}t          |d d�  �        �                    �   �         dk    V � �,dS )�severity� �criticalN)�getattrr!   )�.0�issues     r'   �	<genexpr>z&has_critical_issues.<locals>.<genexpr>2   sP   � � � � � �AF���z�2�&�&�,�,�.�.�*�<�� � � � � �    )�hasattr�anyr-   �r)   s    r'   �has_critical_issuesr:   /   sI   � ��6�8�$�$� ��u�� � �JP�-�� � � � � r6   �intc                �N   � t          | d�  �        sdS t          | j        �  �        S )Nr-   r   )r7   �lenr-   r9   s    r'   �count_issuesr>   7   s)   � ��6�8�$�$� ��q��v�}���r6   �constraints�'PsdIntegrityConstraints'�spec�'SpecPsdIntegrity'c                ��   � d}g }| j         dk    r|j        sd}|�                    d�  �         t          ||rt          j        nt          j        |t          j        d���  �        S )NTr   FzInsufficient layer count)r-   �
asset_type)�is_valid�compliance_level�details)	�
min_layers�has_minimum_layers�appendr
   r   �STRICT�
NON_COMPLIANTr   �PSD)r?   rA   rE   r-   s       r'   �validate_psd_integrityrN   =   sz   � � �H��F����!�!�$�*A�!����
�
�0�1�1�1����.�+�2�2�
�
-�!���?�?�� � � r6   �rules�List['ValidationRuleValue']�	plan_spec�'SpecRenderable'�'ResultBox'c                ��   � | D ]R}t          |t          �  �        r;|�                    |�  �        s&t          t	          d|j        � ��  �        �  �        c S �St          t
          d�  �        �  �        S )NzValidation rule failed: zIntegrity verified)�
isinstancer   �validater   r   �namer   )rO   rQ   �rules      r'   �verify_plan_integrityrY   P   s{   � � � J� J���d�N�+�+� 	J�D�M�M�)�4L�4L� 	J��S�!G�D�I�!G�!G�H�H�I�I�I�I�I���R�,�-�-�.�.�.r6   �Tuple[str, str]c                 �t   � 	 ddl m}  t          | �  �        r	dt          fS n# t          $ r Y nw xY wdt
          fS )Nr   ��validate_psd_layers�validate_inputs)�1modules.scripting.src.capabilities_layer_pipeliner]   �callabler	   �ImportErrorr   r\   s    r'   �!_check_validate_inputs_importablerb   Z   su   � �
�	
� 	
� 	
� 	
� 	
� 	
� �'�(�(� 	2�%�y�1�1�	2��� 
� 
� 
���
���� 
�|�,�,s   �! �
.�.c                 �t   � 	 ddl m}  | rd| pdv r	dt          fS n# t          t          f$ r Y nw xY wdt
          fS )Nr   )�__doc__�Manifestr0   �manifest_compliance)�modules.scripting.srcrd   r	   ra   �AttributeErrorr   )�module_docstrings    r'   �_check_manifest_compliancerj   h   so   � �
�E�E�E�E�E�E�� 	6�
�/?�/E�2� F� F�)�9�5�5�����(� 
� 
� 
���
���� 
"�<�0�0s   � �.�.�'ModuleValidationReport'c                 �t  � g } i }t          �   �         \  }}|||<   |t          k    r| �                    t          � d��  �         t	          �   �         \  }}|||<   |t          k    r| �                    t          � d��  �         | rt          j        t          | |��  �        S t          j        t          |��  �        S )Nz : validate_inputs not importablez': missing Manifest section in docstring)�module_name�errors�checks)rm   ro   )rb   r   rJ   r   rj   r
   �failed�passed)rn   ro   �
check_name�statuss       r'   �validate_modulert   t   s�   � ��F��F�:�<�<��J���F�:��
�����
�
�.�P�P�P�Q�Q�Q�3�5�5��J���F�:��
�����
�
�.�W�W�W�X�X�X�
� 
�%�,�-���
� 
� 
� 	
� "�(�)��� � � r6   N)r   r   r   r   )r)   r*   r   r+   )r)   r*   r   r;   )r?   r@   rA   rB   r   r*   )rO   rP   rQ   rR   r   rS   )r   rZ   )r   rk   ) rd   �
__future__r   �typingr   r   r   �8modules.shared.src.scripting.taxonomy_scripting_constantr   �8modules.shared.src.scripting.contract_scripting_protocolr   r	   r
   r   r   r
   r   r   r   r   r   r   r   r   r(   r:   r>   rN   rY   rb   rj   rt   � r6   r'   �<module>rz      s�  ��� � #� "� "� "� "� "� $� $� $� $� $� $� $� $� $� $�� � � � � �� � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � �$2� 2� 2� 2�� � � �� � � �� � � �&/� /� /� /�-� -� -� -�	1� 	1� 	1� 	1�� � � � � r6   
```

---

## File: modules/scripting/src/__pycache__/infrastructure_psd_tools_adapter.cpython-314.pyc

```python
+
    _KOj�  �                   �   � R t ^ RIt^ RIHt ^ RIHtHt ^ RIHt ^ RIH	t	 ^RI
HtHtH
t
HtHtHtHtHtHtHtHtHtHtHt  ! R R]4      tR# )	ac  
Module: psd_tools_adapter.py

Tujuan:
    Implementasi PsdReaderPort menggunakan psd-tools.

Masalah:
    Integrasi layer PSD ke dalam domain aggregate (WorldEntity) memerlukan pemetaan struktur data yang kompleks.

Solusi:
    PsdToolsAdapter menangani pembukaan file, ekstraksi layer hierarchy, dan konversi ke LayerEntity dengan metadata yang sesuai.
N)�datetime)�Any�List)�uuid4)�PSDImage)�Angle�IdentityMetadata�IdentityStatus�LayerEntity�	LayerKind�Opacity�PersistentIdentity�PsdLayerInfo�
PsdReaderPort�
Resolution�	Transform�Uuid�Vector2�WorldEntityc                   �l   a � ] tR t^'t o RtV 3R lR ltV 3R lR ltV 3R lR ltV 3R lR	 ltR
t	V t
R# )�PsdToolsAdapterz 
Adapter for psd-tools library.
c                �&   <� V ^8�  d   QhRS[ RS[/# ��   �path�return)�strr   )�format�
__classdict__s   "��[/home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psd_tools_adapter.py�__annotate__�PsdToolsAdapter.__annotate__,   s   �� � #� #�� #�� #�    c                �D   � \        V4      p\        P                  ! V4      # )N)r   r   �open)�selfr   s   &&r   r$   �PsdToolsAdapter.open,   s   � ��4�y���}�}�T�"�"r"   c                �6   <� V ^8�  d   QhRS[ RS[S[,          /# )r   �handler   )r   r   r   )r   r   s   "�r   r    r!   0   s    �� � $� $�� $��l�);� $r"   c                �^   a� RV3R llo. pV F  pVP                  S! V^ 4      4       K  	  V# )ze
Extract layers while respecting hierarchy.
Provides a flattened list but adds full depth traversal.
c           
      �  <� . p\        V P                  V P                  V P                  V P                  \	        V P
                  R 4      '       d   V P
                  P                  M\
        V P
                  4      V P                  ^ ,          V P                  ^,          V P                  ^,          V P                  ^ ,          ,
          V P                  ^,          V P                  ^,          ,
          V R7
      p\        VRV4       VP                  V4       V P                  4       '       d(   V  F!  pVP                  S! WA^,           4      4       K#  	  V# )�name)
�idr+   �visible�opacity�
blend_mode�left�top�width�height�internal_handle�depth)r   r+   r-   r.   �hasattrr/   r   �bbox�setattr�append�is_group�extend)�layerr5   �infos�info�child�	_traverses   &&   �r   r@   �-PsdToolsAdapter.get_layers.<locals>._traverse7   s�   �� ��E���:�:��Z�Z��
�
��
�
��5�+�+�V�4�4� !�+�+�0�0���)�)�*��Z�Z��]��J�J�q�M��j�j��m�e�j�j��m�3��z�z�!�}�u�z�z�!�}�4� %�
�D� 
�D�'�5�)��L�L����~�~���"�E��L�L��5�!�)�!<�=� #��Lr"   )�    )r;   )r%   r(   �
all_layers�	top_layerr@   s   &&  @r   �
get_layers�PsdToolsAdapter.get_layers0   s6   �� �	�2 �
��I����i�	�1�5�6�  � �r"   c                �&   <� V ^8�  d   QhRS[ RS[ /# )r   �layer_handler   )r   )r   r   s   "�r   r    r!   V   s   �� � (� (�� (�� (r"   c                �"   � VP                  4       # )z(Extract PIL Image from the layer handle.)�	composite)r%   rH   s   &&r   �extract_layer_image�#PsdToolsAdapter.extract_layer_imageV   s   � ��%�%�'�'r"   c                �&   <� V ^8�  d   QhRS[ RS[/# r   )r   r   )r   r   s   "�r   r    r!   Z   s   �� � U� U�� U�� Ur"   c           
     �$  � V P                  V4      p\        \        \        4       4      \        P
                  P
                  V4      R\        P                  \        \        P                  ! 4       \        P                  ! 4       ^R7      R7      p\        VP                  VP                  R7      p\        W4R7      pV P!                  V4      pV EF(  p\"        P$                  ! VP&                  4      pVP(                  VP                  ^,          ,           p	VP*                  VP                  ^,          ,           p
\-        \/        W�4      \/        VP                  VP                  4      V\0        P2                  ! 4       \/        RR4      R7      pVP4                  P7                  4       '       d   \8        P:                  M\8        P<                  p\        \        \        4       4      VP>                  R\        P                  \        \        P                  ! 4       \        P                  ! 4       ^R7      R7      p
/ pR	pVP4                  P7                  4       '       g    V PA                  VP4                  4      pVe   W�R
&   \E        V
PF                  VP>                  VVVPH                  VPJ                  VP4                  P7                  4       VR7      pVe   \M        VR
V4       VPO                  V4       EK+  	  V#   \B         d    R	p L�i ; i)z>
High-level load method that returns a WorldEntity aggregate.
�world)�
created_at�
updated_at�version)�uuidr+   �category�status�metadata)r2   r3   )�identity�
resolutiong      �?)�position�sizer.   �rotation�scaler<   N�
image_data)�layer_idr+   �
layer_type�	transformr-   r/   r:   rV   )(r$   r
   r   r   �osr   �basenamer	   �ACTIVEr   r   �nowr   r2   r3   r   rE   r   �from_255r.   r0   r1   r   r   r   �zeror4   r:   r   �GROUP�PIXELr+   rK   �	Exceptionr
   rS   r-   r/   r8   �calculate_add_layer)r%   r   r(   rW   rX   rO   r=   r>   �
opacity_vo�center_x�center_yr`   �kind�layer_identity�layer_metadata�layer_image�entitys   &&               r   �load�PsdToolsAdapter.loadZ   sQ  � � ���4��� &��e�g�����!�!�$�'��!�(�(�%�#�<�<�>�h�l�l�n�a��
��  �f�l�l�6�=�=�I�
��X�E�� ����'���D� !�)�)�$�,�,�7�J��y�y�4�:�:��>�1�H��x�x�$�+�+��/�1�H�!� ��4��T�Z�Z����5�"������c�3�'��I� $(�#7�#7�#@�#@�#B�#B�	���	��� 
�
 0��%�'�]��Y�Y� �%�,�,�)�'�|�|�~�(�,�,�.�RS���N� .0�N��K��'�'�0�0�2�2�'�"&�":�":�4�;O�;O�"P�K� �&�/:�|�,� �'�,�,��Y�Y��#�����?�?��-�-�6�6�8�'�	�F� �&����k�:��%�%�f�-�q �t ���) !� '�"&�K�'�s   � K?�?
L�L� N)�__name__�
__module__�__qualname__�__firstlineno__�__doc__r$   rE   rK   rs   �__static_attributes__�__classdictcell__)r   s   @r   r   r   '   s5   �� � ��#� #�$� $�L(� (�U� Ur"   r   )rz   ra   r   �typingr   r   rS   r   �	psd_toolsr   �scripting_protocolr   r   r	   r
   r   r   r
   r   r   r   r   r   r   r   r   ru   r"   r   �<module>r�      s=   ��� 
� � � � �� � � �$H�m� Hr"   
```

---

## File: modules/scripting/src/__pycache__/infrastructure_psdtools_adapter.cpython-311.pyc

```python
�

    1vOj�_  �                   �  � d Z ddlZddlmZ ddlmZmZmZmZmZ ddl	m
Z
 ddlZddl
mZ ddlmZmZ ddlmZmZmZmZmZmZmZmZmZmZmZmZmZm Z m!Z!m"Z"m#Z#m$Z$ dd	l%m&Z&m'Z'm(Z(m)Z)m*Z*m+Z+m,Z,m-Z-m.Z.m/Z/ dd
l0m1Z1m2Z2m3Z3m4Z4m5Z5m6Z6 ddl7m8Z8m9Z9m:Z:m;Z;m<Z<m=Z=m>Z>m?Z?m@Z@mAZAmBZBmCZC ddlDmEZEmFZFmGZGmHZHmIZImJZJmKZKmLZL dd
lMmNZNmOZOmPZPmQZQmRZRmSZSmTZTmUZUmVZVmWZWmXZXmYZYmZZZm[Z[m\Z\m]Z]m^Z^m_Z_ ddl`maZa ddlbmcZc ddldmeZe ddlfmgZg ddlhmiZi ddljmkZk ddllmmZm ddlnmoZo ddlpmqZq ddlrmsZsmtZtmuZumvZvmwZw ddlxmyZy ddlhmzZz ddl{mZ| i de}j~        �de}j~        �de}j        �de}j�        �de}j�        �d e}j�        �d!e}j�        �d"e}j�        �d#e}j�        �d$e}j�        �d%e}j�        �d&e}j�        �d'e}j�        �d(e}j�        �d)e}j�        �d*e}j�        �d+e}j�        �e}j�        e}j�        e}j�        e}j�        e}j�        e}j�        e}j�        e}j�        e}j�        d,�	�Z� G d-� d.ee�e�  �        Z�dS )/a�  
Module: Adapter_PsdTools.py

Tujuan:
    Implementasi PsdInputPort menggunakan library psd-tools untuk parsing file PSD.

Masalah:
    PSD adalah format biner yang kompleks. Sistem perlu mengekstrak hierarki layer, blend mode, dan data gambar tanpa harus mengimplementasikan parser dari nol.

Solusi:
    AdapterPsdTools membungkus psd-tools untuk menyediakan ekstraksi layer tree, pemetaan blend mode ke domain enum, dan rasterisasi layer ke numpy.
�    N)�datetime)�Any�Dict�List�Optional�Tuple)�uuid4)�PSDImage)�PsdInputPort�
PsdReaderPort)�
PsdFilePathVO�
RevealStyleVO�LayerNameVO�ProjectKeyVO�ReasonVO�ErrorMessageVO�CoverageRatioVO�
AspectRatioVO�
CanvasWidthVO�CanvasHeightVO�LayerCountVO�
NarratorVO�ManifestPathVO�BackgroundLayerIdsVO�SequenceIndexVO�SegmentIdVO�DirectionVO�ScriptingModuleNameVO)
�NarrativePerspective�SimulationMode�NarrativeDecision�PlanningContext�SequencePlan�
TimelineValue�TransitionValue�RenderSegmentValue�HistoryEntry�DesignNarrative)�TemperamentStyle�SpeedProfile�HesitationProfile�
VariationMode�VariationProfile�AlgorithmicTemperament)�PSDParsedEvent�LayerAnalyzedEvent�TimelineGeneratedEvent�ScriptingFailedEvent�LayerClassifiedEvent�NarrativePlannedEvent�TimelineOrderedEvent�DecisionOverriddenEvent�TemperamentAppliedEvent�HesitationOccurredEvent�VariationAddedEvent�SpeedChangedEvent)�ScriptingError�PsdNotFoundError�
PsdParseError�LayerClassificationError�TimelinePlanningError�ValidationError�ProjectKeyError�ManifestGenerationError)�BRUSH_DURATION�
DRAG_DURATION�
FADE_DURATION�
HOLD_DURATION�INTRO_DURATION�OUTRO_DURATION�DEFAULT_ACTION_DURATION�MIN_DURATION�MAX_DURATION�SCRIPTING_MODULE_NAME�BACKGROUND_COVERAGE_THRESHOLD�!HORIZONTAL_ASPECT_RATIO_THRESHOLD�VERTICAL_ASPECT_RATIO_THRESHOLD�VIDEO_WIDTH�VIDEO_HEIGHT�FPS�MANIFEST_HEADER�PROJECT_KEY_PATTERN)�ScriptingAgent)�LayerClassifierProtocol)�VisualLayer)�	LayerName)�ZLayer)�LayerId)�WorldCoordinate)�WorldEntity)�CameraEntity)�EventPayload�
EventCategory�EventSource�
EventSeverity�ScriptingEventName)�Uuid)�ContentType)r   �norm�pass�darkzmul �idiv�lbrn�lite�scrnzdiv �lddgzadd �over�sLit�hLit�vLit�lLit�pLit)	�hMix�diff�smud�fsub�fdivzhue zsat �colrzlum c                   ��  � e Zd ZdZd� Zdedefd�Zdedefd�Z	de
defd�Zdede
e
         fd	�Z	 	 d/ded
e
e
         dee         dedd
f
d�Zdedededefd�Zdeeeeeef                  deeeeef         fd�Zdedefd�Zdedefd�Zdedefd�Zdedefd�Zdede
e         fd�Zdedeeef         fd�Zdedeeef         fd�Zdedeeef         fd�Z	 d0ded ed!edee j!                 fd"�Z"ded edee         fd#�Z#	 d0ded!edee j!                 fd$�Z$	 d0ded!edeeee j!                 f         fd%�Z%d&ede&fd'�Z'de(fd(�Z)defd)�Z*d1d*�Z+d+e,de-fd,�Z.d-e-de
e-         fd.�Z/d
S )2�AdapterPsdToolsaa  
    Adapter for reading PSD files using the psd-tools library.

    Provides comprehensive PSD parsing including:
    - Layer tree extraction with hierarchy
    - Blend mode translation to domain enum
    - Image rasterization to numpy arrays
    - Metadata extraction (DPI, color mode, etc.)
    - Edge case handling (clipping masks, text layers)
    c                 �   � i | _         dS )z,Initialize the adapter with caching support.N)�
_psd_cache��selfs    �8modules/scripting/src/infrastructure_psdtools_adapter.py�__init__zAdapterPsdTools.__init__�   s
   � �/1�����    �	file_path�returnc                 �  � t          |�  �        }t          j        �                    |�  �        sdS |�                    �   �         �                    d�  �        sdS 	 t
          j        |�  �        }|duS # t          $ r Y dS w xY w)z�
        Validate if a file is a valid PSD.

        Args:
            file_path: Path to the file to validate.

        Returns:
            True if the file is a valid PSD, False otherwise.
        F)z.psd�.psbz.pddN)	�str�os�path�exists�lower�endswithr
   �open�	Exception)r~   r�   �psds      r   �validate_psdzAdapterPsdTools.validate_psd�   s�   � � �	�N�N�	��w�~�~�i�(�(� 	��5���� � �)�)�*B�C�C� 	��5�	��-�	�*�*�C��d�?�"��� 	� 	� 	��5�5�	���s   �A3 �3
B� Bc                 �\  � t          |�  �        }| �                    |�  �        }| �                    |�  �        }t          j        �                    |�  �        }t
          �   �         }t          t          |�  �        |dt          j
        t          t          j
        �   �         t          j
        �   �         d��  �        ��  �        }t          |�                    dd�  �        |�                    dd�  �        �	�  �        }t!          ||�
�  �        }i }	|D ]!}
| �                    |
�  �        }||	|
j        <   �"|D ]u}
|	|
j                 }|
j        rJ|
j        |	v rA|	|
j                 }|j        �                    |�  �         t-          |
j        �  �        |_        �`|�                    |�  �         �v|S )z�
        End-to-end load of PSD into a WorldEntity aggregate.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Fully populated WorldEntity with Scene and Layers.
        �world�   )�
created_at�
updated_at�version)�uuid�name�category�status�metadata�widthi   �heightiX  )r�   r�   )�identity�
resolution)r�   �get_psd_info�load_psdr�   r�   �basenamer	   �PersistentIdentityrc   �IdentityStatus�ACTIVE�IdentityMetadatar   �now�
Resolution�getr\   �_map_dto_to_entity�layer_id�	parent_id�children�appendrZ   �calculate_add_layer)
r~   r�   �info�dtos�psd_name�
world_uuidr�   r�   r�   �	layer_map�dto�entity�parents
                r   �loadzAdapterPsdTools.load�   s�  � � �	�N�N�	�� � ��+�+�� �}�}�Y�'�'�� �7�#�#�I�.�.���W�W�
�%��j�!�!���!�(�%�#�<�>�>�h�l�n�n�a�� � �
� 
� 
��  ��(�(�7�C�(�(����(�C�1H�1H�
� 
� 
�
�
 �X�*�E�E�E�� -/�	� � 	-� 	-�C��,�,�S�1�1�F�&,�I�c�l�#�#� � 	2� 	2�C��s�|�,�F��}� 
2���)�!;�!;�"�3�=�1����&�&�v�.�.�.�#*�3�=�#9�#9�� � � �)�)�&�1�1�1�1��r�   r�   c           
      ��  � t           �                    |j        �  �        }|j        |j        dz  z   }|j        |j        dz  z   }t          t          ||�  �        t          |j        |j        �  �        |t          �
                    �   �         t          dd�  �        ��  �        }|j        rt          j
        nt          j        }|j        r|j        �                    �   �         ni }|j        r9|j        s2	 |j        �                    �   �         }|r||d<   n# t&          $ r Y nw xY wt)          t+          |j        �  �        |j        |||j        | �                    |j        �  �        |j        |��  �        }	|	S )z-Helper to convert PsdLayerDTO to LayerEntity.�   g      �?)�position�size�opacity�rotation�scale�
image_data)r�   r�   �
layer_type�	transform�visible�
blend_mode�is_groupr�   )�Opacity�from_255r�   �leftr�   �topr�   �	Transform�Vector2�Angle�zeror�   �	LayerKind�GROUP�PIXELr�   �copy�
raw_reference�topilr�   �LayerEntityrZ   r�   r�   �
is_visible�get_blend_mode�blend_mode_key)
r~   r�   �
opacity_vo�center_x�center_yr�   �kind�
metadata_dict�	pil_imager�   s
             r   r�   z"AdapterPsdTools._map_dto_to_entity  sy  � � �%�%�c�k�2�2�
� �8�c�i�!�m�+���7�S�Z�!�^�+����X�x�0�0����C�J�/�/���Z�Z�\�\��#�s�#�#�
� 
� 
�	� #&�,�C�y���I�O�� 03�|�C���)�)�+�+�+��
��� 	�S�\� 	�
��-�3�3�5�5�	�� <�2;�M�,�/���� 
� 
� 
���
���� ��S�\�*�*������N��*�*�3�+=�>�>��\�"�	
� 	
� 	
�� �
s   �3 D �
D!� D!c                 �B  � t          |�  �        }t          j        �                    |�  �        st	          d|� ��  �        �	 t          j        |�  �        }|| j        |<   g }| �                    ||dd��  �         |S # t          $ r}t          d|� ��  �        �d}~ww xY w)a�  
        Load a PSD file and extract its layers as DTOs.

        Implementation ensures flattened list of DTOs with hierarchy info
        for reconstruction.

        Args:
            file_path: Path to the PSD file.

        Returns:
            List of PsdLayerDTO representing all layers in the PSD.

        Raises:
            FileNotFoundError: If the PSD file doesn't exist.
            ValueError: If the file is not a valid PSD.
        �PSD file not found: Nr   �r�   �depthzFailed to load PSD: )r�   r�   r�   r�   �FileNotFoundErrorr
   r�   r|   �_process_layersr�   �
ValueError)r~   r�   r�   r�   �es        r   r�   zAdapterPsdTools.load_psd?  s�   � �" �	�N�N�	��w�~�~�i�(�(� 	H�#�$F�9�$F�$F�G�G�G�
	9��-�	�*�*�C�),�D�O�I�&��D� 
� � ��d�d�!� �D�D�D��K��� 	9� 	9� 	9��7�A�7�7�8�8�8�����	9���s   �:A= �=
B�B�BNr   �parent_noder�   r�   r�   c                 �x  � t          |�  �        D �]�\  }}| �                    |||�  �        }|j        }| �                    |�  �        \  }	}
}}| �                    |�  �        }
| �                    |�  �        }| �                    |�  �        }| �                    |�  �        }g }|r| �                    |�  �        }||||t          |d�  �        rt          |j        �  �        ndd�}|r| �                    |�  �        |d<   t          |j        pd|� �||j        |	|
|||j        |
||�                    �   �         g |||��  �        }|�                    |�  �         |r,|D ])}|j        |k    r|j        �                    |�  �          n�*|�                    �   �         r| �                    ||||dz   ��  �         ���d	S )
a!  
        Recursively process PSD layers and groups.

        Args:
            parent_node: psd-tools node (PSDImage, Layer, or Group)
            dtos: List to append DTOs to
            parent_id: ID of the parent layer (None for root)
            depth: Current recursion depth
        r�   �unknown)r�   �is_text�is_clipping_mask�has_effectsr�   �	text_info�Layer_)r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   �child_layersr�   �effectsr�   r�   r�   N)�	enumerate�_generate_layer_id�bbox�
_extract_bbox�_extract_blend_mode_key�_is_text_layer�_has_clipping_mask�_has_layer_effects�_extract_layer_effects�hasattrr�   r�   �_extract_text_info�PsdLayerDTOr�   r�   r�   r�   r�   r�   r�   r�   )r~   r�   r�   r�   r�   �idx�layerr�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   �
parent_dtos                        r   r�   zAdapterPsdTools._process_layers`  s-  � �" $�K�0�0� ?	W� ?	W�J�C���.�.�u�c�5�A�A�H� �:�D�'+�'9�'9�$�'?�'?�$�D�#�u�f� "�9�9�%�@�@�N� �)�)�%�0�0�G�#�6�6�u�=�=���1�1�%�8�8�K� �G�� 
=��5�5�e�<�<�� �"�$4�*�+2�5�&�+A�+A�P��E�J����y�� �H� � 
G�(,�(?�(?��(F�(F���%� ��Z�6�#6�H�#6�#6�!� �=������
�-�#����)�)��!��#�� � �C�$ 
�K�K����� � 
�"&� � �J�!�*�i�7�7�"�/�6�6�x�@�@�@��� 8�
 �~�~��� 
W��$�$�U�D�H�E�TU�I�$�V�V�V��?	W� ?	Wr�   r�   r�   c                 �t   � t          |d�  �        r|j        �
d|j        � �S d|� d|� dt          |�  �        � �S )zGenerate a unique layer ID.r�   N�layer_�_)r�   r�   �id)r~   r�   r�   r�   s       r   r�   z"AdapterPsdTools._generate_layer_id�  sQ   � � �5�*�%�%� 	-�%�.�*D�,�E�N�,�,�,�1��1�1��1�1�b��i�i�1�1�1r�   r�   c                 �p   � |�dS |\  }}}}t          d||z
  �  �        }t          d||z
  �  �        }||||fS )z#Extract and normalize bounding box.N)r   r   r   r   r   )�max)r~   r�   r�   r�   �right�bottomr�   r�   s           r   r�   zAdapterPsdTools._extract_bbox�  sQ   � � �<��<�#'� ��c�5�&��A�u�t�|�$�$���Q����%�%���c�5�&�)�)r�   c                 �L  � 	 t          |d�  �        r�|j        }t          |d�  �        rI|j        �                    �   �         }t          �                    �   �         D ]\  }}|j        |k    r|c S �|S t          |�  �        �                    �   �         S n# t          $ r Y nw xY wdS )z"Extract blend mode key from layer.r�   r�   re   )	r�   r�   r�   r�   �BLEND_MODE_MAP�items�valuer�   r�   )r~   r�   �mode�	mode_name�keyr�   s         r   r�   z'AdapterPsdTools._extract_blend_mode_key�  s�   � �	��u�l�+�+� 
)��'���4��(�(� %� $�	��� 1� 1�I�+9�+?�+?�+A�+A� '� '���Z�%�+�y�8�8�#&�J�J�J� 9�$�$��4�y�y���(�(�(�
)�� � 	� 	� 	��D�	�����vs   �A,B �/B �2 B �
B!� B!c                 �<   � t          |d�  �        r|j        dk    S dS )zCheck if layer is a text layer.r�   �typeF)r�   r�   �r~   r�   s     r   r�   zAdapterPsdTools._is_text_layer�  s&   � ��5�&�!�!� 	(��:��'�'��ur�   c                 �8   � t          |d�  �        r	|j        duS dS )z!Check if layer has clipping mask.�
clipping_maskNF)r�   r  r  s     r   r�   z"AdapterPsdTools._has_clipping_mask�  s'   � ��5�/�*�*� 	3��&�d�2�2��ur�   c                 �h   � t          |d�  �        r!|j        rt          |j        �  �        dk    ndS dS )z*Check if layer has effects (layer styles).r�   r   F)r�   r�   �lenr  s     r   r�   z"AdapterPsdTools._has_layer_effects�  s;   � ��5�)�$�$� 	F�-2�]�E�3�u�}�%�%��)�)��E��ur�   c                 ��   � g }t          |d�  �        r^|j        rW|j        D ]O}t          |d�  �        r|�                    |j        �  �         �-|�                    t	          |�  �        �  �         �P|S )z#Extract list of layer effect names.r�   r�   )r�   r�   r�   r�   r�   )r~   r�   r�   �effects       r   r�   z&AdapterPsdTools._extract_layer_effects�  s|   � ����5�)�$�$� 	0��� 	0��-� 
0� 
0���6�6�*�*� 0��N�N�6�;�/�/�/�/��N�N�3�v�;�;�/�/�/�/��r�   c                 �d   � i }t          |d�  �        r|j        r	 t          |d�  �        rd|d<   |S )z(Extract text layer specific information.�
resource_dictr�   T�
has_transform)r�   r  )r~   r�   r�   s      r   r�   z"AdapterPsdTools._extract_text_info�  sG   � ����5�/�*�*� 	�u�/B� 	���5�+�&�&� 	)�$(�D��!��r�   c                 �  � t          |�  �        }t          j        �                    |�  �        st	          d|� ��  �        �	 t          j        |�  �        }dddddddd	d
�}| �                    |�  �        }|j        |j	        t          t          |�                    �   �         �  �        �  �        |�
                    |j        d|j        � d��  �        |j        |j        |j        |d
         |d         |d         |j        dk    |�                    �   �         �                    d�  �        d�S # t&          $ r}t)          d|� ��  �        �d}~ww xY w)aY  
        Get comprehensive PSD file info without full parsing.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Dict with size, layer_count, color_mode, resolution, etc.

        Raises:
            FileNotFoundError: If PSD file doesn't exist.
            ValueError: If failed to get PSD info.
        r�   �Bitmap�	Grayscale�Indexed�RGB�CMYK�Multichannel�Duotone�Lab)r   r�   r�   �   �   �   �   �	   z	Unknown (�)�dpi�dpi_x�dpi_yr"  r�   )r�   r�   �layer_count�
color_mode�color_mode_code�channelsr�   r(  r)  r*  �has_transparency�is_large_documentzFailed to get PSD info: N)r�   r�   r�   r�   r�   r
   r�   �_extract_dpir�   r�   r  �list�descendantsr�   r,  r.  r�   r�   r�   r�   r�   )r~   r�   r�   �color_mode_map�dpi_infor�   s         r   r�   zAdapterPsdTools.get_psd_info�  sq  � � �	�N�N�	��w�~�~�i�(�(� 	H�#�$F�9�$F�$F�G�G�G�#	=��-�	�*�*�C� �����!���	� 	�N� �(�(��-�-�H� ���*�"�4����(9�(9�#:�#:�;�;�,�0�0��N�$A���$A�$A�$A�� � $'�>��L������!�'�*�!�'�*�$'�L�1�$4�%.�_�_�%6�%6�%?�%?��%G�%G�� � 
��  � 	=� 	=� 	=��;��;�;�<�<�<�����	=���s   �C)D, �,
E
�6E�E
r�   c                 �$  � dddd�}	 t          |d�  �        rg|j        r`|j        }t          |d�  �        rt          |j        �  �        |d<   t          |d�  �        rt          |j        �  �        |d<   |d         |d<   n# t
          $ r Y nw xY w|S )	z!Extract DPI information from PSD.�H   )r(  r)  r*  �resolution_info�
horizontalr)  �verticalr*  r(  )r�   r8  �floatr9  r:  r�   )r~   r�   �result�res_infos       r   r1  zAdapterPsdTools._extract_dpi5  s�   � ��b�2�6�6��
	��s�-�.�.� 
0�3�3F� 
0��.���8�\�2�2� A�&+�H�,?�&@�&@�F�7�O��8�Z�0�0� ?�&+�H�,=�&>�&>�F�7�O� &�w���u�
���� 	� 	� 	��D�	���� �
s   �A7B  � 
B
�B
Tr�   �
apply_effectsc                 �<  � t           j        �                    |�  �        st          d|� ��  �        �|| j        vr| �                    |�  �         | j        |         }| �                    ||�  �        }|�t          d|� d��  �        �| �                    ||�  �        S )a   
        Extract and rasterize a layer's image as a numpy array (RGBA).

        Args:
            file_path: Path to the PSD file.
            layer_id: ID of the layer to extract.
            apply_effects: Whether to apply layer effects during rasterization.

        Returns:
            Numpy array with shape (H, W, 4) in RGBA format, or None if empty layer.

        Raises:
            FileNotFoundError: If PSD file doesn't exist.
            ValueError: If layer not found or extraction fails.
        r�   NzLayer 'z' not found in PSD)	r�   r�   r�   r�   r|   r�   �_find_layer_by_idr�   �_rasterize_layer)r~   r�   r�   r>  r�   r�   s         r   �extract_layer_imagez#AdapterPsdTools.extract_layer_imageG  s�   � �$ �w�~�~�i�(�(� 	H�#�$F�9�$F�$F�G�G�G� �D�O�+�+��M�M�)�$�$�$��o�i�(�� �&�&�s�H�5�5���=��C�x�C�C�C�D�D�D��$�$�U�M�:�:�:r�   c                 �x   � |�                     �   �         D ]$}t          |d�  �        rd|j        � �|k    r|c S �%dS )z'Find a layer by its ID in the PSD tree.r�   r�   N)r3  r�   r�   )r~   r�   r�   r�   s       r   r@  z!AdapterPsdTools._find_layer_by_idi  sQ   � ��_�_�&�&� 	� 	�E��u�j�)�)� 
�.G�u�~�.G�.G�8�.S�.S�������tr�   c                 ��   � 	 |�                     |��  �        }|�dS |j        dk    r|�                    d�  �        }t          j        |�  �        S # t
          $ r Y dS w xY w)a   
        Rasterize a layer to a numpy array.

        Args:
            layer: psd-tools Layer object.
            apply_effects: Whether to apply layer effects.

        Returns:
            Numpy array (H, W, 4) in RGBA format, or None if empty.
        )r>  N�RGBA)�	compositer
  �convert�np�arrayr�   )r~   r�   r>  r�   s       r   rA  z AdapterPsdTools._rasterize_layerp  s{   � �	����m��D�D�I�� ��t� �~��'�'�%�-�-�f�5�5�	� �8�I�&�&�&��� 	� 	� 	��4�4�	���s   �A �3A �
A�Ac                 �  � || j         vr| �                    |�  �         | j         |         }i }|�                    �   �         D ]G}t          |d�  �        r
d|j        � �ndt          |�  �        � �}| �                    ||�  �        ||<   �H|S )a  
        Extract images for all layers in the PSD.

        Args:
            file_path: Path to the PSD file.
            apply_effects: Whether to apply layer effects.

        Returns:
            Dict mapping layer_id to numpy array (H, W, 4) RGBA.
        r�   r�   )r|   r�   r3  r�   r�   r  rA  )r~   r�   r>  r�   �imagesr�   r�   s          r   �extract_all_layer_imagesz(AdapterPsdTools.extract_all_layer_images�  s�   � � �D�O�+�+��M�M�)�$�$�$��o�i�(�����_�_�&�&� 	K� 	K�E� �5�*�-�-�*�)���)�)�)�)�b��i�i�)�)� 
�
  $�4�4�U�M�J�J�F�8����
r�   r�   c                 �L   � t           �                    |t          j        �  �        S )z�
        Convert a PSD blend mode key to our BlendMode enum.

        Args:
            blend_mode_key: The PSD blend mode key (e.g., 'norm', 'mul ').

        Returns:
            BlendMode enum value.
        )r  r�   �	BlendMode�NORMAL)r~   r�   s     r   r�   zAdapterPsdTools.get_blend_mode�  s   � � �!�!�.�)�2B�C�C�Cr�   c           
      �P   � ddl }t          dddt          |dd�  �        d�	�  �        S )
z#Return metadata about this adapter.r   NzPsdTools PSD Parserz2.0.0z	psd-tools�__version__r�   )�psd_parsing�layer_extraction�metadata_extraction�image_rasterization�blend_mode_mapping�text_layer_detection�clipping_mask_handling)r�   r�   �library_name�library_version�capabilities)�	psd_tools�AdapterInfo�getattr�r~   r\  s     r   �get_adapter_infoz AdapterPsdTools.get_adapter_info�  sB   � ������&��$�#�I�}�i�H�H��
� 
� 
� 	
r�   c                 �2   � 	 ddl }dS # t          $ r Y dS w xY w)z(Check if psd-tools library is available.r   NTF)r\  �ImportErrorr_  s     r   �health_checkzAdapterPsdTools.health_check�  s:   � �	������4��� 	� 	� 	��5�5�	���s   � �
�c                 �8   � | j         �                    �   �          dS )zClear the internal PSD cache.N)r|   �clearr}   s    r   �clear_cachezAdapterPsdTools.clear_cache�  s   � ���������r�   �_pathc           
      ��   � t          t          t          |j        �  �        �  �        t	          t
          j        �                    t          |j        �  �        �  �        ��  �        t          d�  �        ��  �        S )zBOpen a PSD file and return its root layer as a VisualLayer handle.)r	  r   )r�   r�   �z_layer)	rW   rZ   r�   r	  rX   r�   r�   r�   rY   )r~   rg  s     r   r�   zAdapterPsdTools.open�  s_   � ���S���-�-�.�.����!1�!1�#�e�k�2B�2B�!C�!C�D�D�D��1�I�I�
� 
� 
� 	
r�   �_handlec                 �   � |gS )zLExtract layer info from a PSD handle (returns the handle as a single layer).� )r~   rj  s     r   �
get_layerszAdapterPsdTools.get_layers�  s
   � ��y�r�   )Nr   )T)r�   N)0�__name__�
__module__�__qualname__�__doc__r�   r�   �boolr�   r\   r�   r�   r�   r�   r   r�   r   r   �intr�   r�   r   r�   r�   r�   r�   r�   r�   r   r�   r�   r
   r1  rH  �ndarrayrB  r@  rA  rL  rN  r�   r]  r`  rc  rf  r
   rW   r�   rm  rl  r�   r   rz   rz   �   s�  � � � � � �	� 	�2� 2� 2��c� �d� � � � �0:�c� :�k� :� :� :� :�x+�k� +�k� +� +� +� +�Z9�#� 9�$�{�*;� 9� 9� 9� 9�J $(��PW� PW��PW� �;��PW� �C�=�	PW�
 �PW� 
�
PW� PW� PW� PW�d2�� 2�#� 2�c� 2�c� 2� 2� 2� 2�	*��U�3��S�#�#5�6�7�	*�	�s�C��c�!�	"�	*� 	*� 	*� 	*��S� �S� � � � �&�C� �D� � � � ��� �� � � � ��� �� � � � �	�C� 	�D��I� 	� 	� 	� 	��� ��S�#�X�� � � � �5=�c� 5=�d�3��8�n� 5=� 5=� 5=� 5=�n�� �T�#�s�(�^� � � � �& DH� ;�  ;�� ;�(+� ;�<@� ;�	�"�*�	� ;�  ;�  ;�  ;�D�X� �� ��#�� � � � � 15�� ���)-��	�"�*�	�� � � �@ 59�� ���-1��	
�c�8�B�J�'�'�	(�� � � �:
D�S� 
D�Y� 
D� 
D� 
D� 
D�
�+� 
� 
� 
� 
�(�d� � � � � �  �  �  �
�-� 
�K� 
� 
� 
� 
��+� �$�{�2C� � � � � � r�   rz   )�rq  r�   r   �typingr   r   r   r   r   r�   r	   �numpyrH  r\  r
   �5modules.shared.src.scripting.contract_psd_reader_portr   r   �6modules.shared.src.scripting.taxonomy_scripting_psd_vor
   r   r   r   r   r   r   r   r   r   r   r   r   r   r   r   r   r   �<modules.shared.src.scripting.taxonomy_scripting_narrative_vor   r    r!   r"   r#   r$   r%   r&   r'   r(   �>modules.shared.src.scripting.taxonomy_scripting_temperament_vor)   r*   r+   r,   r-   r.   �<modules.shared.src.scripting.taxonomy_scripting_domain_eventr/   r0   r1   r2   r3   r4   r5   r6   r7   r8   r9   r:   �5modules.shared.src.scripting.taxonomy_scripting_errorr;   r<   r=   r>   r?   r@   rA   rB   �8modules.shared.src.scripting.taxonomy_scripting_constantrC   rD   rE   rF   rG   rH   rI   rJ   rK   rL   rM   rN   rO   rP   rQ   rR   rS   rT   �Emodules.shared.src.scripting.contract_scripting_orchestrator_protocolrU   �=modules.shared.src.scripting.contract_layer_classify_protocolrV   �/modules.shared.src.common.taxonomy_layer_entityrW   �+modules.shared.src.common.taxonomy_layer_vorX   �*modules.shared.src.common.taxonomy_base_vorY   �,modules.shared.src.common.taxonomy_common_vorZ   �,modules.shared.src.common.taxonomy_camera_vor[   �/modules.shared.src.common.taxonomy_world_entityr\   �0modules.shared.src.common.taxonomy_camera_entityr]   �-modules.shared.src.common.taxonomy_base_eventr^   r_   r`   ra   rb   �2modules.shared.src.common.taxonomy_common_constantrc   rd   �(modules.shared.src.common.contract_ports�SharedPsdReaderPortrN  rO  �DARKEN�MULTIPLY�
COLOR_BURN�LINEAR_BURN�LIGHTEN�SCREEN�COLOR_DODGE�LINEAR_DODGE�ADD�OVERLAY�
SOFT_LIGHT�
HARD_LIGHT�VIVID_LIGHT�LINEAR_LIGHT�	PIN_LIGHT�HARD_MIX�
DIFFERENCE�	EXCLUSION�SUBTRACT�DIVIDE�HUE�
SATURATION�COLOR�
LUMINOSITYr  �AdapterMixinrz   rl  r�   r   �<module>r�     s�  ��� � 
�	�	�	� � � � � � � 3� 3� 3� 3� 3� 3� 3� 3� 3� 3� 3� 3� 3� 3� � � � � � � � � � � � � � � � �� � � � � � � �� � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � �(� � � � � � � � � � � � � � � � � � � � � � � �� � � � � � � � � � � � � � � �
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
� 
�	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	� 	�� � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � �(� � � � � �� � � � � � H� G� G� G� G� G� A� A� A� A� A� A� =� =� =� =� =� =� @� @� @� @� @� @� H� H� H� H� H� H� G� G� G� G� G� G� I� I� I� I� I� I�� � � � � � � � � � � � � � D� C� C� C� C� C� B� B� B� B� B� B�� � � � � �!�
�I��!� �I��!�
 �I��!� �I��
!� �I� �!� �I�!�!� �I��!� �I��!� �I�!�!� �I�"�!� �I�M�!�  �I��!!�" �I� �#!�$ �I� �%!�& �I�!�'!�( �I�"�)!�* �I��+!�, 
��� ��������M�� ��O�� �A!� !� !��Hx� x� x� x� x�l�L�-� x� x� x� x� xr�   
```

---

## File: modules/scripting/src/__pycache__/infrastructure_psdtools_adapter.cpython-314.pyc

```python
+
    _KOj\  �                   �  � R t ^ RIt^ RIHt ^ RIHtHtHtHtHt ^ RI	H
t
 ^ RIt^ RI
Ht ^ RIHt ^ RIHtHtHtHtHtHtHtHtHtHtHtHtHtHtH t H!t!H"t" ^ RI#H$t$H%t%H&t&H't'H(t(H)t)H*t*H+t+H,t,H-t- ^ R	I.H/t/H0t0H1t1H2t2H3t3H4t4 ^ R
I5H6t6H7t7H8t8H9t9H:t:H;t;H<t<H=t=H>t>H?t?H@t@HAtA ^ RIBHCtCHDtDHEtEHFtFHGtGHHtHHItIHJtJ ^ RIKHLtLHMtMHNtNHOtOHPtPHQtQHRtRHStSHTtTHUtUHVtVHWtWHXtXHYtYHZtZH[t[H\t\H]t] ^ R
I^H_t_ ^ RI`Hata ^ RIbHctc ^ RIdHete ^ RIfHgtg ^ RIhHiti ^ RIjHktkHltlHmtmHntnHoto ^ RIpHqtq ^ RIrHsts ^ RItHutv / R]wP�                  bR]wP�                  bR]wP�                  bR]wP�                  bR]wP�                  bR]wP�                  bR]wP�                  bR]wP�                  bR]wP�                  bR ]wEP                   bR!]wEP                  bR"]wEP                  bR#]wEP                  bR$]wEP                  bR%]wEP
                  bR&]wEP                  bR']wEP                  bR(]wEP                  R)]wEP                  R*]wEP                  R+]wEP                  R,]wEP                  R-]wEP                  R.]wEP                  R/]wEP                  R0]wEP                   /	Ct� ! R1 R2]]�4      t�R# )3a�  
Module: Adapter_PsdTools.py

Tujuan:
    Implementasi PsdInputPort menggunakan library psd-tools untuk parsing file PSD.

Masalah:
    PSD adalah format biner yang kompleks. Sistem perlu mengekstrak hierarki layer, blend mode, dan data gambar tanpa harus mengimplementasikan parser dari nol.

Solusi:
    AdapterPsdTools membungkus psd-tools untuk menyediakan ekstraksi layer tree, pemetaan blend mode ke domain enum, dan rasterisasi layer ke numpy.
N)�datetime)�Any�Dict�List�Optional�Tuple)�uuid4)�PSDImage)�PsdInputPort)�
RevealStyleVO�LayerNameVO�ProjectKeyVO�ReasonVO�ErrorMessageVO�CoverageRatioVO�
AspectRatioVO�
CanvasWidthVO�CanvasHeightVO�LayerCountVO�
NarratorVO�ManifestPathVO�BackgroundLayerIdsVO�SequenceIndexVO�SegmentIdVO�DirectionVO�ScriptingModuleNameVO)
�NarrativePerspective�SimulationMode�NarrativeDecision�PlanningContext�SequencePlan�
TimelineValue�TransitionValue�RenderSegmentValue�HistoryEntry�DesignNarrative)�TemperamentStyle�SpeedProfile�HesitationProfile�
VariationMode�VariationProfile�AlgorithmicTemperament)�PSDParsedEvent�LayerAnalyzedEvent�TimelineGeneratedEvent�ScriptingFailedEvent�LayerClassifiedEvent�NarrativePlannedEvent�TimelineOrderedEvent�DecisionOverriddenEvent�TemperamentAppliedEvent�HesitationOccurredEvent�VariationAddedEvent�SpeedChangedEvent)�ScriptingError�PsdNotFoundError�
PsdParseError�LayerClassificationError�TimelinePlanningError�ValidationError�ProjectKeyError�ManifestGenerationError)�BRUSH_DURATION�
DRAG_DURATION�
FADE_DURATION�
HOLD_DURATION�INTRO_DURATION�OUTRO_DURATION�DEFAULT_ACTION_DURATION�MIN_DURATION�MAX_DURATION�SCRIPTING_MODULE_NAME�BACKGROUND_COVERAGE_THRESHOLD�!HORIZONTAL_ASPECT_RATIO_THRESHOLD�VERTICAL_ASPECT_RATIO_THRESHOLD�VIDEO_WIDTH�VIDEO_HEIGHT�FPS�MANIFEST_HEADER�PROJECT_KEY_PATTERN)�ScriptingAgent)�LayerClassifierProtocol)�VisualLayer)�WorldCoordinate)�WorldEntity)�CameraEntity)�EventPayload�
EventCategory�EventSource�
EventSeverity�ScriptingEventName)�Uuid)�ContentType)�
PsdReaderPort�norm�pass�darkzmul �idiv�lbrn�lite�scrnzdiv �lddgzadd �over�sLit�hLit�vLit�lLit�pLit�hMix�diff�smud�fsub�fdivzhue zsat �colrzlum c                   ��  a � ] tR t^�t o RtR tV 3R lR ltV 3R lR ltV 3R lR ltV 3R	 lR
 lt	R3V 3R lR
 llt
V 3R lR ltV 3R lR ltV 3R lR lt
V 3R lR ltV 3R lR ltV 3R lR ltV 3R lR ltV 3R lR ltV 3R lR ltV 3R  lR! ltR4V 3R" lR# lltV 3R$ lR% ltR4V 3R& lR' lltR4V 3R( lR) lltV 3R* lR+ ltV 3R, lR- ltV 3R. lR/ ltV 3R0 lR1 ltR2tV tR# )5�AdapterPsdToolsaA  
Adapter for reading PSD files using the psd-tools library.

Provides comprehensive PSD parsing including:
- Layer tree extraction with hierarchy
- Blend mode translation to domain enum
- Image rasterization to numpy arrays
- Metadata extraction (DPI, color mode, etc.)
- Edge case handling (clipping masks, text layers)
c                �   � / V n         R# )z,Initialize the adapter with caching support.N��
_psd_cache��selfs   &�Z/home/raka/Projects/psd-timelapse/modules/scripting/src/infrastructure_psdtools_adapter.py�__init__�AdapterPsdTools.__init__�   s	   � �/1���    c                �&   <� V ^8�  d   QhRS[ RS[/# ��   �	file_path�return)�str�bool)�format�
__classdict__s   "�r{   �__annotate__�AdapterPsdTools.__annotate__�   s   �� � � �c� �d� r~   c                �  � \        V4      p\        P                  P                  V4      '       g   R# VP	                  4       P                  R4      '       g   R#  \        P                  ! V4      pVRJ#   \         d     R# i ; i)z�
Validate if a file is a valid PSD.

Args:
    file_path: Path to the file to validate.

Returns:
    True if the file is a valid PSD, False otherwise.
FN)z.psd�.psbz.pdd)	r�   �os�path�exists�lower�endswithr	   �open�	Exception)rz   r�   �psds   && r{   �validate_psd�AdapterPsdTools.validate_psd�   sn   � � �	�N�	��w�w�~�~�i�(�(����� �)�)�*B�C�C��	��-�-�	�*�C��d�?�"��� 	��	�s   �A5 �5B�Bc                �&   <� V ^8�  d   QhRS[ RS[/# r�   )r�   rV   )r�   r�   s   "�r{   r�   r�   �   s   �� � :� :�c� :�k� :r~   c                �Z  � \        V4      pV P                  V4      pV P                  V4      p\        P                  P                  V4      p\
        4       p\        \        V4      VR\        P                  \        \        P                  ! 4       \        P                  ! 4       ^R7      R7      p\        VP                  RR4      VP                  RR4      R7      p\!        WgR	7      p/ p	V F"  p
V P#                  V
4      pW�V
P$                  &   K$  	  V F�  p
W�P$                  ,          pV
P&                  '       d[   V
P&                  V	9   dJ   W�P&                  ,          pVP(                  P+                  V4       \-        V
P&                  4      Vn        K�  VP/                  V4       K�  	  V# )
z�
End-to-end load of PSD into a WorldEntity aggregate.

Args:
    file_path: Path to the PSD file.

Returns:
    Fully populated WorldEntity with Scene and Layers.
�world)�
created_at�
updated_at�version)�uuid�name�category�status�metadata�widthi   �heightiX  )r�   r�   )�identity�
resolution)r�   �get_psd_info�load_psdr�   r�   �basenamer   �PersistentIdentityr]   �IdentityStatus�ACTIVE�IdentityMetadatar   �now�
Resolution�getrV   �_map_dto_to_entity�layer_id�	parent_id�children�append�LayerId�calculate_add_layer)
rz   r�   �info�dtos�psd_name�
world_uuidr�   r�   r�   �	layer_map�dto�entity�parents
   &&           r{   �load�AdapterPsdTools.load�   sZ  � � �	�N�	�� � ��+�� �}�}�Y�'�� �7�7�#�#�I�.���W�
�%��j�!���!�(�(�%�#�<�<�>�h�l�l�n�a��
��  ��(�(�7�C�(����(�C�1H�
�
�
 �X�E�� -/�	� �C��,�,�S�1�F�&,�c�l�l�#� �
 �C��|�|�,�F��}�}�}����)�!;�"�=�=�1�����&�&�v�.�#*�3�=�=�#9�� � �)�)�&�1� � �r~   c                �&   <� V ^8�  d   QhRS[ RS[/# )r�   r�   r�   )�PsdLayerDTO�LayerEntity)r�   r�   s   "�r{   r�   r�     s   �� � +� +�k� +�k� +r~   c                �  � \         P                  VP                  4      pVP                  VP                  ^,          ,           pVP
                  VP                  ^,          ,           p\        \        W44      \        VP                  VP                  4      V\        P                  4       \        RR4      R7      pVP                  '       d   \        P                  M\        P                  pVP                  '       d   VP                  P!                  4       M/ pVP"                  '       d:   VP                  '       g(    VP"                  P%                  4       pV'       d   W�R&   \)        \+        VP,                  4      VP.                  VVVP0                  V P3                  VP4                  4      VP                  VR7      p	V	#   \&         d     Lli ; i)z-Helper to convert PsdLayerDTO to LayerEntity.g      �?)�position�size�opacity�rotation�scale�
image_data)r�   r�   �
layer_type�	transform�visible�
blend_mode�is_groupr�   )�Opacity�from_255r�   �leftr�   �topr�   �	Transform�Vector2�Angle�zeror�   �	LayerKind�GROUP�PIXELr�   �copy�
raw_reference�topilr�   r�   r�   r�   r�   �
is_visible�get_blend_mode�blend_mode_key)
rz   r�   �
opacity_vo�center_x�center_yr�   �kind�
metadata_dict�	pil_imager�   s
   &&        r{   r�   �"AdapterPsdTools._map_dto_to_entity  sT  � � �%�%�c�k�k�2�
� �8�8�c�i�i�!�m�+���7�7�S�Z�Z�!�^�+����X�0�����C�J�J�/���Z�Z�\��#�s�#�
�	� #&�,�,�,�y���I�O�O�� 03�|�|�|����)�)�+��
�����S�\�\�\�
��-�-�3�3�5�	��2;�,�/� ��S�\�\�*�������N�N��*�*�3�+=�+=�>��\�\�"�	
�� �
�� � 
��
�s   � !G �"G �G�Gc                �6   <� V ^8�  d   QhRS[ RS[S[,          /# r�   )r�   r   r�   )r�   r�   s   "�r{   r�   r�   8  s    �� � 9� 9�#� 9�$�{�*;� 9r~   c                �:  � \        V4      p\        P                  P                  V4      '       g   \	        RV 24      h \
        P                  ! V4      pW P                  V&   . pV P                  W#R^ R7       V#   \         d   p\        RT 24      hRp?ii ; i)ai  
Load a PSD file and extract its layers as DTOs.

Implementation ensures flattened list of DTOs with hierarchy info
for reconstruction.

Args:
    file_path: Path to the PSD file.

Returns:
    List of PsdLayerDTO representing all layers in the PSD.

Raises:
    FileNotFoundError: If the PSD file doesn't exist.
    ValueError: If the file is not a valid PSD.
�PSD file not found: N�r�   �depthzFailed to load PSD: )r�   r�   r�   r�   �FileNotFoundErrorr	   r�   rx   �_process_layersr�   �
ValueError)rz   r�   r�   r�   �es   &&   r{   r�   �AdapterPsdTools.load_psd8  s�   � �" �	�N�	��w�w�~�~�i�(�(�#�&:�9�+�$F�G�G�
	9��-�-�	�*�C�),�O�O�I�&��D� 
� � ��d�!� �D��K��� 	9��3�A�3�7�8�8��	9�s   � ;A< �<B�B�BNc          
      �V   <� V ^8�  d   QhRS[ RS[S[,          RS[S[,          RS[RR/# )r�   �parent_noder�   r�   r�   r�   N)r   r   r�   r   r�   �int)r�   r�   s   "�r{   r�   r�   Y  sT   �� � PW� PW��PW� �;��PW� �C�=�	PW�
 �PW� 
�
PWr~   c                �  � \        V4       EF�  w  rVV P                  WeV4      pVP                  pV P                  V4      w  r�r�V P	                  V4      p
V P                  V4      pV P
                  V4      pV P                  V4      p. pV'       d   V P                  V4      pRTRTRTRTR\        VR4      '       d   \        VP                  4      MR/pV'       d   V P                  V4      VR&   \        VP                  ;'       g    RV 2VVP                  V	V
VVVP                   V
VVP#                  4       . VVVR	7      pVP%                  V4       V'       d8   V F1  pVP&                  V8X  g   K  VP(                  P%                  V4        M	  VP#                  4       '       g   EK�  V P+                  WbWt^,           R
7       EK�  	  R# )z�
Recursively process PSD layers and groups.

Args:
    parent_node: psd-tools node (PSDImage, Layer, or Group)
    dtos: List to append DTOs to
    parent_id: ID of the parent layer (None for root)
    depth: Current recursion depth
r�   �is_text�is_clipping_mask�has_effectsr�   �unknown�	text_info�Layer_)r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   �child_layersr�   �effectsr�   r�   N)�	enumerate�_generate_layer_id�bbox�
_extract_bbox�_extract_blend_mode_key�_is_text_layer�_has_clipping_mask�_has_layer_effects�_extract_layer_effects�hasattrr�   r�   �_extract_text_infor�   r�   r�   r�   r�   r�   r�   r�   r�   )rz   r�   r�   r�   r�   �idx�layerr�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   r�   �
parent_dtos   &&&&&                r{   r�   �AdapterPsdTools._process_layersY  s�  � �" $�K�0�J�C��.�.�u�5�A�H� �:�:�D�'+�'9�'9�$�'?�$�D�u� "�9�9�%�@�N� �)�)�%�0�G�#�6�6�u�=���1�1�%�8�K� �G���5�5�e�<�� ���7�"�$4��{��7�5�&�+A�+A��E�J�J��y��H� �(,�(?�(?��(F���%� ��Z�Z�6�6�V�H�:�#6�!� �=�=������
�
�-�#����)��!��#��C�$ 
�K�K��� �"&�J�!�*�*�i�7�"�/�/�6�6�x�@�� #'� �~�~����$�$�U�H�TU�I�$�V� 1r~   c                �2   <� V ^8�  d   QhRS[ RS[RS[RS[/# )r�   r	  r  r�   r�   )r   r�   r�   )r�   r�   s   "�r{   r�   r�   �  s)   �� � 2� 2�� 2�#� 2�c� 2�c� 2r~   c                �   � \        VR4      '       d   VP                  e   RVP                   2# RV RV R\        V4       2# )zGenerate a unique layer ID.r�   �layer_�_)r  r�   �id)rz   r	  r  r�   s   &&&&r{   r�   �"AdapterPsdTools._generate_layer_id�  sI   � � �5�*�%�%�%�.�.�*D��E�N�N�+�,�,���w�a��u�A�b��i�[�1�1r~   c                �r   <� V ^8�  d   QhRS[ S[S[S[S[S[3,          ,          RS[S[S[S[S[3,          /# )r�   r�   r�   )r   r   r�   )r�   r�   s   "�r{   r�   r�   �  s>   �� � 	*� 	*��U�3��S�#�#5�6�7�	*�	�s�C��c�!�	"�	*r~   c                �h   � Vf   R# Vw  r#rE\        ^ WB,
          4      p\        ^ WS,
          4      pW#Wg3# )z#Extract and normalize bounding box.)�    r  r  r  )�max)rz   r�   r�   r�   �right�bottomr�   r�   s   &&      r{   r   �AdapterPsdTools._extract_bbox�  s@   � � �<���#'� ��5��A�u�|�$���Q���%���5�)�)r~   c                �&   <� V ^8�  d   QhRS[ RS[/# �r�   r	  r�   )r   r�   )r�   r�   s   "�r{   r�   r�   �  s   �� � � �S� �S� r~   c                �\  �  \        VR4      '       d�   VP                  p\        VR4      '       dO   VP                  P                  4       p\        P                  4        F  w  rEVP                  V8X  g   K  Vu # 	  V# \        V4      P                  4       #  R#   \         d     R# i ; i)z"Extract blend mode key from layer.r�   r�   r`   )	r  r�   r�   r�   �BLEND_MODE_MAP�items�valuer�   r�   )rz   r	  �mode�	mode_name�keyr�   s   &&    r{   r  �'AdapterPsdTools._extract_blend_mode_key�  s�   � �	��u�l�+�+��'�'���4��(�(� $�	�	��� 1�I�+9�+?�+?�+A���%�+�+�y�8�#&�J� ,B� %�$��4�y���(�(� ,� �� � 	���	�s$   �A1B �8B �<B � B �B+�*B+c                �&   <� V ^8�  d   QhRS[ RS[/# r  �r   r�   )r�   r�   s   "�r{   r�   r�   �  s   �� � � �C� �D� r~   c                �H   � \        VR4      '       d   VP                  R8H  # R# )zCheck if layer is a text layer.r�   �typeF)r  r�   �rz   r	  s   &&r{   r  �AdapterPsdTools._is_text_layer�  s!   � ��5�&�!�!��:�:��'�'�r~   c                �&   <� V ^8�  d   QhRS[ RS[/# r  r$  )r�   r�   s   "�r{   r�   r�   �  �   �� � � �� �� r~   c                �F   � \        VR4      '       d   VP                  RJ# R# )z!Check if layer has clipping mask.�
clipping_maskNF)r  r,  r'  s   &&r{   r  �"AdapterPsdTools._has_clipping_mask�  s#   � ��5�/�*�*��&�&�d�2�2�r~   c                �&   <� V ^8�  d   QhRS[ RS[/# r  r$  )r�   r�   s   "�r{   r�   r�   �  r*  r~   c                �   � \        VR4      '       d-   VP                  '       d   \        VP                  4      ^ 8�  # R# R# )z*Check if layer has effects (layer styles).r�   F)r  r�   �lenr'  s   &&r{   r  �"AdapterPsdTools._has_layer_effects�  s3   � ��5�)�$�$�-2�]�]�]�3�u�}�}�%��)�E��E�r~   c                �6   <� V ^8�  d   QhRS[ RS[S[,          /# r  )r   r   r�   )r�   r�   s   "�r{   r�   r�   �  s   �� � 	� 	�C� 	�D��I� 	r~   c                �
  � . p\        VR4      '       do   VP                  '       d]   VP                   FL  p\        VR4      '       d   VP                  VP                  4       K2  VP                  \	        V4      4       KN  	  V# )z#Extract list of layer effect names.r�   r�   )r  r�   r�   r�   r�   )rz   r	  r�   �effects   &&  r{   r  �&AdapterPsdTools._extract_layer_effects�  s^   � ����5�)�$�$������-�-���6�6�*�*��N�N�6�;�;�/��N�N�3�v�;�/�	 (�
 �r~   c                �<   <� V ^8�  d   QhRS[ RS[S[S[ 3,          /# r  )r   r   r�   )r�   r�   s   "�r{   r�   r�   �  s#   �� � � �� ��S�#�X�� r~   c                �   � / p\        VR4      '       d   VP                  '       d    \        VR4      '       d   RVR&   V# )z(Extract text layer specific information.�
resource_dictr�   T�
has_transform)r  r8  )rz   r	  r�   s   && r{   r  �"AdapterPsdTools._extract_text_info�  s>   � ����5�/�*�*�u�/B�/B�/B���5�+�&�&�$(�D��!��r~   c                �<   <� V ^8�  d   QhRS[ RS[S[ S[3,          /# r�   )r�   r   r   )r�   r�   s   "�r{   r�   r�   �  s#   �� � 5=� 5=�c� 5=�d�3��8�n� 5=r~   c                ��  � \        V4      p\        P                  P                  V4      '       g   \	        RV 24      h \
        P                  ! V4      p^ R^R^R^R^R^R^R^	R	/pV P                  V4      pR
VP                  RVP                  R\        \        VP                  4       4      4      R
VP                  VP                  RVP                   R24      RVP                  RVP                  RVP                   RVR,          RVR,          RVR,          RVP                  ^8�  RVP#                  4       P%                  R4      /#   \&         d   p\)        RT 24      hRp?ii ; i)a  
Get comprehensive PSD file info without full parsing.

Args:
    file_path: Path to the PSD file.

Returns:
    Dict with size, layer_count, color_mode, resolution, etc.

Raises:
    FileNotFoundError: If PSD file doesn't exist.
    ValueError: If failed to get PSD info.
r�   �Bitmap�	Grayscale�Indexed�RGB�CMYK�Multichannel�Duotone�Labr�   r�   �layer_count�
color_modez	Unknown (�)�color_mode_code�channelsr�   �dpi�dpi_x�dpi_y�has_transparency�is_large_documentr�   zFailed to get PSD info: N)r�   r�   r�   r�   r�   r	   r�   �_extract_dpir�   r�   r0  �list�descendantsr�   rF  rI  r�   r�   r�   r�   r�   )rz   r�   r�   �color_mode_map�dpi_infor�   s   &&    r{   r�   �AdapterPsdTools.get_psd_info�  sh  � � �	�N�	��w�w�~�~�i�(�(�#�&:�9�+�$F�G�G�#	=��-�-�	�*�C� �8��;��9��5��6��>��9��5�	�N� �(�(��-�H� �����#�*�*��s�4����(9�#:�;��n�0�0��N�N�i����/?�q�$A�� "�3�>�>��C�L�L������x�����'�*���'�*�"�C�L�L�1�$4�#�Y�_�_�%6�%?�%?��%G�� 
��  � 	=��7��s�;�<�<��	=�s   � DE �E*�E%�%E*c                �<   <� V ^8�  d   QhRS[ RS[S[S[3,          /# )r�   r�   r�   )r	   r   r�   r   )r�   r�   s   "�r{   r�   r�   .  s#   �� � � �� �T�#�s�(�^� r~   c                �\  � R^HR^HR^H/p \        VR4      '       d   VP                  '       dm   VP                  p\        VR4      '       d   \        VP                  4      VR&   \        VR4      '       d   \        VP                  4      VR&   VR,          VR&   V#   \
         d     T# i ; i)z!Extract DPI information from PSD.rJ  rK  rL  �resolution_info�
horizontal�vertical)r  rW  �floatrX  rY  r�   )rz   r�   �result�res_infos   &&  r{   rO  �AdapterPsdTools._extract_dpi.  s�   � ���W�b�'�2�6��
	��s�-�.�.�3�3F�3F�3F��.�.���8�\�2�2�&+�H�,?�,?�&@�F�7�O��8�Z�0�0�&+�H�,=�,=�&>�F�7�O� &�w���u�
� �
�� � 	���
�	�s   �#B �A,B �B+�*B+c          	      �V   <� V ^8�  d   QhRS[ RS[ RS[RS[S[P                  ,          /# )r�   r�   r�   �
apply_effectsr�   )r�   r�   r   �np�ndarray)r�   r�   s   "�r{   r�   r�   @  s6   �� �  ;�  ;�� ;�(+� ;�<@� ;�	�"�*�*�	� ;r~   c                �:  � \         P                  P                  V4      '       g   \        RV 24      hWP                  9  d   V P                  V4       V P                  V,          pV P
                  WB4      pVf   \        RV R24      hV P                  WS4      # )a�  
Extract and rasterize a layer's image as a numpy array (RGBA).

Args:
    file_path: Path to the PSD file.
    layer_id: ID of the layer to extract.
    apply_effects: Whether to apply layer effects during rasterization.

Returns:
    Numpy array with shape (H, W, 4) in RGBA format, or None if empty layer.

Raises:
    FileNotFoundError: If PSD file doesn't exist.
    ValueError: If layer not found or extraction fails.
r�   zLayer 'z' not found in PSD)	r�   r�   r�   r�   rx   r�   �_find_layer_by_idr�   �_rasterize_layer)rz   r�   r�   r_  r�   r	  s   &&&&  r{   �extract_layer_image�#AdapterPsdTools.extract_layer_image@  s�   � �$ �w�w�~�~�i�(�(�#�&:�9�+�$F�G�G� �O�O�+��M�M�)�$��o�o�i�(�� �&�&�s�5���=��w�x�j�0B�C�D�D��$�$�U�:�:r~   c                �<   <� V ^8�  d   QhRS[ RS[RS[S[,          /# )r�   r�   r�   r�   )r	   r�   r   r   )r�   r�   s   "�r{   r�   r�   b  s&   �� � � �X� �� ��#�� r~   c                �   � VP                  4        F/  p\        VR4      '       g   K  RVP                   2V8X  g   K-  Vu # 	  R# )z'Find a layer by its ID in the PSD tree.r�   r  N)rQ  r  r�   )rz   r�   r�   r	  s   &&& r{   rc  �!AdapterPsdTools._find_layer_by_idb  s=   � ��_�_�&�E��u�j�)�)��u�~�~�6F�.G�8�.S��� '� r~   c                �P   <� V ^8�  d   QhRS[ RS[RS[S[P                  ,          /# )r�   r	  r_  r�   )r   r�   r   r`  ra  )r�   r�   s   "�r{   r�   r�   i  s.   �� � � ���)-��	�"�*�*�	�r~   c                ��   �  VP                  VR7      pVf   R# VP                  R8w  d   VP                  R4      p\        P                  ! V4      #   \
         d     R# i ; i)z�
Rasterize a layer to a numpy array.

Args:
    layer: psd-tools Layer object.
    apply_effects: Whether to apply layer effects.

Returns:
    Numpy array (H, W, 4) in RGBA format, or None if empty.
)r_  N�RGBA)�	compositer  �convertr`  �arrayr�   )rz   r	  r_  r�   s   &&& r{   rd  � AdapterPsdTools._rasterize_layeri  sa   � �	����m��D�I�� �� �~�~��'�%�-�-�f�5�	� �8�8�I�&�&��� 	��	�s   �A �7A �A!� A!c          	      �f   <� V ^8�  d   QhRS[ RS[RS[S[ S[S[P
                  ,          3,          /# )r�   r�   r_  r�   )r�   r�   r   r   r`  ra  )r�   r�   s   "�r{   r�   r�   �  s8   �� � � ���-1��	
�c�8�B�J�J�'�'�	(�r~   c                �$  � WP                   9  d   V P                  V4       V P                   V,          p/ pVP                  4        FE  p\        VR4      '       d   RVP                   2M
R\        V4       2pV P
                  WR4      WF&   KG  	  V# )z�
Extract images for all layers in the PSD.

Args:
    file_path: Path to the PSD file.
    apply_effects: Whether to apply layer effects.

Returns:
    Dict mapping layer_id to numpy array (H, W, 4) RGBA.
r�   r  )rx   r�   rQ  r  r�   r  rd  )rz   r�   r_  r�   �imagesr	  r�   s   &&&    r{   �extract_all_layer_images�(AdapterPsdTools.extract_all_layer_images�  s�   � � �O�O�+��M�M�)�$��o�o�i�(�����_�_�&�E� �5�*�-�-� ����(�)��b��i�[�)� 
�
  $�4�4�U�J�F��
 '� �
r~   c                �&   <� V ^8�  d   QhRS[ RS[/# )r�   r�   r�   )r�   �	BlendMode)r�   r�   s   "�r{   r�   r�   �  s   �� � 
D� 
D�S� 
D�Y� 
Dr~   c                �J   � \         P                  V\        P                  4      # )z�
Convert a PSD blend mode key to our BlendMode enum.

Args:
    blend_mode_key: The PSD blend mode key (e.g., 'norm', 'mul ').

Returns:
    BlendMode enum value.
)r  r�   rw  �NORMAL)rz   r�   s   &&r{   r�   �AdapterPsdTools.get_blend_mode�  s   � � �!�!�.�)�2B�2B�C�Cr~   c                �    <� V ^8�  d   QhRS[ /# �r�   r�   )�AdapterInfo)r�   r�   s   "�r{   r�   r�   �  s   �� � 
� 
�+� 
r~   c           
     �@   � ^ RI p\        RRR\        VRR4      RR7      # )	z#Return metadata about this adapter.NzPsdTools PSD Parserz2.0.0z	psd-tools�__version__r�   )r�   r�   �library_name�library_version�capabilities)�psd_parsing�layer_extraction�metadata_extraction�image_rasterization�blend_mode_mapping�text_layer_detection�clipping_mask_handling)�	psd_toolsr}  �getattr�rz   r�  s   & r{   �get_adapter_info� AdapterPsdTools.get_adapter_info�  s,   � ���&��$�#�I�}�i�H��
� 	
r~   c                �    <� V ^8�  d   QhRS[ /# r|  )r�   )r�   r�   s   "�r{   r�   r�   �  s   �� � � �d� r~   c                �4   �  ^ RI pR#   \         d     R# i ; i)z(Check if psd-tools library is available.NTF)r�  �ImportErrorr�  s   & r{   �health_check�AdapterPsdTools.health_check�  s   � �	����� 	��	�s   � ��c                �   <� V ^8�  d   QhRR/# )r�   r�   N� )r�   r�   s   "�r{   r�   r�   �  s   �� �  �  �T�  r~   c                �:   � V P                   P                  4        R# )zClear the internal PSD cache.N)rx   �clearry   s   &r{   �clear_cache�AdapterPsdTools.clear_cache�  s   � ������r~   rw   )Nr  )T)�__name__�
__module__�__qualname__�__firstlineno__�__doc__r|   r�   r�   r�   r�   r�   r�   r   r  r  r  r  r  r  r�   rO  re  rc  rd  rt  r�   r�  r�  r�  �__static_attributes__�__classdictcell__)r�   s   @r{   ru   ru   �   s  �� � �	�2�� �0:� :�x+� +�Z9� 9�BPW� PW�d2� 2�	*� 	*�� �&� �� �� �	� 	�� �5=� 5=�n� �$ ;�  ;�D� �� �>� �:
D� 
D�
� 
�(� � �  r~   ru   )�r�  r�   r   �typingr   r   r   r   r   r�   r   �numpyr`  r�  r	   �5modules.shared.src.scripting.contract_psd_reader_portr
   �6modules.shared.src.scripting.taxonomy_scripting_psd_vor   r   r
   r   r   r   r   r   r   r   r   r   r   r   r   r   r   �<modules.shared.src.scripting.taxonomy_scripting_narrative_vor   r   r   r   r    r!   r"   r#   r$   r%   �>modules.shared.src.scripting.taxonomy_scripting_temperament_vor&   r'   r(   r)   r*   r+   �<modules.shared.src.scripting.taxonomy_scripting_domain_eventr,   r-   r.   r/   r0   r1   r2   r3   r4   r5   r6   r7   �5modules.shared.src.scripting.taxonomy_scripting_errorr8   r9   r:   r;   r<   r=   r>   r?   �8modules.shared.src.scripting.taxonomy_scripting_constantr@   rA   rB   rC   rD   rE   rF   rG   rH   rI   rJ   rK   rL   rM   rN   rO   rP   rQ   �Emodules.shared.src.scripting.contract_scripting_orchestrator_protocolrR   �=modules.shared.src.scripting.contract_layer_classify_protocolrS   �/modules.shared.src.common.taxonomy_layer_entityrT   �,modules.shared.src.common.taxonomy_camera_vorU   �/modules.shared.src.common.taxonomy_world_entityrV   �0modules.shared.src.common.taxonomy_camera_entityrW   �-modules.shared.src.common.taxonomy_base_eventrX   rY   rZ   r[   r\   �/modules.shared.src.common.taxonomy_common_typesr]   �*modules.shared.src.common.taxonomy_base_vor^   �(modules.shared.src.common.contract_portsr_   �SharedPsdReaderPortrw  ry  �DARKEN�MULTIPLY�
COLOR_BURN�LINEAR_BURN�LIGHTEN�SCREEN�COLOR_DODGE�LINEAR_DODGE�ADD�OVERLAY�
SOFT_LIGHT�
HARD_LIGHT�VIVID_LIGHT�LINEAR_LIGHT�	PIN_LIGHT�HARD_MIX�
DIFFERENCE�	EXCLUSION�SUBTRACT�DIVIDE�HUE�
SATURATION�COLOR�
LUMINOSITYr  �AdapterMixinru   r�  r~   r{   �<module>r�     sp  ��� 
� � 3� 3� � � � N�� � � � �&� � �� �
� 
� 
� 
�	� 	� 	�� � � � �(�� H� H� G� I�� � A� B��!�
�I���!� �I���!�
 �I���!� �I���
!� �I� � �!� �I�!�!�!� �I���!� �I���!� �I�!�!�!� �I�"�"�!� �I�M�M�!�  �I���!!�" �I� � �#!�$ �I� � �%!�& �I�!�!�'!�( �I�"�"�)!�* �I���+!�, �I���
�I� � �
�I���
�I���
�I���
�I�M�M�
�I� � �
�I�O�O�
�I� � �A!��Hi �l�L� i r~   
```

---

## File: modules/scripting/src/__pycache__/root_scripting_container.cpython-311.pyc

```python
�

    u]Oj�	  �                   �   � d Z ddlmZ ddlmZ ddlmZmZ ddlm	Z	 ddl
mZ ddlm
Z
 ddlmZ dd	lmZ dd
lmZ ddlmZ  G d� d
�  �        ZdS )uC   Scripting DI container — wires all scripting module dependencies.�    )�Optional)�ScriptingAgent)�classify_layer�
analyze_layer)�plan_narrative_from_layers)�create_timeline)�PsdInputPort)�AdapterPsdTools)�
save_manifest)�validate_module)�ScriptingCommandc                   ��   � e Zd ZdZddee         fd�Zedefd��   �         Z	ed� �   �         Z
edefd��   �         Zed	� �   �         Zed
� �   �         Z
ed� �   �         Zed� �   �         Zed
� �   �         Zed� �   �         ZdS )�ScriptingContainerz�DI container for the scripting module.

    Wires infrastructure adapters, capability functions, agent orchestrator,
    and surface command into a cohesive unit.
    N�psd_adapterc                 �X  � |p
t          �   �         | _        t          | _        t          | _        t          | _        t          | _	        t          | _        t          | _
        t          �   �         | _        | j        �                    | j        ��  �         t#          | j        �  �        | _        d S )N)�psd_input_port)r
   �_psd_adapterr   �_classify_layerr   �_analyze_layerr   �_plan_narrativer   �_create_timeliner   �_save_manifestr   �_validate_moduler   �
_orchestrator�wirer
   �_command)�selfr   s     �1modules/scripting/src/root_scripting_container.py�__init__zScriptingContainer.__init__   s�   � �'�<�?�+<�+<���  .���+���9��� /���+��� /��� ,�-�-�������t�/@��A�A�A� )��);�<�<��
�
�
�    �returnc                 �   � | j         S �N)r   �r   s    r   �commandzScriptingContainer.command/   s
   � ��}�r    c                 �   � | j         S r#   )r   r$   s    r   �orchestratorzScriptingContainer.orchestrator3   s   � ��!�!r    c                 �   � | j         S r#   )r   r$   s    r   r   zScriptingContainer.psd_adapter7   s   � �� � r    c                 �   � | j         S r#   )r   r$   s    r   r   z!ScriptingContainer.classify_layer;   �   � ��#�#r    c                 �   � | j         S r#   )r   r$   s    r   r   z ScriptingContainer.analyze_layer?   �   � ��"�"r    c                 �   � | j         S r#   )r   r$   s    r   �plan_narrativez!ScriptingContainer.plan_narrativeC   r*   r    c                 �   � | j         S r#   )r   r$   s    r   r   z"ScriptingContainer.create_timelineG   �   � ��$�$r    c                 �   � | j         S r#   )r   r$   s    r   r   z ScriptingContainer.save_manifestK   r,   r    c                 �   � | j         S r#   )r   r$   s    r   r   z"ScriptingContainer.validate_moduleO   r0   r    r#   )�__name__�
__module__�__qualname__�__doc__r   r	   r   �propertyr
   r%   r'   r   r   r   r.   r   r   r   � r    r   r   r      sO  � � � � � �� �=� =�H�\�$:� =� =� =� =�& ��)� � � � �X�� �"� "� �X�"� �!�\� !� !� !� �X�!� �$� $� �X�$� �#� #� �X�#� �$� $� �X�$� �%� %� �X�%� �#� #� �X�#� �%� %� �X�%� %� %r    r   N)r6   �typingr   �2modules.scripting.src.agent_scripting_orchestratorr   �1modules.scripting.src.capabilities_layer_pipeliner   r   �5modules.scripting.src.capabilities_narrative_pipeliner   �4modules.scripting.src.capabilities_timeline_pipeliner   �5modules.shared.src.scripting.contract_psd_reader_portr	   �5modules.scripting.src.infrastructure_psdtools_adapterr
   �2modules.scripting.src.capabilities_output_pipeliner   �-modules.scripting.src.capabilities_validationr   �/modules.scripting.src.surface_scripting_commandr
   r   r8   r    r   �<module>rC      s  �� I� I� � � � � � � M� M� M� M� M� M�� � � � � � � �� � � � � � Q� P� P� P� P� P� N� N� N� N� N� N� Q� Q� Q� Q� Q� Q� L� L� L� L� L� L� I� I� I� I� I� I� L� L� L� L� L� L�<%� <%� <%� <%� <%� <%� <%� <%� <%� <%r    
```

---

## File: modules/scripting/src/__pycache__/root_scripting_container.cpython-314.pyc

```python
+
    u]Oj�	  �                   �   � R t ^ RIHt ^ RIHt ^ RIHtHt ^ RIH	t	 ^ RI
Ht ^ RIH
t
 ^ RIHt ^ RIHt ^ R	IHt ^ R
IHt  ! R R4      tR
# )uC   Scripting DI container — wires all scripting module dependencies.)�Optional)�ScriptingAgent)�classify_layer�
analyze_layer)�plan_narrative_from_layers)�create_timeline��PsdInputPort)�AdapterPsdTools)�
save_manifest)�validate_module��ScriptingCommandc                   ��   a � ] tR t^t o RtRV 3R lR llt]V 3R lR l4       t]R 4       t]V 3R lR	 l4       t	]R
 4       t
]R 4       t]R 4       t]R
 4       t
]R 4       t]R 4       tRtV tR# )�ScriptingContainerz�DI container for the scripting module.

Wires infrastructure adapters, capability functions, agent orchestrator,
and surface command into a cohesive unit.
Nc                �0   <� V ^8�  d   QhRS[ S[,          /# )�   �psd_adapter)r   r	   )�format�
__classdict__s   "��1modules/scripting/src/root_scripting_container.py�__annotate__�ScriptingContainer.__annotate__   s   �� � =� =�H�\�$:� =�    c                �Z  � T;'       g    \        4       V n        \        V n        \        V n        \        V n        \        V n	        \        V n        \        V n
        \        4       V n        V P                  P!                  V P                  R 7       \#        V P                  4      V n        R# ))�psd_input_portN)r
   �_psd_adapterr   �_classify_layerr   �_analyze_layerr   �_plan_narrativer   �_create_timeliner   �_save_manifestr   �_validate_moduler   �
_orchestrator�wirer   �_command)�selfr   s   &&r   �__init__�ScriptingContainer.__init__   s�   � �'�<�<�?�+<���  .���+���9��� /���+��� /��� ,�-��������t�/@�/@��A� )��);�);�<��
r   c                �    <� V ^8�  d   QhRS[ /# �r   �returnr
   )r   r   s   "�r   r   r   0   s   �� � � �)� r   c                �   � V P                   # �N)r%   �r&   s   &r   �command�ScriptingContainer.command/   s   � ��}�}�r   c                �   � V P                   # r-   )r#   r.   s   &r   �orchestrator�ScriptingContainer.orchestrator3   s   � ��!�!�!r   c                �    <� V ^8�  d   QhRS[ /# r*   r   )r   r   s   "�r   r   r   8   s   �� � !� !�\� !r   c                �   � V P                   # r-   )r   r.   s   &r   r   �ScriptingContainer.psd_adapter7   s   � �� � � r   c                �   � V P                   # r-   )r   r.   s   &r   r   �!ScriptingContainer.classify_layer;   �   � ��#�#�#r   c                �   � V P                   # r-   )r   r.   s   &r   r   � ScriptingContainer.analyze_layer?   �   � ��"�"�"r   c                �   � V P                   # r-   )r   r.   s   &r   �plan_narrative�!ScriptingContainer.plan_narrativeC   r9   r   c                �   � V P                   # r-   )r    r.   s   &r   r   �"ScriptingContainer.create_timelineG   �   � ��$�$�$r   c                �   � V P                   # r-   )r!   r.   s   &r   r   � ScriptingContainer.save_manifestK   r<   r   c                �   � V P                   # r-   )r"   r.   s   &r   r   �"ScriptingContainer.validate_moduleO   rB   r   )	r   r   r%   r    r#   r   r   r!   r"   r-   )�__name__�
__module__�__qualname__�__firstlineno__�__doc__r'   �propertyr/   r2   r   r   r   r>   r   r   r   �__static_attributes__�__classdictcell__)r   s   @r   r   r      s�   �� � ��=� =�& �� �� �"� �"� �!� �!� �$� �$� �#� �#� �$� �$� �%� �%� �#� �#� �%� �%r   r   N)rK   �typingr   �2modules.scripting.src.agent_scripting_orchestratorr   �1modules.scripting.src.capabilities_layer_pipeliner   r   �5modules.scripting.src.capabilities_narrative_pipeliner   �4modules.scripting.src.capabilities_timeline_pipeliner   �5modules.shared.src.scripting.contract_psd_reader_portr	   �5modules.scripting.src.infrastructure_psdtools_adapterr
   �2modules.scripting.src.capabilities_output_pipeliner   �-modules.scripting.src.capabilities_validationr   �/modules.scripting.src.surface_scripting_commandr   r   � r   r   �<module>rZ      s7   �� I� � M��� Q� N� Q� L� I� L�<%� <%r   
```

---

## File: modules/scripting/src/__pycache__/surface_scripting_command.cpython-314.pyc

```python
+
    �YOj  �                   �N   � R t ^ RIHtHtHt ^ RIHt ^ RIHtH	t	  ! R R4      t
R# )uG   Scripting surface — CLI command entry point for scripting operations.)�Any�Dict�Optional��ScriptingAggregate)�
PsdFilePathVO�TimelineConfigVOc                   �   a � ] tR t^	t o RtV 3R lR ltV 3R lR ltV 3R lR ltV 3R lR	 ltRV 3R lR llt	R
t
V tR
# )�ScriptingCommandz�CLI command handler for scripting operations.

Accepts high-level user requests and delegates to the scripting
orchestrator (agent layer) via the aggregate contract.
c                �    <� V ^8�  d   QhRS[ /# )�   �orchestratorr   )�format�
__classdict__s   "��T/home/raka/Projects/psd-timelapse/modules/scripting/src/surface_scripting_command.py�__annotate__�ScriptingCommand.__annotate__   s   �� � *� *�%7� *�    c                �   � Wn         R # �N��
_orchestrator)�selfr
   s   &&r   �__init__�ScriptingCommand.__init__   s   � �)�r   c                �B   <� V ^8�  d   QhRS[ RS[RS[S[ S[3,          /# )r   �	file_path�kwargs�return)�strr   r   )r   r   s   "�r   r   r      s*   �� � 7� 7�3� 7�#� 7�$�s�C�x�.� 7r   c                �   �  V P                   P                  ! \        V4      3/ VB pRRRV/#   \         d   pRRR\	        T4      /u Rp?# Rp?ii ; i)z�Parse a PSD file into an animation plan.

Args:
    file_path: Path to the PSD file.
    **kwargs: Additional options (progress_callback, etc.).

Returns:
    Dict with status and animation plan data.
�successT�planF�errorN�r   �	parse_psdr   �	Exceptionr   )r   r   r   r"   �es   &&,  r   �	run_parse�ScriptingCommand.run_parse   sY   � �	7��%�%�/�/�
�i�0H�S�F�S�D��t�V�T�2�2��� 	7��u�g�s�1�v�6�6��	7�s   �+. �A�A
�A�
Ac                �<   <� V ^8�  d   QhRS[ RS[S[ S[3,          /# �r   r   r   �r   r   r   )r   r   s   "�r   r   r   #   �#   �� � 
7� 
7�c� 
7�d�3��8�n� 
7r   c                �   �  V P                   P                  \        V4      4      pRRRV/#   \         d   pRRR\	        T4      /u Rp?# Rp?ii ; i)z�Classify layers in a PSD file.

Args:
    file_path: Path to the PSD file.

Returns:
    Dict with status and classification results.
r!   Tr"   Fr#   Nr$   )r   r   r"   r'   s   &&  r   �run_classify�ScriptingCommand.run_classify#   sT   � �	7��%�%�/�/�
�i�0H�I�D��t�V�T�2�2��� 	7��u�g�s�1�v�6�6��	7��   �), �A�A�A�Ac                �<   <� V ^8�  d   QhRS[ RS[S[ S[3,          /# r+   r,   )r   r   s   "�r   r   r   2   r-   r   c                �   �  V P                   P                  \        V4      4      pRRRV/#   \         d   pRRR\	        T4      /u Rp?# Rp?ii ; i)zoValidate PSD structure.

Args:
    file_path: Path to the PSD file.

Returns:
    Dict with validation status.
r!   T�
validationFr#   N)r   �validate_psdr   r&   r   )r   r   �resultr'   s   &&  r   �run_validate�ScriptingCommand.run_validate2   sT   � �	7��'�'�4�4�]�9�5M�N�F��t�\�6�:�:��� 	7��u�g�s�1�v�6�6��	7�r1   Nc          
      �X   <� V ^8�  d   QhRS[ RS[S[,          RS[RS[S[ S[3,          /# )r   r   �timeline_configr   r   )r   r   r   r   r   )r   r   s   "�r   r   r   A   sA   �� � %7� %7��%7� "�"2�3�%7� �	%7�
 
�c�3�h��%7r   c                ��  �  \        V4      pVP                  RR4      pV P                  P                  ! V3/ VB p\	        VRV4      pV P                  P                  V4      pV P                  P
                  WuR7      p	V P                  P                  WrR7      p
V P                  P                  V
4      pRRRVR	VR
V	RV
RV/#   \         d   pRR
R\        T4      /u Rp?# Rp?ii ; i)u;  Execute the full scripting pipeline: parse → classify → narrative → timeline → manifest.

Args:
    file_path: Path to the PSD file.
    timeline_config: Optional timeline configuration.
    **kwargs: Additional options forwarded to parse_psd.

Returns:
    Dict with status and all pipeline stage results.
�project_key�PSDTL�layers)r<   )�configr!   Tr"   �classification�	narrative�timeline�manifestFr#   N)r   �popr   r%   �getattr�classify_layers�plan_narrative�generate_timeline�generate_manifestr&   r   )
r   r   r:   r   �psd_pathr<   r"   r>   r@   rA   rB   rC   r'   s
   &&&,         r   �run_pipeline�ScriptingCommand.run_pipelineA   s�   � � 	7�$�Y�/�H� �*�*�]�G�<�K��%�%�/�/��C�F�C�D��T�8�T�2�F�!�/�/�?�?��G�N��*�*�9�9�&�9�Z�I��)�)�;�;�F�;�[�H��)�)�;�;�H�E�H� �4��� �.��Y��H��H�
� 
�� � 	7��u�g�s�1�v�6�6��	7�s   �CC �C)�C$�C)�$C)r   r   )�__name__�
__module__�__qualname__�__firstlineno__�__doc__r   r(   r/   r7   rK   �__static_attributes__�__classdictcell__)r   s   @r   r
   r
   	   sA   �� � ��*� *�7� 7� 
7� 
7�
7� 
7�%7� %7� %7r   r
   N)rQ   �typingr   r   r   �9modules.shared.src.scripting.contract_scripting_aggregater   �6modules.shared.src.scripting.taxonomy_scripting_psd_vor   r   r
   � r   r   �<module>rX      s    �� M� &� &� X� b�]7� ]7r   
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
from modules.shared.src.common.taxonomy_layer_entity import VisualLayer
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

from __future__ import annotations

from typing import List

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BACKGROUND_COVERAGE_THRESHOLD,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    MAX_DURATION,
    MIN_DURATION,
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
    LayerEntity,
    ResultBox,
    Err,
    Ok,
    HierarchyResult,
    SequencingStrategy,
)
from modules.shared.src.common.taxonomy_layer_entity import VisualLayer

ActionType = RevealStyleVO


# --- Classifier ---


def classify_layer(layer: "VisualLayer") -> "ClassificationResult":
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
) -> "LayerAnalysis":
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


def classify_all_layers(layers: list[LayerEntity]) -> dict[str, "LayerClassification"]:
    return {layer.id: classify_layer(layer) for layer in layers}


def analyze_layers(
    layers: list[LayerEntity], canvas_width: int, canvas_height: int
) -> list["LayerAnalysis"]:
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
from modules.shared.src.common.taxonomy_camera_vo import WorldCoordinate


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

from __future__ import annotations

from typing import Dict, List, Tuple

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    SCRIPTING_MODULE_NAME,
)
from modules.shared.src.scripting.contract_scripting_protocol import (
    STATUS_ERROR,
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


def resolve_compliance_level(raw: str) -> "PsdComplianceLevel":
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return PsdComplianceLevel(normalized.lower())
    except ValueError:
        try:
            return PsdComplianceLevel[normalized]
        except KeyError:
            return next(iter(PsdComplianceLevel))


def has_critical_issues(result: "PsdValidationResult") -> bool:
    if not hasattr(result, "issues"):
        return False
    return any(
        getattr(issue, "severity", "").lower() == "critical" for issue in result.issues
    )


def count_issues(result: "PsdValidationResult") -> int:
    if not hasattr(result, "issues"):
        return 0
    return len(result.issues)


def validate_psd_integrity(
    constraints: "PsdIntegrityConstraints", spec: "SpecPsdIntegrity"
) -> "PsdValidationResult":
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
    rules: List["ValidationRuleValue"], plan_spec: "SpecRenderable"
) -> "ResultBox":
    for rule in rules:
        if isinstance(rule, ValidationRule) and not rule.validate(plan_spec):
            return ResultBox(Err(f"Validation rule failed: {rule.name}"))

    return ResultBox(Ok("Integrity verified"))


def _check_validate_inputs_importable() -> Tuple[str, str]:
    try:
        from modules.scripting.src.capabilities_layer_pipeline import (
            validate_psd_layers,
        )

        if callable(validate_psd_layers):
            return ("validate_inputs", STATUS_OK)
    except ImportError:
        pass

    return ("validate_inputs", STATUS_ERROR)


def _check_manifest_compliance() -> Tuple[str, str]:
    try:
        from modules.scripting.src import __doc__ as module_docstring

        if module_docstring and "Manifest" in (module_docstring or ""):
            return ("manifest_compliance", STATUS_OK)
    except (ImportError, AttributeError):
        pass

    return ("manifest_compliance", STATUS_ERROR)


def validate_module() -> "ModuleValidationReport":
    errors: List[str] = []
    checks: Dict[str, str] = {}

    check_name, status = _check_validate_inputs_importable()
    checks[check_name] = status
    if status == STATUS_ERROR:
        errors.append(f"{SCRIPTING_MODULE_NAME}: validate_inputs not importable")

    check_name, status = _check_manifest_compliance()
    checks[check_name] = status
    if status == STATUS_ERROR:
        errors.append(f"{SCRIPTING_MODULE_NAME}: missing Manifest section in docstring")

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
from psd_tools import PSDImage

from modules.shared.src.scripting.contract_psd_reader_port import (
    PsdInputPort,
    PsdReaderPort,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    RevealStyleVO,
    LayerNameVO,
    ProjectKeyVO,
    ReasonVO,
    ErrorMessageVO,
    CoverageRatioVO,
    AspectRatioVO,
    CanvasWidthVO,
    CanvasHeightVO,
    LayerCountVO,
    NarratorVO,
    ManifestPathVO,
    BackgroundLayerIdsVO,
    SequenceIndexVO,
    SegmentIdVO,
    DirectionVO,
    ScriptingModuleNameVO,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    NarrativePerspective,
    SimulationMode,
    NarrativeDecision,
    PlanningContext,
    SequencePlan,
    TimelineValue,
    TransitionValue,
    RenderSegmentValue,
    HistoryEntry,
    DesignNarrative,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
    TemperamentStyle,
    SpeedProfile,
    HesitationProfile,
    VariationMode,
    VariationProfile,
    AlgorithmicTemperament,
)
from modules.shared.src.scripting.taxonomy_scripting_domain_event import (
    PSDParsedEvent,
    LayerAnalyzedEvent,
    TimelineGeneratedEvent,
    ScriptingFailedEvent,
    LayerClassifiedEvent,
    NarrativePlannedEvent,
    TimelineOrderedEvent,
    DecisionOverriddenEvent,
    TemperamentAppliedEvent,
    HesitationOccurredEvent,
    VariationAddedEvent,
    SpeedChangedEvent,
)
from modules.shared.src.scripting.taxonomy_scripting_error import (
    ScriptingError,
    PsdNotFoundError,
    PsdParseError,
    LayerClassificationError,
    TimelinePlanningError,
    ValidationError,
    ProjectKeyError,
    ManifestGenerationError,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    OUTRO_DURATION,
    DEFAULT_ACTION_DURATION,
    MIN_DURATION,
    MAX_DURATION,
    SCRIPTING_MODULE_NAME,
    BACKGROUND_COVERAGE_THRESHOLD,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    FPS,
    MANIFEST_HEADER,
    PROJECT_KEY_PATTERN,
)
from modules.shared.src.scripting.contract_scripting_orchestrator_protocol import (
    ScriptingAgent,
)
from modules.shared.src.scripting.contract_layer_classify_protocol import (
    LayerClassifierProtocol,
)
from modules.shared.src.common.taxonomy_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_layer_vo import LayerName
from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId
from modules.shared.src.common.taxonomy_camera_vo import WorldCoordinate
from modules.shared.src.common.taxonomy_world_entity import WorldEntity
from modules.shared.src.common.taxonomy_camera_entity import CameraEntity
from modules.shared.src.common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    ScriptingEventName,
)
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_base_vo import ContentType
from modules.shared.src.common.contract_ports import (
    PsdReaderPort as SharedPsdReaderPort,
)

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
        self._psd_cache: Dict[str, PSDImage] = {}

    def validate_psd(self, file_path: str) -> bool:
        """
        Validate if a file is a valid PSD.

        Args:
            file_path: Path to the file to validate.

        Returns:
            True if the file is a valid PSD, False otherwise.
        """
        file_path = str(file_path)
        if not os.path.exists(file_path):
            return False

        if not file_path.lower().endswith((".psd", ".psb", ".pdd")):
            return False

        try:
            # Lightweight header check
            psd = PSDImage.open(file_path)
            return psd is not None
        except Exception:
            return False

    def load(self, file_path: str) -> WorldEntity:
        """
        End-to-end load of PSD into a WorldEntity aggregate.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Fully populated WorldEntity with Scene and Layers.
        """
        file_path = str(file_path)
        # 1. Get PSD Metadata
        info = self.get_psd_info(file_path)

        # 2. Parse Layers to DTOs
        dtos = self.load_psd(file_path)

        # 3. Create Identity
        psd_name = os.path.basename(file_path)
        world_uuid = uuid4()

        identity = PersistentIdentity(
            uuid=Uuid(world_uuid),
            name=psd_name,
            category="world",
            status=IdentityStatus.ACTIVE,
            metadata=IdentityMetadata(
                created_at=datetime.now(), updated_at=datetime.now(), version=1
            ),
        )

        # 4. Define Resolution
        resolution = Resolution(
            width=info.get("width", 800), height=info.get("height", 600)
        )

        # 5. Initialize World Entity
        world = WorldEntity(identity=identity, resolution=resolution)

        # 6. Map DTOs to Entities
        layer_map: Dict[str, LayerEntity] = {}

        # First pass: Create entities
        for dto in dtos:
            entity = self._map_dto_to_entity(dto)
            layer_map[dto.layer_id] = entity

        # Second pass: Reconstruct hierarchy
        for dto in dtos:
            entity = layer_map[dto.layer_id]
            if dto.parent_id and dto.parent_id in layer_map:
                parent = layer_map[dto.parent_id]
                parent.children.append(entity)
                entity.parent_id = LayerId(dto.parent_id)
            else:
                # Root level
                world.calculate_add_layer(entity)

        return world

    def _map_dto_to_entity(self, dto: PsdLayerDTO) -> LayerEntity:
        """Helper to convert PsdLayerDTO to LayerEntity."""
        # Convert opacity from 0-255 (likely from psd-tools) to 0.0-1.0 Opacity VO
        # PsdLayerDTO opacity is usually 0-255
        opacity_vo = Opacity.from_255(dto.opacity)

        # PSD coordinates (dto.left/top) are Top-Left, but Transform needs Center-based position
        center_x = dto.left + dto.width / 2
        center_y = dto.top + dto.height / 2

        transform = Transform(
            position=Vector2(center_x, center_y),
            size=Vector2(dto.width, dto.height),
            opacity=opacity_vo,
            rotation=Angle.zero(),  # PSD doesn't easily give direct rotation per layer without complex parsing
            scale=Vector2(1.0, 1.0),
        )

        kind = LayerKind.GROUP if dto.is_group else LayerKind.PIXEL

        # Extract image data via psd-tools .topil() if available
        metadata_dict = dto.metadata.copy() if dto.metadata else {}
        if dto.raw_reference and not dto.is_group:
            # We don't try to catch exceptions here so that failures are noisy in tests
            # Though an exception catch might be safer in production
            try:
                pil_image = dto.raw_reference.topil()
                if pil_image:
                    metadata_dict["image_data"] = pil_image
            except Exception:
                pass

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
        """
        Load a PSD file and extract its layers as DTOs.

        Implementation ensures flattened list of DTOs with hierarchy info
        for reconstruction.

        Args:
            file_path: Path to the PSD file.

        Returns:
            List of PsdLayerDTO representing all layers in the PSD.

        Raises:
            FileNotFoundError: If the PSD file doesn't exist.
            ValueError: If the file is not a valid PSD.
        """
        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)
            self._psd_cache[file_path] = psd
            dtos = []

            # Recursively process layers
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
        """
        Recursively process PSD layers and groups.

        Args:
            parent_node: psd-tools node (PSDImage, Layer, or Group)
            dtos: List to append DTOs to
            parent_id: ID of the parent layer (None for root)
            depth: Current recursion depth
        """
        # Iterate through layers (psd-tools iterates in visual order: top to bottom)
        for idx, layer in enumerate(parent_node):
            layer_id = self._generate_layer_id(layer, idx, depth)

            # Extract layer properties
            bbox = layer.bbox
            left, top, width, height = self._extract_bbox(bbox)

            # Map blend mode
            blend_mode_key = self._extract_blend_mode_key(layer)

            # Check for special layer types
            is_text = self._is_text_layer(layer)
            is_clipping_mask = self._has_clipping_mask(layer)
            has_effects = self._has_layer_effects(layer)

            # Collect effects list
            effects = []
            if has_effects:
                effects = self._extract_layer_effects(layer)

            # Build metadata
            metadata = {
                "depth": depth,
                "is_text": is_text,
                "is_clipping_mask": is_clipping_mask,
                "has_effects": has_effects,
                "kind": str(layer.kind) if hasattr(layer, "kind") else "unknown",
            }

            # Add text-specific metadata
            if is_text:
                metadata["text_info"] = self._extract_text_info(layer)

            # Create DTO
            dto = PsdLayerDTO(
                name=layer.name or f"Layer_{layer_id}",
                layer_id=layer_id,
                is_visible=layer.visible,
                left=left,
                top=top,
                width=width,
                height=height,
                opacity=layer.opacity,  # Native PSD 0-255
                blend_mode_key=blend_mode_key,
                parent_id=parent_id,
                is_group=layer.is_group(),
                child_layers=[],  # Will be populated during recursion
                metadata=metadata,
                effects=effects,
                raw_reference=layer,  # Transient reference for image extraction
            )

            dtos.append(dto)

            # Update parent's child_layers if we have a parent
            if parent_id:
                for parent_dto in dtos:
                    if parent_dto.layer_id == parent_id:
                        parent_dto.child_layers.append(layer_id)
                        break

            # Recurse into groups
            if layer.is_group():
                self._process_layers(layer, dtos, parent_id=layer_id, depth=depth + 1)

    def _generate_layer_id(self, layer: Any, idx: int, depth: int) -> str:
        """Generate a unique layer ID."""
        # Use layer_id from psd-tools if available, otherwise generate one
        if hasattr(layer, "layer_id") and layer.layer_id is not None:
            return f"layer_{layer.layer_id}"
        return f"layer_{depth}_{idx}_{id(layer)}"

    def _extract_bbox(
        self, bbox: Optional[Tuple[int, int, int, int]]
    ) -> Tuple[int, int, int, int]:
        """Extract and normalize bounding box."""
        if bbox is None:
            return (0, 0, 0, 0)
        left, top, right, bottom = bbox
        width = max(0, right - left)
        height = max(0, bottom - top)
        return (left, top, width, height)

    def _extract_blend_mode_key(self, layer: Any) -> str:
        """Extract blend mode key from layer."""
        try:
            if hasattr(layer, "blend_mode"):
                mode = layer.blend_mode
                # Handle enum or string
                if hasattr(mode, "name"):
                    # Try to get the key from the enum name
                    mode_name = mode.name.lower()
                    # Map common variations
                    for key, blend_mode in BLEND_MODE_MAP.items():
                        if blend_mode.value == mode_name:
                            return key
                    return mode_name
                return str(mode).lower()
        except Exception:
            pass
        return "norm"  # Default to normal

    def _is_text_layer(self, layer: Any) -> bool:
        """Check if layer is a text layer."""
        if hasattr(layer, "kind"):
            return layer.kind == "type"
        return False

    def _has_clipping_mask(self, layer: Any) -> bool:
        """Check if layer has clipping mask."""
        if hasattr(layer, "clipping_mask"):
            return layer.clipping_mask is not None
        return False

    def _has_layer_effects(self, layer: Any) -> bool:
        """Check if layer has effects (layer styles)."""
        if hasattr(layer, "effects"):
            return len(layer.effects) > 0 if layer.effects else False
        return False

    def _extract_layer_effects(self, layer: Any) -> List[str]:
        """Extract list of layer effect names."""
        effects = []
        if hasattr(layer, "effects") and layer.effects:
            for effect in layer.effects:
                if hasattr(effect, "kind"):
                    effects.append(effect.kind)
                else:
                    effects.append(str(effect))
        return effects

    def _extract_text_info(self, layer: Any) -> Dict[str, Any]:
        """Extract text layer specific information."""
        info = {}
        if hasattr(layer, "resource_dict") and layer.resource_dict:
            # Try to extract text content if available
            pass
        if hasattr(layer, "transform"):
            info["has_transform"] = True
        return info

    def get_psd_info(self, file_path: str) -> Dict[str, Any]:
        """
        Get comprehensive PSD file info without full parsing.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Dict with size, layer_count, color_mode, resolution, etc.

        Raises:
            FileNotFoundError: If PSD file doesn't exist.
            ValueError: If failed to get PSD info.
        """
        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)

            # Extract color mode name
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

            # Get DPI from resolution info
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

    def _extract_dpi(self, psd: PSDImage) -> Dict[str, Any]:
        """Extract DPI information from PSD."""
        result = {"dpi": 72, "dpi_x": 72, "dpi_y": 72}  # Default

        try:
            if hasattr(psd, "resolution_info") and psd.resolution_info:
                res_info = psd.resolution_info
                if hasattr(res_info, "horizontal"):
                    result["dpi_x"] = float(res_info.horizontal)
                if hasattr(res_info, "vertical"):
                    result["dpi_y"] = float(res_info.vertical)
                # Use horizontal as general DPI
                result["dpi"] = result["dpi_x"]
        except Exception:
            pass

        return result

    def extract_layer_image(
        self, file_path: str, layer_id: str, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        """
        Extract and rasterize a layer's image as a numpy array (RGBA).

        Args:
            file_path: Path to the PSD file.
            layer_id: ID of the layer to extract.
            apply_effects: Whether to apply layer effects during rasterization.

        Returns:
            Numpy array with shape (H, W, 4) in RGBA format, or None if empty layer.

        Raises:
            FileNotFoundError: If PSD file doesn't exist.
            ValueError: If layer not found or extraction fails.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        # Load PSD if not cached
        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]

        # Find the layer by ID
        layer = self._find_layer_by_id(psd, layer_id)
        if layer is None:
            raise ValueError(f"Layer '{layer_id}' not found in PSD")

        return self._rasterize_layer(layer, apply_effects)

    def _find_layer_by_id(self, psd: PSDImage, layer_id: str) -> Optional[Any]:
        """Find a layer by its ID in the PSD tree."""
        for layer in psd.descendants():
            if hasattr(layer, "layer_id") and f"layer_{layer.layer_id}" == layer_id:
                return layer
        return None

    def _rasterize_layer(
        self, layer: Any, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        """
        Rasterize a layer to a numpy array.

        Args:
            layer: psd-tools Layer object.
            apply_effects: Whether to apply layer effects.

        Returns:
            Numpy array (H, W, 4) in RGBA format, or None if empty.
        """
        try:
            # Get PIL image from layer
            pil_image = layer.composite(apply_effects=apply_effects)

            if pil_image is None:
                return None

            # Convert to RGBA if needed
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")

            # Convert to numpy array
            return np.array(pil_image)

        except Exception:
            # For empty layers or layers without pixel data
            return None

    def extract_all_layer_images(
        self, file_path: str, apply_effects: bool = True
    ) -> Dict[str, Optional[np.ndarray]]:
        """
        Extract images for all layers in the PSD.

        Args:
            file_path: Path to the PSD file.
            apply_effects: Whether to apply layer effects.

        Returns:
            Dict mapping layer_id to numpy array (H, W, 4) RGBA.
        """
        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]
        images = {}

        for layer in psd.descendants():
            layer_id = (
                f"layer_{layer.layer_id}"
                if hasattr(layer, "layer_id")
                else f"layer_{id(layer)}"
            )
            images[layer_id] = self._rasterize_layer(layer, apply_effects)

        return images

    def get_blend_mode(self, blend_mode_key: str) -> BlendMode:
        """
        Convert a PSD blend mode key to our BlendMode enum.

        Args:
            blend_mode_key: The PSD blend mode key (e.g., 'norm', 'mul ').

        Returns:
            BlendMode enum value.
        """
        return BLEND_MODE_MAP.get(blend_mode_key, BlendMode.NORMAL)

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        import psd_tools

        return AdapterInfo(
            name="PsdTools PSD Parser",
            version="2.0.0",
            library_name="psd-tools",
            library_version=getattr(psd_tools, "__version__", "unknown"),
            capabilities=(
                "psd_parsing",
                "layer_extraction",
                "metadata_extraction",
                "image_rasterization",
                "blend_mode_mapping",
                "text_layer_detection",
                "clipping_mask_handling",
            ),
        )

    def health_check(self) -> bool:
        """Check if psd-tools library is available."""
        try:
            import psd_tools

            return True
        except ImportError:
            return False

    def clear_cache(self) -> None:
        """Clear the internal PSD cache."""
        self._psd_cache.clear()

    # --- PsdReaderPort implementation (open/get_layers; extract_layer_image
    #     already defined above) ---

    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        """Open a PSD file and return its root layer as a VisualLayer handle."""
        return VisualLayer(
            layer_id=LayerId(str(_path.value)),
            name=LayerName(value=os.path.basename(str(_path.value))),
            z_layer=ZLayer(0),
        )

    def get_layers(self, _handle: VisualLayer) -> List[VisualLayer]:
        """Extract layer info from a PSD handle (returns the handle as a single layer)."""
        return [_handle]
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

## File: modules/shared/src/common/__init__.py

```python
"""
Module: shared.common

Tujuan:
    Menyediakan shared types (taxonomy/contract) yang digunakan oleh semua feature modules.

Masalah:
    Tanpa central shared types, setiap module akan mendefinisikan ulang types yang sama,
    menyebabkan duplication dan inconsistency.

Solusi:
    Mendefinisikan common types sebagai single source of truth untuk base VOs, entities,
    errors, events, dan contract interfaces yang dibutuhkan lintas feature.
"""

# Taxonomy - Base types (explicit imports per AES203)
from .taxonomy_base_vo import CameraKeyframe, CompositionOrder, ZLayer
from .taxonomy_common_vo import (
    BlendMode,
    ContentType,
    Duration,
    EasingType,
    FrameRate,
    LayerKind,
    PixelDimension,
    RevealStyle,
    Resolution,
    Vector2,
    WorldCoordinate,
)
from .taxonomy_document_vo import (
    BaseValueObject,
    ByteSize,
    Color,
    ColorMode,
    DocumentConfig,
    FilePath,
    IdentityMetadata,
    LayerId,
    Opacity,
    PersistentIdentity,
    Timestamp,
    Uuid,
)
from .taxonomy_document_entity import DocumentEntity
from .taxonomy_layer_vo import (
    LayerConfig,
    LayerCount,
    LayerName,
    LayerOpacity,
    LayerPosition,
    LayerVisibility,
)
from .taxonomy_layer_entity import VisualHierarchy, VisualLayer

__all__ = [
    # Base taxonomy
    "BaseValueObject",
    "BlendMode",
    "Opacity",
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
    # Common VOs
    "Uuid",
    "Timestamp",
    "LayerId",
    "FilePath",
    "ByteSize",
    "Color",
    "ColorMode",
    # Layer taxonomy
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
    "VisualLayer",
    "VisualHierarchy",
    # Document taxonomy
    "DocumentConfig",
    "IdentityMetadata",
    "PersistentIdentity",
    "DocumentEntity",
]
```

---

## File: modules/shared/src/common/contract_animator_port_protocol.py

```python
# PURPOSE: Shared animator port protocol for cross-feature use

from typing import Any, Protocol


class AnimatorProtocol(Protocol):
    """Protocol for Animation Controller."""

    def update(self, action: Any | None, progress: float) -> None: ...
    def get_layer_state(self, layer_id: str) -> Any: ...
```

---

## File: modules/shared/src/common/taxonomy_base_event.py

```python
# PURPOSE: Base event types for domain event bus

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from .taxonomy_common_vo import (
    Uuid,
    Timestamp,
    FrameCount,
    FrameNumber,
    RevealStyle,
    EasingType,
)
from .taxonomy_base_vo import ContentType

try:
    from .taxonomy_base_vo import LayerId
except ImportError:

    @dataclass(frozen=True)
    class LayerId:
        value: str = ""


from .taxonomy_camera_vo import ZoomLevel
from .taxonomy_layer_vo import LayerCount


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


class LifecycleEventName:
    """Lifecycle event name constants."""

    JOB_SUBMITTED = LIFECYCLEEVENTNAME_JOB_SUBMITTED
    JOB_STARTED = LIFECYCLEEVENTNAME_JOB_STARTED
    JOB_COMPLETED = LIFECYCLEEVENTNAME_JOB_COMPLETED
    JOB_FAILED = LIFECYCLEEVENTNAME_JOB_FAILED
    JOB_CANCELLED = LIFECYCLEEVENTNAME_JOB_CANCELLED


class ProgressEventName:
    """Progress event name constants."""

    PHASE_CHANGED = PROGRESSEVENTNAME_PHASE_CHANGED
    FRAME_COMPLETED = PROGRESSEVENTNAME_FRAME_COMPLETED
    PROGRESS_UPDATED = PROGRESSEVENTNAME_PROGRESS_UPDATED
    ETA_UPDATED = PROGRESSEVENTNAME_ETA_UPDATED


class ScriptingEventName:
    """Scripting event name constants."""

    PSD_PARSED = SCRIPTINGEVENTNAME_PSD_PARSED
    LAYER_ANALYZED = SCRIPTINGEVENTNAME_LAYER_ANALYZED
    TIMELINE_GENERATED = SCRIPTINGEVENTNAME_TIMELINE_GENERATED
    SCRIPTING_FAILED = SCRIPTINGEVENTNAME_SCRIPTING_FAILED
    LAYER_CLASSIFIED = SCRIPTINGEVENTNAME_LAYER_CLASSIFIED


class AnimationEventName:
    """Animation event name constants."""

    ANIMATION_STARTED = ANIMATIONEVENTNAME_ANIMATION_STARTED
    ANIMATION_COMPLETED = ANIMATIONEVENTNAME_ANIMATION_COMPLETED
    BRUSH_STROKE_ANIMATED = ANIMATIONEVENTNAME_BRUSH_STROKE_ANIMATED
    DRAG_ANIMATED = ANIMATIONEVENTNAME_DRAG_ANIMATED
    KEYFRAME_INTERPOLATED = ANIMATIONEVENTNAME_KEYFRAME_INTERPOLATED
    ANIMATION_FAILED = ANIMATIONEVENTNAME_ANIMATION_FAILED


class CompositingEventName:
    """Compositing event name constants."""

    COMPOSITING_STARTED = COMPOSITINGEVENTNAME_COMPOSITING_STARTED
    COMPOSITING_COMPLETED = COMPOSITINGEVENTNAME_COMPOSITING_COMPLETED
    FRAME_COMPOSITED = COMPOSITINGEVENTNAME_FRAME_COMPOSITED
    BLEND_MODE_APPLIED = COMPOSITINGEVENTNAME_BLEND_MODE_APPLIED
    CURSOR_OVERLAY_ADDED = COMPOSITINGEVENTNAME_CURSOR_OVERLAY_ADDED
    UI_OVERLAY_ADDED = COMPOSITINGEVENTNAME_UI_OVERLAY_ADDED
    COMPOSITING_FAILED = COMPOSITINGEVENTNAME_COMPOSITING_FAILED


class CameraEventName:
    """Camera event name constants."""

    CAMERA_MOVED = CAMERAEVENTNAME_CAMERA_MOVED
    ZOOM_CHANGED = CAMERAEVENTNAME_ZOOM_CHANGED
    VIEWPORT_UPDATED = CAMERAEVENTNAME_VIEWPORT_UPDATED
    CAMERA_PATH_COMPUTED = CAMERAEVENTNAME_CAMERA_PATH_COMPUTED
    CAMERA_FAILED = CAMERAEVENTNAME_CAMERA_FAILED


class TemperamentEventName:
    """Temperament event name constants."""

    TEMPERAMENT_APPLIED = TEMPERAMENTEVENTNAME_TEMPERAMENT_APPLIED
    HESITATION_OCCURRED = TEMPERAMENTEVENTNAME_HESITATION_OCCURRED
    VARIATION_ADDED = TEMPERAMENTEVENTNAME_VARIATION_ADDED
    SPEED_CHANGED = TEMPERAMENTEVENTNAME_SPEED_CHANGED


class RenderingEventName:
    """Rendering event name constants."""

    ENCODING_STARTED = RENDERINGEVENTNAME_ENCODING_STARTED
    ENCODING_PROGRESS = RENDERINGEVENTNAME_ENCODING_PROGRESS
    ENCODING_COMPLETED = RENDERINGEVENTNAME_ENCODING_COMPLETED
    ENCODING_FAILED = RENDERINGEVENTNAME_ENCODING_FAILED
    OUTPUT_GENERATED = RENDERINGEVENTNAME_OUTPUT_GENERATED


class DecisionEventName:
    """Decision event name constants."""

    LAYER_CLASSIFIED = DECISIONEVENTNAME_LAYER_CLASSIFIED
    NARRATIVE_PLANNED = DECISIONEVENTNAME_NARRATIVE_PLANNED
    TIMELINE_ORDERED = DECISIONEVENTNAME_TIMELINE_ORDERED
    DECISION_OVERRIDDEN = DECISIONEVENTNAME_DECISION_OVERRIDDEN


class HealthEventName:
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
    event_type: str
    category: EventCategory
    source: EventSource
    severity: EventSeverity
    timestamp: Timestamp
    data: Dict[str, Any]
    correlation_id: Optional[Uuid] = None
    job_id: Optional[str] = None

    @staticmethod
    def create(
        event_type: str,
        category: EventCategory,
        source: EventSource,
        data: Dict[str, Any],
        severity: EventSeverity = EventSeverity.INFO,
        correlation_id: Optional[Uuid] = None,
        job_id: Optional[str] = None,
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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "category": self.category.value,
            "source": self.source.value,
            "severity": self.severity.value,
            "timestamp": self.timestamp.value.isoformat(),
            "data": self.data,
            "correlation_id": str(self.correlation_id) if self.correlation_id else None,
            "job_id": self.job_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EventPayload":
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
class QualityPresetName:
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

    data: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BlendModeName:
    """Blend mode name value object."""

    value: str


@dataclass(frozen=True)
class CursorStyleName:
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

from __future__ import annotations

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

## File: modules/shared/src/common/taxonomy_camera_vo.py

```python
# PURPOSE: Camera value objects: WorldCoordinate, ZoomLevel, Resolution

from __future__ import annotations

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

## File: modules/shared/src/common/taxonomy_common_vo.py

```python
# PURPOSE: Common primitive types shared across all features

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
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
    def now(cls) -> Timestamp:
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
    value: Any = None
    error: Optional[str] = None

    @classmethod
    def success(cls, value: Any = None) -> ResultBox:
        return cls(ok=True, value=value)

    @classmethod
    def failure(cls, error: str) -> ResultBox:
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
    def full(cls) -> Opacity:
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
    def default_screen(cls) -> DotsPerInch:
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
    def zero(cls) -> PixelDimension:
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


# ── Layer ──


@dataclass(frozen=True)
class LayerCount:
    value: int = 0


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


class QualityPreset:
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
    overlay: Any = None
    static_hud: Any = None
    frame_index: int = 0
    progress_percent: float = 0.0


@dataclass(frozen=True)
class VisualOverlay:
    pass


@dataclass(frozen=True)
class ContextStaticHUD:
    enabled: bool = False


# ── Adapter Port Handle Value Objects ──
#
# Low-level adapter ports (image libraries, arrays, video writers, etc.) move
# opaque buffers and handles between infrastructure implementations. These are
# represented as value objects so contracts never leak raw `Any`/`list`/`tuple`
# primitives into method signatures.


@dataclass(frozen=True)
class ImageBufferVO:
    """Opaque image buffer/handle passed between image adapters."""

    data: Any = None


@dataclass(frozen=True)
class ArrayBufferVO:
    """Opaque numeric array buffer (e.g. numpy array) handle."""

    data: Any = None


@dataclass(frozen=True)
class VideoWriterVO:
    """Opaque video writer handle."""

    handle: Any = None


@dataclass(frozen=True)
class FrameBufferVO:
    """A single decoded/encoded video frame buffer."""

    data: Any = None


@dataclass(frozen=True)
class OverlayBufferVO:
    """Opaque UI/visual overlay buffer."""

    data: Any = None


@dataclass(frozen=True)
class CallbackVO:
    """A callable handler passed to subscription-style ports."""

    handler: Any = None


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
class IntegerVO:
    """A generic integer scalar (axis, ttl, index range bounds, ...)."""

    value: int = 0


@dataclass(frozen=True)
class BooleanVO:
    """A boolean flag value object (exists, parents, enabled, ...)."""

    value: bool = False
```

---

## File: modules/shared/src/common/taxonomy_config_vo.py

```python
# PURPOSE: Configuration value objects for render and platform settings

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


# ═══════════════════════════════════════════════════════════════════════════════
# CONFIG SYSTEM
# ═══════════════════════════════════════════════════════════════════════════════

# ── Video Codec ──


class VideoCodec(Enum):
    """Supported video codecs for output."""

    H264 = "libx264"
    H265 = "libx265"
    VP9 = "libvpx-vp9"
    AV1 = "libaom-av1"

    @property
    def is_modern(self) -> bool:
        return self in (VideoCodec.H265, VideoCodec.AV1)

    @property
    def file_extension(self) -> str:
        return "mp4" if self in (VideoCodec.H264, VideoCodec.H265) else "webm"


# ── Pixel Format ──


class PixelFormat(Enum):
    """FFmpeg pixel formats for output."""

    YUV420P = "yuv420p"
    YUV422P = "yuv422p"
    YUV444P = "yuv444p"
    RGB24 = "rgb24"
    RGBA = "rgba"

    @property
    def is_chroma_subsampled(self) -> bool:
        return self in (PixelFormat.YUV420P, PixelFormat.YUV422P)


# ── Output Quality ──


class QualityPreset(Enum):
    """FFmpeg CRF quality presets."""

    LOSSLESS = 0
    HIGH = 18
    MEDIUM = 23
    LOW = 28

    @property
    def is_visually_lossless(self) -> bool:
        return self.value <= 20


# ── Video Output Config ──


@dataclass(frozen=True)
class VideoOutputConfig:
    """Complete video encoding configuration."""

    width: int = 1920
    height: int = 1080
    frame_rate: int = 30
    codec: VideoCodec = VideoCodec.H264
    quality: QualityPreset = QualityPreset.HIGH
    pixel_format: PixelFormat = PixelFormat.YUV420P
    audio_enabled: bool = False

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Output dimensions must be positive")
        if self.frame_rate <= 0:
            raise ValueError("Frame rate must be positive")

    @property
    def total_pixels(self) -> int:
        return self.width * self.height

    @property
    def is_hd(self) -> bool:
        return self.width >= 1280 and self.height >= 720

    @property
    def is_full_hd(self) -> bool:
        return self.width >= 1920 and self.height >= 1080

    @property
    def is_4k(self) -> bool:
        return self.width >= 3840 and self.height >= 2160

    @property
    def crf_value(self) -> int:
        return self.quality.value

    def to_ffmpeg_args(self) -> list[str]:
        return [
            "-c:v",
            self.codec.value,
            "-crf",
            str(self.crf_value),
            "-pix_fmt",
            self.pixel_format.value,
            "-r",
            str(self.frame_rate),
            "-s",
            f"{self.width}x{self.height}",
        ]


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


class RenderBackend(Enum):
    """Rendering backend engine."""

    PILLOW = "pillow"
    NUMPY = "numpy"
    OPENCV = "opencv"


@dataclass(frozen=True)
class RenderConfig:
    """Configuration for the rendering pipeline."""

    backend: RenderBackend = RenderBackend.PILLOW
    antialiasing: bool = True
    motion_blur: bool = False
    motion_blur_samples: int = 8
    batch_size: int = 16
    max_workers: int = 4
    use_gpu: bool = False

    @property
    def is_parallel(self) -> bool:
        return self.max_workers > 1


# ── System Config ──


@dataclass(frozen=True)
class SystemConfig:
    """Complete system configuration combining all sub-configs."""

    video: VideoOutputConfig = field(default_factory=VideoOutputConfig)
    parsing: PSDParseConfig = field(default_factory=PSDParseConfig)
    rendering: RenderConfig = field(default_factory=RenderConfig)
    custom_metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def output_extension(self) -> str:
        return self.video.codec.file_extension

    @property
    def estimated_memory_mb(self) -> float:
        pixels = self.video.total_pixels * 4  # RGBA
        frame_mb = pixels / (1024 * 1024)
        return round(frame_mb * self.rendering.batch_size, 1)


# ═══════════════════════════════════════════════════════════════════════════════
# MANIFEST TYPES
# ═══════════════════════════════════════════════════════════════════════════════

# ── Pipeline Stage ──


class PipelineStage(Enum):
    """Stages in the capability pipeline."""

    PENDING = "pending"
    PARSING = "parsing"
    SCRIPTING = "scripting"
    ANIMATING = "animating"
    COMPOSITING = "compositing"
    RENDERING = "rendering"
    ENCODING = "encoding"
    COMPLETE = "complete"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in (
            PipelineStage.COMPLETE,
            PipelineStage.FAILED,
            PipelineStage.CANCELLED,
        )

    @property
    def is_active(self) -> bool:
        return self not in (PipelineStage.PENDING,) and not self.is_terminal

    @property
    def display_name(self) -> str:
        return self.value.capitalize()


# ── Job Priority ──


class JobPriority(Enum):
    """Job scheduling priority."""

    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


# ── Job Status ──


@dataclass(frozen=True)
class JobStatus:
    """Current status of a processing job."""

    stage: PipelineStage = PipelineStage.PENDING
    progress: float = 0.0
    current_frame: int = 0
    total_frames: int = 0
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3

    def __post_init__(self):
        object.__setattr__(self, "progress", max(0.0, min(1.0, self.progress)))

    @property
    def is_complete(self) -> bool:
        return self.stage == PipelineStage.COMPLETE

    @property
    def is_failed(self) -> bool:
        return self.stage == PipelineStage.FAILED

    @property
    def is_cancelled(self) -> bool:
        return self.stage == PipelineStage.CANCELLED

    @property
    def is_terminal(self) -> bool:
        return self.stage.is_terminal

    @property
    def remaining_frames(self) -> int:
        return max(0, self.total_frames - self.current_frame)

    @property
    def can_retry(self) -> bool:
        return self.retry_count < self.max_retries

    def advance(self, stage: PipelineStage, frame: int = 0) -> "JobStatus":
        progress = frame / self.total_frames if self.total_frames > 0 else 0.0
        return JobStatus(
            stage=stage,
            progress=progress,
            current_frame=frame,
            total_frames=self.total_frames,
            retry_count=self.retry_count,
            max_retries=self.max_retries,
        )


# ── Job Metadata ──


@dataclass(frozen=True)
class JobMetadata:
    """Metadata about a processing job."""

    original_filename: str = ""
    file_size_bytes: int = 0
    layer_count: int = 0
    psd_width: int = 0
    psd_height: int = 0
    color_mode: str = "RGB"
    tags: List[str] = field(default_factory=list)
    custom_fields: Dict[str, str] = field(default_factory=dict)

    @property
    def is_valid_psd(self) -> bool:
        return self.psd_width > 0 and self.psd_height > 0 and self.layer_count > 0


# ── Pipeline Metrics ──


@dataclass(frozen=True)
class PipelineMetrics:
    """Performance metrics for pipeline execution."""

    parsing_duration_ms: float = 0.0
    scripting_duration_ms: float = 0.0
    animating_duration_ms: float = 0.0
    compositing_duration_ms: float = 0.0
    rendering_duration_ms: float = 0.0
    encoding_duration_ms: float = 0.0
    total_duration_ms: float = 0.0
    frames_rendered: int = 0
    frames_encoded: int = 0
    peak_memory_mb: float = 0.0
    errors: List[str] = field(default_factory=list)

    @property
    def total_duration_seconds(self) -> float:
        return self.total_duration_ms / 1000.0

    @property
    def render_fps(self) -> float:
        if self.rendering_duration_ms <= 0:
            return 0.0
        return self.frames_rendered / (self.rendering_duration_ms / 1000.0)

    @property
    def bottleneck_stage(self) -> str:
        stages = {
            "parsing": self.parsing_duration_ms,
            "scripting": self.scripting_duration_ms,
            "animating": self.animating_duration_ms,
            "compositing": self.compositing_duration_ms,
            "rendering": self.rendering_duration_ms,
            "encoding": self.encoding_duration_ms,
        }
        return max(stages, key=lambda k: stages[k]) if stages else "unknown"


# ── Job Manifest ──


@dataclass(frozen=True)
class JobManifest:
    """Complete job manifest for tracking a PSD → MP4 pipeline execution."""

    job_id: str
    source_path: str
    output_path: Optional[str] = None
    status: JobStatus = field(default_factory=JobStatus)
    metadata: JobMetadata = field(default_factory=JobMetadata)
    metrics: PipelineMetrics = field(default_factory=PipelineMetrics)
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_details: Optional[str] = None

    @property
    def is_active(self) -> bool:
        return self.status.stage.is_active

    @property
    def is_terminal(self) -> bool:
        return self.status.stage.is_terminal

    @property
    def processing_time_seconds(self) -> float:
        if not self.started_at:
            return 0.0
        end = self.completed_at or datetime.now()
        return (end - self.started_at).total_seconds()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "source": self.source_path,
            "output": self.output_path,
            "stage": self.status.stage.value,
            "progress": self.status.progress,
            "created": self.created_at.isoformat() if self.created_at else None,
            "error": self.error_details,
        }


__all__ = [
    # Config System
    "VideoCodec",
    "PixelFormat",
    "QualityPreset",
    "VideoOutputConfig",
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderBackend",
    "RenderConfig",
    "SystemConfig",
    # Manifest Types
    "PipelineStage",
    "JobPriority",
    "JobStatus",
    "JobMetadata",
    "PipelineMetrics",
    "JobManifest",
]
```

---

## File: modules/shared/src/common/taxonomy_document_vo.py

```python
# PURPOSE: Document value objects: Timestamp, Uuid

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional, Tuple, Type
from uuid import UUID, uuid4

# Cross-domain imports (Layer properties - will be reorganized later)
from .taxonomy_common_vo import LayerCount


# ── Identifiers ──


@dataclass(frozen=True)
class Uuid:
    """Domain UUID wrapper."""

    value: UUID

    def __init__(self, value: Any = None):
        if isinstance(value, UUID):
            object.__setattr__(self, "value", value)
        elif isinstance(value, str):
            object.__setattr__(self, "value", UUID(value))
        else:
            object.__setattr__(self, "value", uuid4())

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class WorldId(Uuid):
    pass


@dataclass(frozen=True)
class LayerId(Uuid):
    pass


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

    def __eq__(self, other: Any) -> bool:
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

## File: modules/shared/src/common/taxonomy_layer_entity.py

```python
# PURPOSE: Layer entity with hierarchy, blend mode, visibility

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type

# Sibling imports (vertical slice - from taxonomy_layer_vo)
from .taxonomy_layer_vo import LayerName, LayerOpacity, LayerVisibility, LayerConfig

# Cross-domain imports (from Core/Domain/Visual - to be reorganized later)
from .taxonomy_common_vo import LayerId, BlendMode, Opacity
from .taxonomy_base_vo import ContentType, ZLayer, CompositionOrder
from .taxonomy_base_entity import BaseEntity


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
    parent_id: Optional[LayerId] = None
    children: List[LayerId] = field(default_factory=list)

    @property
    def id(self) -> LayerId:
        return self.layer_id

    @property
    def is_visible(self) -> bool:
        return bool(self.visibility.is_visible)

    @property
    def is_locked(self) -> bool:
        return self.content_type == ContentType.EFFECT

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.layer_id),
            "name": self.name.display_name,
            "z": self.z_layer.value,
            "type": self.content_type.value,
            "visible": self.visibility.is_visible,
            "opacity": self.opacity.value,
            "blend": self.blend_mode.value,
            "parent": str(self.parent_id) if self.parent_id else None,
            "children": [str(c) for c in self.children],
        }

    @classmethod
    def from_dict(cls: Type["VisualLayer"], data: Dict[str, Any]) -> "VisualLayer":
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

    hierarchy_id: str
    layers: Dict[str, VisualLayer] = field(default_factory=dict)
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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.hierarchy_id,
            "layers": {k: v.to_dict() for k, v in self.layers.items()},
            "order": self.composition_order.value,
            "cursor_top": self.cursor_is_topmost,
            "bg_bottom": self.background_is_bottommost,
        }

    @classmethod
    def from_dict(
        cls: Type["VisualHierarchy"], data: Dict[str, Any]
    ) -> "VisualHierarchy":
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

    def remove_layer(self, layer_id: str) -> bool:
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

## File: modules/shared/src/common/taxonomy_layer_vo.py

```python
# PURPOSE: Layer value objects: LayerName, LayerOpacity, LayerVisibility

from __future__ import annotations

from dataclasses import dataclass
from typing import Type, Dict, Optional


# ── Layer Name ──


@dataclass(frozen=True)
class LayerName:
    """Human-readable layer name value object."""

    value: str = "Layer"

    def __post_init__(self):
        if not self.value or not self.value.strip():
            object.__setattr__(self, "value", "Unnamed")

    @property
    def display_name(self) -> str:
        return self.value.strip()[:50]

    def __str__(self) -> str:
        return self.value

    def __eq__(self, other: object) -> bool:
        if isinstance(other, LayerName):
            return self.value == other.value
        return False

    def __hash__(self) -> int:
        return hash(self.value)


# ── Layer Count ──


@dataclass(frozen=True)
class LayerCount:
    """Number of layers in a composition."""

    count: int = 0

    def __post_init__(self):
        object.__setattr__(self, "count", max(0, self.count))

    @property
    def is_empty(self) -> bool:
        return self.count == 0

    @property
    def is_single(self) -> bool:
        return self.count == 1

    def __add__(self, other: "LayerCount") -> "LayerCount":
        return LayerCount(count=self.count + other.count)

    def __sub__(self, other: "LayerCount") -> "LayerCount":
        return LayerCount(count=max(0, self.count - other.count))


# ── Layer Position ──


@dataclass(frozen=True)
class LayerPosition:
    """Layer position in world space (pixels)."""

    x: float = 0.0
    y: float = 0.0

    @property
    def is_origin(self) -> bool:
        return self.x == 0.0 and self.y == 0.0

    def offset_by(self, dx: float, dy: float) -> "LayerPosition":
        return LayerPosition(x=self.x + dx, y=self.y + dy)

    def distance_to(self, other: "LayerPosition") -> float:
        return float(((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5)

    def to_dict(self) -> Dict[str, float]:
        return {"x": self.x, "y": self.y}

    @classmethod
    def from_dict(
        cls: Type["LayerPosition"], data: Dict[str, float]
    ) -> "LayerPosition":
        return cls(x=float(data.get("x", 0)), y=float(data.get("y", 0)))


# ── Layer Opacity ──


@dataclass(frozen=True)
class LayerOpacity:
    """Layer opacity value (0.0 = transparent, 1.0 = opaque)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @classmethod
    def full(cls) -> "LayerOpacity":
        return cls(value=1.0)

    @classmethod
    def transparent(cls) -> "LayerOpacity":
        return cls(value=0.0)

    @classmethod
    def from_percentage(cls, pct: float) -> "LayerOpacity":
        return cls(value=pct / 100.0)

    @property
    def percentage(self) -> float:
        return self.value * 100.0

    @property
    def is_transparent(self) -> bool:
        return self.value == 0.0

    @property
    def is_opaque(self) -> bool:
        return self.value >= 1.0

    def blend_with(self, other: "LayerOpacity", factor: float = 0.5) -> "LayerOpacity":
        blended = self.value * (1 - factor) + other.value * factor
        return LayerOpacity(value=blended)


# ── Layer Visibility ──


@dataclass(frozen=True)
class LayerVisibility:
    """Layer visibility state with optional opacity override."""

    is_visible: bool = True
    opacity_override: Optional[LayerOpacity] = None

    @property
    def effective_opacity(self) -> float:
        if self.opacity_override is not None:
            return self.opacity_override.value if self.is_visible else 0.0
        return 1.0 if self.is_visible else 0.0

    def hide(self) -> "LayerVisibility":
        return LayerVisibility(is_visible=False, opacity_override=self.opacity_override)

    def show(self) -> "LayerVisibility":
        return LayerVisibility(is_visible=True, opacity_override=self.opacity_override)

    def with_opacity(self, opacity: LayerOpacity) -> "LayerVisibility":
        return LayerVisibility(is_visible=self.is_visible, opacity_override=opacity)


# ── Layer Config ──


@dataclass(frozen=True)
class LayerConfig:
    """Default layer hierarchy configuration."""

    cursor_is_topmost: bool = True
    background_is_bottommost: bool = True


__all__ = [
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
]
```

---

## File: modules/shared/src/common/taxonomy_world_entity.py

```python
# PURPOSE: World entity representing the full PSD canvas

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type
from uuid import UUID

# Cross-domain imports
from .taxonomy_camera_vo import WorldCoordinate, PixelDimension
from .taxonomy_common_vo import (
    Uuid,
    Timestamp,
    LayerId,
    PersistentIdentity,
    DotsPerInch,
)
from .taxonomy_base_entity import BaseEntity
from .taxonomy_document_entity import DocumentEntity
from .taxonomy_layer_entity import VisualLayer


@dataclass
class WorldEntity(BaseEntity):
    """World Entity — ultimate container for Document, Scene, and Timeline."""

    resolution: PixelDimension
    identity: PersistentIdentity
    dpi: DotsPerInch = field(default_factory=DotsPerInch.default_screen)
    scene: Optional[SceneEntity] = None
    timeline: Optional[TimelineEntity] = None
    document: Optional[DocumentEntity] = None
    created_at: Timestamp = field(default_factory=Timestamp.now)
    updated_at: Timestamp = field(default_factory=Timestamp.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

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

    def update_dimensions(self, width: int, height: int) -> None:
        object.__setattr__(
            self, "resolution", PixelDimension(width=width, height=height)
        )
        object.__setattr__(self, "updated_at", Timestamp.now())

    def validate_timeline_integrity(self) -> List[str]:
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

    def remove_layer(self, layer_id: str) -> bool:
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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "identity": {
                "uuid": str(self.identity.uuid),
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
    def from_dict(cls: Type["WorldEntity"], data: Dict[str, Any]) -> "WorldEntity":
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

## File: modules/shared/src/scripting/__init__.py

```python
"""
Module: shared.scripting

Tujuan:
    Menyediakan shared types untuk scripting feature (narrative, temperament, events).

Masalah:
    Scripting types perlu diakses oleh module scripting dan module lain yang membutuhkan
    narrative/temperament types.

Solusi:
    Mendefinisikan shared types dengan naming convention AES di subfolder scripting.
"""

from .taxonomy_scripting_vo import (
    NarrativePerspective,
    SimulationMode,
    NarrativeDecision,
    PlanningContext,
    SequencePlan,
    TimelineValue,
    TransitionValue,
    RenderSegmentValue,
    HistoryEntry,
    DesignNarrative,
)
from .taxonomy_scripting_temperament_vo import (
    TemperamentStyle,
    SpeedProfile,
    HesitationProfile,
    VariationMode,
    VariationProfile,
    AlgorithmicTemperament,
)
from .taxonomy_scripting_event import (
    PSDParsedEvent,
    LayerAnalyzedEvent,
    TimelineGeneratedEvent,
    ScriptingFailedEvent,
)
from .taxonomy_scripting_decision_event import (
    LayerClassifiedEvent,
    NarrativePlannedEvent,
    TimelineOrderedEvent,
    DecisionOverriddenEvent,
)
from .taxonomy_scripting_temperament_event import (
    TemperamentAppliedEvent,
    HesitationOccurredEvent,
    VariationAddedEvent,
    SpeedChangedEvent,
)
from .contract_layer_classifier_protocol import LayerClassifierProtocol
from .contract_scripting_protocol import ScriptingAgent
from .contract_scripting_aggregate import ScriptingAggregate
from .contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from .contract_narrative_resolver_protocol import NarrativeResolverProtocol
from .contract_timeline_builder_protocol import TimelineBuilderProtocol
from .taxonomy_scripting_shared_vo import (
    Bounds,
    Layer,
    Document,
    TimelineAction,
    Timeline,
)
from .taxonomy_scripting_analysis_vo import (
    ComplexityMetrics,
    ComplexityScore,
    ClassifiedLayer,
    EmotionalBeat,
    CameraKeyframe,
    CameraPlan,
)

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
    "LayerClassifierProtocol",
    "ScriptingAgent",
    "ScriptingAggregate",
    "LayerAnalyzerProtocol",
    "NarrativeResolverProtocol",
    "TimelineBuilderProtocol",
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

## File: modules/shared/src/scripting/contract_layer_analyzer_protocol.py

```python
# PURPOSE: Protocol for analyzing layer complexity

from typing import Protocol, runtime_checkable

from ..common.taxonomy_layer_entity import VisualLayer
from ..common.taxonomy_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ComplexityScore


@runtime_checkable
class LayerAnalyzerProtocol(Protocol):
    """Protocol for analyzing layer complexity from layer and document."""

    def analyze(
        self, layer: VisualLayer, document: DocumentEntity
    ) -> ComplexityScore: ...
```

---

## File: modules/shared/src/scripting/contract_layer_classifier_protocol.py

```python
# PURPOSE: Protocol for classifying PSD layers

from typing import List, Protocol, runtime_checkable

from ..common.taxonomy_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ClassifiedLayer


@runtime_checkable
class LayerClassifierProtocol(Protocol):
    """Protocol for classifying layers."""

    def classify(self, document: DocumentEntity) -> List[ClassifiedLayer]: ...
```

---

## File: modules/shared/src/scripting/contract_narrative_resolver_protocol.py

```python
# PURPOSE: Protocol for resolving narrative from classified layers

from typing import List, Protocol, runtime_checkable

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative


@runtime_checkable
class NarrativeResolverProtocol(Protocol):
    """Protocol for resolving a design narrative from classified layers."""

    def resolve(self, classified_layers: List[ClassifiedLayer]) -> DesignNarrative: ...
```

---

## File: modules/shared/src/scripting/contract_psd_reader_port.py

```python
# PURPOSE: PSD reader port — outbound interface for reading PSD files.

from typing import List, Protocol

from modules.shared.src.common.taxonomy_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    PsdInfoVO,
)


class PsdInputPort(Protocol):
    """Port for reading PSD files into the scripting domain."""

    def load_psd(self, _file_path: PsdFilePathVO) -> List[VisualLayer]:
        """Load PSD layers from a file path."""
        ...

    def get_psd_info(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Get metadata about a PSD file without full parsing."""
        ...


class PsdReaderPort(Protocol):
    """Port for reading PSD file handles."""

    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        """Open a PSD file and return its root layer."""
        ...

    def get_layers(self, _handle: VisualLayer) -> List[VisualLayer]:
        """Extract layer info from a PSD handle."""
        ...

    def extract_layer_image(self, _layer_handle: VisualLayer) -> PsdInfoVO:
        """Extract image data from a layer handle."""
        ...
```

---

## File: modules/shared/src/scripting/contract_scripting_aggregate.py

```python
# PURPOSE: Aggregate facade contract for all scripting operations.

from typing import List, Optional, Protocol

from modules.shared.src.common.taxonomy_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    ProjectKeyVO,
    TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline


class ScriptingAggregate(Protocol):
    """Aggregate facade combining all scripting operations."""

    def parse_psd(
        self, _file_path: PsdFilePathVO, _options: Optional[TimelineConfigVO] = None
    ) -> List[VisualLayer]:
        """Parse a PSD file and produce a list of layers."""
        ...

    def classify_layers(
        self, _layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        """Classify PSD layers for animation potential."""
        ...

    def plan_narrative(
        self, _layers: List[VisualLayer], _project_key: ProjectKeyVO = ProjectKeyVO("PSDTL")
    ) -> object:
        """Build a design narrative from layer information."""
        ...

    def generate_timeline(
        self, _layers: List[VisualLayer], _config: Optional[TimelineConfigVO] = None
    ) -> Timeline:
        """Generate a timeline from classified layers."""
        ...

    def generate_manifest(
        self, _timeline: Timeline, _output_path: ManifestPathVO
    ) -> ManifestPathVO:
        """Generate a render manifest from a timeline."""
        ...

    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate PSD structure and return validation results."""
        ...
```

---

## File: modules/shared/src/scripting/contract_scripting_protocol.py

```python
# PURPOSE: Agent-level protocol for scripting orchestrator

from typing import Protocol, runtime_checkable, Any
from abc import abstractmethod


@runtime_checkable
class ScriptingAgent(Protocol):
    """
    Role: The Scripter
    Responsibility: Executes procedural logic, automation scripts, and
    action sequences. Transforms user intent into executable commands.
    """

    @abstractmethod
    def analyze_layers(self, *args, **kwargs) -> Any:
        """Analyze layers for animation potential."""
        ...

    @abstractmethod
    def plan_timeline(self, *args, **kwargs) -> Any:
        """Plan a sequence of animation actions."""
        ...

    @abstractmethod
    def generate_manifest(self, *args, **kwargs) -> Any:
        """Generate a render manifest from a timeline plan."""
        ...

    @abstractmethod
    def execute_gpu_render(self, *args, **kwargs) -> Any:
        """Execute the render sequence on GPU."""
        ...
```

---

## File: modules/shared/src/scripting/contract_timeline_builder_protocol.py

```python
# PURPOSE: Protocol for building timeline from narrative and classified layers

from typing import List, Protocol, runtime_checkable

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative
from .taxonomy_scripting_shared_vo import Timeline


@runtime_checkable
class TimelineBuilderProtocol(Protocol):
    """Protocol for building a timeline from narrative and classified layers."""

    def build(
        self, narrative: DesignNarrative, classified_layers: List[ClassifiedLayer]
    ) -> Timeline: ...
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_analysis_vo.py

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Bounds, Layer
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    MIN_LAYER_DURATION,
    MAX_LAYER_DURATION,
)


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

## File: modules/shared/src/scripting/taxonomy_scripting_constant.py

```python
"""
Shared scripting business constants.

These values are used across scripting capabilities and may be referenced
by other modules that need scripting-specific thresholds.
"""

from __future__ import annotations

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
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_decision_event.py

```python
# PURPOSE: Decision-related domain events

from __future__ import annotations

from dataclasses import dataclass, field

from ..common.taxonomy_base_event import (
    BaseDomainEvent,
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "category": self.category,
                "reason": self.reason,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "narrative_arc": self.narrative_arc,
                "temperament": self.temperament,
                "layer_count": self.layer_count,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "action_count": self.action_count,
                "total_duration": self.total_duration,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "original_decision": self.original_decision,
                "override_reason": self.override_reason,
            },
            job_id=str(self.job_id),
        )


__all__ = [
    "LayerClassifiedEvent",
    "NarrativePlannedEvent",
    "TimelineOrderedEvent",
    "DecisionOverriddenEvent",
]
```

---

## File: modules/shared/src/scripting/taxonomy_scripting_error.py

```python
"""
Shared scripting domain errors.
"""

from __future__ import annotations

from typing import Any, Dict

from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    LayerNameVO,
    ProjectKeyVO,
    ReasonVO,
)


class ScriptingError(Exception):
    """Base scripting error."""

    def __init__(self, message: str, context: Dict[str, Any] | None = None) -> None:
        super().__init__(message)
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

from __future__ import annotations

from dataclasses import dataclass, field

from ..common.taxonomy_common_vo import LayerId, Timestamp, Uuid, ColorMode
from ..common.taxonomy_base_vo import ContentType
from ..common.taxonomy_base_event import (
    BaseDomainEvent,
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
from ..common.taxonomy_common_vo import ColorMode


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
                "job_id": str(self.job_id),
                "filename": self.filename.value,
                "dimensions": {"w": self.dimensions.width, "h": self.dimensions.height},
                "layers": self.layer_count.count,
                "color_mode": self.color_mode.value,
                "duration_ms": self.duration.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "name": self.layer_name,
                "type": self.content_type.value,
                "has_mask": self.has_mask,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "actions": self.total_actions.count,
                "duration_ms": self.duration.value,
                "layers": self.layer_count.count,
                "decisions": self.narrative_decisions.count,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "error_code": self.error_code.value,
                "error_message": self.error_message.value,
                "phase": self.phase.value,
            },
            job_id=str(self.job_id),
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

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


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
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from modules.shared.src.common.taxonomy_common_vo import (
    Uuid,
    LayerId,
    PixelDimension,
)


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

from __future__ import annotations

from dataclasses import dataclass, field

# Cross-domain imports
from ..common.taxonomy_base_event import BaseDomainEvent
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
                "job_id": str(self.job_id),
                "style": self.style.value,
                "speed": self.speed.value,
                "variation": self.variation_intensity.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "frame": self.frame_number.value,
                "hesitation_frames": self.hesitation_duration.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "mode": self.variation_mode.value,
                "intensity": self.variation_intensity.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "from_speed": self.from_speed.value,
                "to_speed": self.to_speed.value,
                "reason": self.reason.value,
            },
            job_id=str(self.job_id),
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

from __future__ import annotations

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

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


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
    details: Dict[str, Any] = field(default_factory=dict)


# ── Design Narrative ──


@dataclass(frozen=True)
class DesignNarrative:
    """
    Complete narrative model for timelapse generation.
    Combines temperament, decisions, and sequence planning.
    """

    title: str = "Untitled"
    temperament_style: str = "balanced"
    acts: List[Dict[str, Any]] = field(default_factory=list)
    total_duration: float = 0.0
    layer_count: int = 0
    perspective: NarrativePerspective = NarrativePerspective.WIDE
    mode: SimulationMode = SimulationMode.BALANCED
    arc: str = "BUILDUP"
    temperament: "AlgorithmicTemperament" = field(default=None)
    focus_points: List[Any] = field(default_factory=list)
    beats: List[Any] = field(default_factory=list)

    def __post_init__(self):
        if self.temperament is None:
            from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
                AlgorithmicTemperament,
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

