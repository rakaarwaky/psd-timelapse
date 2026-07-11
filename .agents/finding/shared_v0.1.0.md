# Module: shared (v0.1.0)

This document contains the source code for feature module `shared` along with its corresponding and imported definitions from the `shared` module.

## Problem Statement

The following issues were detected by `lint-arwaky-cli scan`:

```
============================================================
  AES Architecture Compliance Report
============================================================
  Project: /home/raka/Projects/psd-timelapse/modules/shared
  Violations: 80
  [AES304] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_mask_generator_port.py - AES304 BYPASS_COMMENT: Forbidden bypass comment or annotation detected.
WHY? Bypassing code checks hides issues and risks architectural regressions.
FIX: Remove the bypass comment and resolve the issue properly.
  [AES305] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_compositor_adapter_ports.py - AES305 CODE_DUPLICATION: Duplicate code block detected.
WHY? AES305: 62% of this file's content appears in other files (threshold: 50%). 30 of 48 windows are non-unique. Similar files (1): /home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_adapter_port.py
FIX: Extract the duplicated logic into a shared function or module.
  [AES305] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_rendering_adapter_ports.py - AES305 CODE_DUPLICATION: Duplicate code block detected.
WHY? AES305: 61% of this file's content appears in other files (threshold: 50%). 36 of 59 windows are non-unique. Similar files (1): /home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_adapter_port.py
FIX: Extract the duplicated logic into a shared function or module.
  [AES305] /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/__init__.py - AES305 CODE_DUPLICATION: Duplicate code block detected.
WHY? AES305: 54% of this file's content appears in other files (threshold: 50%). 13 of 24 windows are non-unique. Similar files (1): /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/taxonomy_mcp_surface_vo.py
FIX: Extract the duplicated logic into a shared function or module.
  [AES102] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_compositor_adapter_ports.py - AES102 SUFFIX_MISMATCH: File in layer 'contract' uses suffix 'ports' which is not in the allowed list.
WHY? Suffix 'ports' is not in the allowed list for layer 'contract'. Allowed suffixes for 'contract': port, protocol, aggregate. A suffix outside this list means either the file belongs in a different layer or needs a different architectural role suffix.
FIX: If this file implements domain types (structs, enums, macros) for the 'contract' layer → rename suffix to one of: port, protocol, aggregate. If this file contains business logic (algorithms, analysis, parsing, formatting) → move to capabilities_ layer. If this file performs I/O (filesystem, network, process execution) → move to infrastructure_ layer. If this logic must be shared across crates → create a contract_ file with ONLY the trait definition (port/protocol/aggregate), then implement that trait in a capabilities_ or infrastructure_ file. Contract files must NOT contain implementation logic.
  [AES102] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_rendering_adapter_ports.py - AES102 SUFFIX_MISMATCH: File in layer 'contract' uses suffix 'ports' which is not in the allowed list.
WHY? Suffix 'ports' is not in the allowed list for layer 'contract'. Allowed suffixes for 'contract': port, protocol, aggregate. A suffix outside this list means either the file belongs in a different layer or needs a different architectural role suffix.
FIX: If this file implements domain types (structs, enums, macros) for the 'contract' layer → rename suffix to one of: port, protocol, aggregate. If this file contains business logic (algorithms, analysis, parsing, formatting) → move to capabilities_ layer. If this file performs I/O (filesystem, network, process execution) → move to infrastructure_ layer. If this logic must be shared across crates → create a contract_ file with ONLY the trait definition (port/protocol/aggregate), then implement that trait in a capabilities_ or infrastructure_ file. Contract files must NOT contain implementation logic.
  [AES102] /home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_system_adapter_ports.py - AES102 SUFFIX_MISMATCH: File in layer 'contract' uses suffix 'ports' which is not in the allowed list.
WHY? Suffix 'ports' is not in the allowed list for layer 'contract'. Allowed suffixes for 'contract': port, protocol, aggregate. A suffix outside this list means either the file belongs in a different layer or needs a different architectural role suffix.
FIX: If this file implements domain types (structs, enums, macros) for the 'contract' layer → rename suffix to one of: port, protocol, aggregate. If this file contains business logic (algorithms, analysis, parsing, formatting) → move to capabilities_ layer. If this file performs I/O (filesystem, network, process execution) → move to infrastructure_ layer. If this logic must be shared across crates → create a contract_ file with ONLY the trait definition (port/protocol/aggregate), then implement that trait in a capabilities_ or infrastructure_ file. Contract files must NOT contain implementation logic.
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_adapter_registry_port.py - AES204 IMPORT_INTENT: 'FilePath' import in layer 'contract(port)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_deterministic_bound_protocol.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py - AES204 IMPORT_INTENT: 'VisualLayer' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py - AES204 IMPORT_INTENT: 'ScalarVO' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_error.py - AES204 IMPORT_INTENT: 'dataclass' import in layer 'taxonomy(error)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - AES204 IMPORT_INTENT: 'VisualLayer' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - AES204 IMPORT_INTENT: 'ScalarVO' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - AES204 IMPORT_INTENT: 'ClassifiedLayer' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py - AES204 IMPORT_INTENT: 'VisualLayer' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py - AES204 IMPORT_INTENT: 'ClassifiedLayer' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_system_protocol.py - AES204 IMPORT_INTENT: 'FilePath' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/contract_mcp_protocol.py - AES204 IMPORT_INTENT: 'annotations' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES204] /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/contract_mcp_protocol.py - AES204 IMPORT_INTENT: 'abstractmethod' import in layer 'contract(protocol)' violates its intended purpose.
WHY? Imported symbols placed inside _use_ dummy functions are dead code — they exist only to suppress unused-import warnings. Real business logic should consume the import directly; otherwise the dependency is misleading and creates maintenance burden when the import changes.
FIX: Use imported symbols in real logic, not only in dummy functions or stubs
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import '(' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/common/__init__.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import '(' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_adapter_registry_port.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'FilePath' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import '(' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import '(' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_deterministic_bound_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'VisualLayer' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'ScalarVO' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_error.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'dataclass' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/__init__.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import '(' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'ScalarVO' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'ClassifiedLayer' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'VisualLayer' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'ClassifiedLayer' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'VisualLayer' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/system/__init__.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import '(' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_system_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'FilePath' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/__init__.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import '(' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/contract_mcp_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'annotations' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [AES203] /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/contract_mcp_protocol.py - AES203 UNUSED_IMPORT: Unused import detected.
WHY? Unused imports clutter the codebase and increase compilation/dependency overhead.
  Context: Import 'abstractmethod' is declared but never used in this file.
FIX: Remove the unused import statement or use the imported symbol in this file.
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py - `from .taxonomy_animator_error import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py - `from .contract_animator_protocol import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py - `from .contract_animate_brush_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py - `from .contract_animate_drag_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py - `from .contract_generate_drag_path_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py - `from .contract_animator_state_protocol import *` used; unable to detect undefined names
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_adapter_registry_port.py - `.taxonomy_common_vo.FilePath` imported but unused
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_compositor_protocol import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_compositor_adapter_ports import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_ui_overlay_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_reveal_mask_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_draw_cursor_ui_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_draw_cursor_icon_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_brush_cursor_pos_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_image_processor_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py - `from .contract_image_processing_adapter_port import *` used; unable to detect undefined names
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/mcp/contract_mcp_protocol.py - `abc.abstractmethod` imported but unused
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py - `from .taxonomy_rendering_constant import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py - `from .contract_rendering_protocol import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py - `from .contract_renderer_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py - `from .contract_media_adapter_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py - `from .contract_rendering_adapter_ports import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py - `from .contract_deterministic_bound_protocol import *` used; unable to detect undefined names
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/rendering/taxonomy_rendering_config_vo.py - `.taxonomy_rendering_constant.VIDEO_CODEC_H265` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - `..common.taxonomy_common_vo.VisualLayer` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - `..common.taxonomy_common_vo.ScalarVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_layer_classifier_protocol.py - `.taxonomy_scripting_analysis_vo.ClassifiedLayer` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py - `..common.taxonomy_common_vo.VisualLayer` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_narrative_resolver_protocol.py - `.taxonomy_scripting_analysis_vo.ClassifiedLayer` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py - `..common.taxonomy_common_vo.VisualLayer` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/contract_scripting_protocol.py - `..common.taxonomy_common_vo.ScalarVO` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/scripting/taxonomy_scripting_error.py - `dataclasses.dataclass` imported but unused
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/system/__init__.py - `from .taxonomy_system_constant import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/system/__init__.py - `from .contract_system_protocol import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/system/__init__.py - `from .contract_system_adapter_ports import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/system/__init__.py - `from .contract_io_adapter_port import *` used; unable to detect undefined names
  [F403] /home/raka/Projects/psd-timelapse/modules/shared/src/system/__init__.py - `from .contract_telemetry_adapter_port import *` used; unable to detect undefined names
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_system_protocol.py - `..common.taxonomy_common_vo.FilePath` imported but unused
  [F401] /home/raka/Projects/psd-timelapse/modules/shared/src/system/taxonomy_system_config_vo.py - `.taxonomy_system_constant.JOB_PRIORITY_LOW` imported but unused
  [F822] /home/raka/Projects/psd-timelapse/modules/shared/src/system/taxonomy_system_config_vo.py - Undefined name `JobPriority` in `__all__`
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

| Layer          | Pattern                                  | Example                            |
| -------------- | ---------------------------------------- | ---------------------------------- |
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
| AES101     | Rename to`layer_concept_suffix`                 |
| AES102     | Change suffix to match layer's allowed list       |
| AES201     | Remove forbidden import, use contract interface   |
| AES202     | Add missing import per layer requirements         |
| AES303     | Add class/function definition                     |
| AES304     | Remove`# noqa`, `type: ignore`                |
| AES401     | Move primitives to VO, constants to`_constant`  |
| AES402     | Replace primitive types with VO types in contract |
| AES403     | Implement protocol class in capability            |
| AES404     | Implement port class in infrastructure            |
| AES501-506 | Wire in container or remove dead code             |

## See Also

| Document                                          | Role                                                                              |
| ------------------------------------------------- | --------------------------------------------------------------------------------- |
| [RULES_AES.md](RULES_AES.md)                       | AES101/AES102 naming rules, AES201 import boundaries, AES303/AES304 quality rules |
| [ARCHITECTURE.md](ARCHITECTURE.md)                 | 7-layer hierarchy, dependency direction, vertical slicing, DI wiring patterns     |
| [AGENTS.md](AGENTS.md)                             | Python toolchain — uv, pytest, ruff, mypy commands for migrated modules          |
| [MIGRATION_TYPESCRIPT.md](MIGRATION_TYPESCRIPT.md) | Equivalent TypeScript migration guide for packages/                               |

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
--------------------------------------------------------------------------------------------------------------------------------------------------------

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

| Persona            | Goal                  | Key Requirement                   |
| ------------------ | --------------------- | --------------------------------- |
| Freelance Designer | Impress clients       | Quick turnaround, professional    |
| Art Director       | Showcase team process | Batch processing, consistency     |
| Digital Artist     | Build social media    | Cinematic quality, camera effects |
| Design Educator    | Create tutorials      | Accurate ordering, annotations    |
| Studio Manager     | Automate pipeline     | API integration, job queuing      |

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

| Capability           | Input               | Output             | Key Operations                             |
| -------------------- | ------------------- | ------------------ | ------------------------------------------ |
| **Scripting**  | PSD layer tree      | Timeline + Actions | Layer analysis, classification, sequencing |
| **Animator**   | Timeline            | AnimationStates    | Bezier paths, keyframe interpolation       |
| **Compositor** | AnimationStates     | FrameBuffer[]      | Layer blending, cursor overlay, transforms |
| **Rendering**  | FrameBuffer[]       | .mp4 file          | FFmpeg encoding, codec config              |
| **System**     | *(cross-cutting)* | *(utilities)*    | I/O, events, manifest, config              |

### Upload & Forget Pipeline

```
User → Surface (API) → Agent → Scripting → Animator → Compositor → Rendering → Surface → User
```

---

## 3. Core Mechanics

### Output Specifications

| Parameter    | Default     |
| ------------ | ----------- |
| Resolution   | 1080 x 1920 |
| Frame Rate   | 30 FPS      |
| Codec        | H.264       |
| Quality      | CRF 18      |
| Pixel Format | yuv420p     |

---

## 4. Feature Matrix

| Feature                    |
| -------------------------- |
| PSD Layer Analysis         |
| Timeline Generation        |
| Camera Pan & Zoom          |
| Layer Blending (all modes) |
| REST API                   |
| Batch Processing           |
| Custom Themes              |
| Brush Stroke Simulation    |
| Drag Animation             |
| Cursor Simulation          |
| MP4 Encoding (H.264/H.265) |
| WebSocket Progress         |
| AI Narrative Planning      |
| Cloud Deployment           |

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

| Document                          | Role                                                                                                    |
| --------------------------------- | ------------------------------------------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, capability pipeline, World-Camera-Viewport model, blend modes, output specifications |
| [AGENTS.md](AGENTS.md)             | Execution commands, test commands, module paths, Python/TypeScript toolchain                            |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, 24 AES rules, orphan detection                                   |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI — enforces RULES_AES.md across the codebase                                            |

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

| Code   | Name                | Severity | Group  | Description                                                                                  |
| ------ | ------------------- | -------- | ------ | -------------------------------------------------------------------------------------------- |
| AES101 | Naming Convention   | HIGH     | Naming | Filename must follow`prefix_concept_suffix` pattern — lowercase, underscore, min 2 words. |
| AES102 | Suffix Prefix Rules | HIGH     | Naming | Suffix must match layer definition — allowed, forbidden, mandatory strict.                  |

| Code   | Name             | Severity | Group  | Description                                                                  |
| ------ | ---------------- | -------- | ------ | ---------------------------------------------------------------------------- |
| AES201 | Forbidden Import | CRITICAL | Import | Cross-layer imports must comply with allowed/mandatory/forbidden rules.      |
| AES202 | Mandatory Import | HIGH     | Import | File is missing required imports defined by config.                          |
| AES203 | Unused Import    | MEDIUM   | Import | Symbol is imported but never used in file scope.                             |
| AES204 | Dummy Import     | MEDIUM   | Import | Import string matches a forbidden dummy pattern (e.g. orphan detector test). |
| AES205 | Circular Import  | HIGH     | Import | Circular dependency between layers — must be unidirectional bottom-up.      |

| Code   | Name                 | Severity | Group   | Description                                                                                |
| ------ | -------------------- | -------- | ------- | ------------------------------------------------------------------------------------------ |
| AES301 | File Maximum Limit   | LOW      | Quality | File exceeds maximum allowed line count (default: 1000).                                   |
| AES302 | File Minimum Limit   | LOW      | Quality | File is below minimum required line count (default: 5).                                    |
| AES303 | Mandatory Definition | HIGH     | Quality | File missing struct/enum/trait/class definition, or definition is empty.                   |
| AES304 | Bypass Comment       | CRITICAL | Quality | Forbidden bypass pattern detected (`#[allow]`, `unwrap()`, `panic!`, `noqa`, etc). |
| AES305 | Duplication Code     | MEDIUM   | Quality | Duplicate code blocks detected across files.                                               |

| Code   | Name                | Severity | Group | Description                                                                               |
| ------ | ------------------- | -------- | ----- | ----------------------------------------------------------------------------------------- |
| AES401 | Taxonomy Role       | HIGH     | Role  | Constant file contains non-constant declarations; primitives used in /entity/error/event. |
| AES402 | Contract Role       | HIGH     | Role  | Contract trait/method uses primitive types instead of taxonomy VO or constant types.      |
| AES403 | Capabilities Role   | HIGH     | Role  | Capability has no protocol implementation                                                 |
| AES404 | Infrastructure Role | HIGH     | Role  | Infrastructure has no  port implementation                                              |
| AES405 | Agent Role          | MEDIUM   | Role  | orchestrator do not call  any port  or protocol                                         |
| AES406 | Surface Role        | MEDIUM   | Role  | Passive surface contains active domain logic; file exceeds 25 functions.                  |

| Code   | Name                  | Severity | Group  | Description                                                                          |
| ------ | --------------------- | -------- | ------ | ------------------------------------------------------------------------------------ |
| AES501 | Taxonomy Orphan       | LOW      | Orphan | Taxonomy file has no inbound imports from any contract file.                         |
| AES502 | Contract Orphan       | LOW      | Orphan | Contract trait not implemented by expected layer; port/protocol not called by agent. |
| AES503 | Capabilities Orphan   | MEDIUM   | Orphan | Capability not wired in any container AND unreachable in import graph.               |
| AES504 | Infrastructure Orphan | MEDIUM   | Orphan | Infrastructure not wired in any container AND unreachable in import graph.           |
| AES505 | Agent Orphan          | HIGH     | Orphan | Aggregate contracts  that implement by agents are not call by the surface           |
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

| Layer              | Policy   | Allowed Suffixes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | Forbidden Suffixes                                                                                                                               |
| ------------------ | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `root`           | strict   | `_entry`, `_container`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | N/A                                                                                                                                              |
| `taxonomy`       | strict   | `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_utility`, `_helper`                                                                                                                                                                                                                                                                                                                                                                                                                               | N/A                                                                                                                                              |
| `contract`       | strict   | `_port`, `_protocol`, `_aggregate`                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | N/A                                                                                                                                              |
| `capabilities`   | flexible | `_checker`, `_analyzer`, `_processor`, `_evaluator`, `_resolver`, `_validator`, `_formatter`, `_executor`, `_transformer`, `_calculator`, `_builder`, `_compiler`, `_aggregator`, `_classifier`, `_extractor`, `_reporter`, `_mapper`, `_filter`, `_collector`, `_comparator`, `_scorer`, `_inspector`, `_reviewer`, `_assessor`, `_auditor`,                                                                                                                      | `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_constants`, `_utility`, `_helper`, `_port`, `_protocol`, `_aggregate` |
| `infrastructure` | flexible | `_adapter`, `_provider`, `_scanner`, `_client`, `_schemas`, `_lifespan`, `_wrapper`, `_tracer`, `_tracker`, `_variants`, `_detector`, `_patterns`, `_system`, `_repository`, `_cache`, `_loader`, `_writer`, `_reader`, `_driver`, `_connector`, `_gateway`, `_serializer`, `_encoder`, `_decoder`, `_fetcher`, `_watcher`, `_indexer`, `_dispatcher`, `_recorder`, `_proxy`, `_publisher`, `_subscriber`, `_listener`, `_poller`, `_streamer` | `_vo`, `_entity`, `_error`, `_event`, `_constant`, `_constants`, `_utility`, `_helper`, `_port`, `_protocol`, `_aggregate` |
| `surfaces`       | strict   | `_command`, `_controller`, `_page`, `_view`, `_component`, `_router`, `_layout`, `_hook`, `_store`, `_action`, `_screen`                                                                                                                                                                                                                                                                                                                                                                       | N/A                                                                                                                                              |
| `agent`          | strict   | `_orchestrator`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | N/A                                                                                                                                              |

---

## Group 2: Layer & Import Boundary

### AES201 — Forbidden Import

**Severity:** CRITICAL

A single rule with **13 sub-conditions** — each has `allowed`, `mandatory`, and `forbidden` fields. Layers are identified by **filename prefix** (`taxonomy_`, `contract_`, etc.), not directory path.

| #  | Scope                                                             | Allowed Imports                                                   | Mandatory Imports                                     | Forbidden Imports                                                                                 |
| -- | ----------------------------------------------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| 1  | `taxonomy(vo)`                                                  | taxonomy                                                          | None                                                  | agent*, infrastructure*, surface*, contract*, capabilities\_, root                                |
| 2  | `taxonomy(entity,error,event)`                                  | taxonomy                                                          | taxonomy(vo&#124;constant)                            | agent*, infrastructure*, surface*, contract*, capabilities\_, root                                |
| 3  | `taxonomy(constant)`                                            | taxonomy                                                          | None                                                  | agent*, infrastructure*, surface*, contract*, capabilities\_, root                                |
| 4  | `contract(port&#124;protocol)`                                  | taxonomy, contract                                                | taxonomy                                              | agent*, infrastructure*, surface*, capabilities*, contract(aggregate), root                       |
| 5  | `contract(aggregate)`                                           | taxonomy, contract                                                | taxonomy, contract(port&#124;protocol&#124;aggregate) | agent*, infrastructure*, surface*, capabilities*, root                                            |
| 6  | `capabilities`                                                  | taxonomy, contract                                                | taxonomy, contract(protocol)                          | infrastructure*, surface*, agent*, capabilities*, root                                            |
| 7  | `infrastructure`                                                | taxonomy, contract                                                | taxonomy, contract(port)                              | surface*, capabilities*, agent*, infrastructure*, root                                            |
| 8  | `agent(orchestrator)`                                           | taxonomy, contract(aggregate), contract(port), contract(protocol) | taxonomy, contract(aggregate)                         | surfaces, infrastructure, capabilities, root                                                      |
| 9  | `surfaces(command&#124;controller&#124;page&#124;entry)`        | taxonomy, contract                                                | taxonomy, contract(aggregate)                         | agent*, infrastructure*, capabilities\_, contract(port), contract(protocol), root                 |
| 10 | `surfaces(hook&#124;store&#124;action&#124;screen&#124;router)` | taxonomy                                                          | None                                                  | agent*, infrastructure*, capabilities*, contract(port), contract(protocol), smart surfaces*, root |
| 11 | `surfaces(component&#124;view&#124;layout)`                     | taxonomy                                                          | taxonomy                                              | agent*, contract*, infrastructure*, capabilities*, all surface\_, root                            |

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

| Checker                    | Method                                 | Path                                                       |
| -------------------------- | -------------------------------------- | ---------------------------------------------------------- |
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

| Document                          | Role                                                                      |
| --------------------------------- | ------------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layer definitions, naming philosophy, dependency direction, surface roles |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI — the tool that enforces these rules                     |
| [PRD.md](PRD.md)                   | Project context — PSD Timelapse product vision and feature scope         |

---

## File List

- [modules/shared/pyproject.toml](file:///home/raka/Projects/psd-timelapse/modules/shared/pyproject.toml)
- [modules/shared/src/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/__init__.py)
- [modules/shared/src/animator/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/__init__.py)
- [modules/shared/src/animator/contract_animate_brush_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/contract_animate_brush_port.py)
- [modules/shared/src/animator/contract_animate_drag_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/contract_animate_drag_port.py)
- [modules/shared/src/animator/contract_animator_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/contract_animator_protocol.py)
- [modules/shared/src/animator/contract_animator_state_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/contract_animator_state_protocol.py)
- [modules/shared/src/animator/contract_generate_drag_path_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/contract_generate_drag_path_port.py)
- [modules/shared/src/animator/taxonomy_animator_camera_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_camera_entity.py)
- [modules/shared/src/animator/taxonomy_animator_camera_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_camera_event.py)
- [modules/shared/src/animator/taxonomy_animator_camera_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_camera_vo.py)
- [modules/shared/src/animator/taxonomy_animator_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_entity.py)
- [modules/shared/src/animator/taxonomy_animator_error.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_error.py)
- [modules/shared/src/animator/taxonomy_animator_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_event.py)
- [modules/shared/src/animator/taxonomy_animator_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/animator/taxonomy_animator_vo.py)
- [modules/shared/src/common/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/__init__.py)
- [modules/shared/src/common/contract_adapter_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_adapter_port.py)
- [modules/shared/src/common/contract_adapter_registry_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_adapter_registry_port.py)
- [modules/shared/src/common/contract_renderable_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/contract_renderable_protocol.py)
- [modules/shared/src/common/taxonomy_base_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_entity.py)
- [modules/shared/src/common/taxonomy_base_error.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_error.py)
- [modules/shared/src/common/taxonomy_base_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_event.py)
- [modules/shared/src/common/taxonomy_base_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_base_vo.py)
- [modules/shared/src/common/taxonomy_common_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_common_vo.py)
- [modules/shared/src/common/taxonomy_event_constant.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/common/taxonomy_event_constant.py)
- [modules/shared/src/compositor/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/__init__.py)
- [modules/shared/src/compositor/contract_brush_cursor_pos_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_brush_cursor_pos_port.py)
- [modules/shared/src/compositor/contract_brush_tool_factory_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_brush_tool_factory_port.py)
- [modules/shared/src/compositor/contract_compositor_adapter_ports.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_compositor_adapter_ports.py)
- [modules/shared/src/compositor/contract_compositor_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_compositor_protocol.py)
- [modules/shared/src/compositor/contract_draw_cursor_icon_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_draw_cursor_icon_port.py)
- [modules/shared/src/compositor/contract_draw_cursor_ui_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_draw_cursor_ui_port.py)
- [modules/shared/src/compositor/contract_image_processing_adapter_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_image_processing_adapter_port.py)
- [modules/shared/src/compositor/contract_image_processor_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_image_processor_port.py)
- [modules/shared/src/compositor/contract_mask_generator_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_mask_generator_port.py)
- [modules/shared/src/compositor/contract_path_generator_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_path_generator_port.py)
- [modules/shared/src/compositor/contract_reveal_mask_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_reveal_mask_port.py)
- [modules/shared/src/compositor/contract_ui_overlay_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/contract_ui_overlay_port.py)
- [modules/shared/src/compositor/taxonomy_compositor_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/taxonomy_compositor_event.py)
- [modules/shared/src/compositor/taxonomy_compositor_layer_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/taxonomy_compositor_layer_entity.py)
- [modules/shared/src/compositor/taxonomy_compositor_layer_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/taxonomy_compositor_layer_vo.py)
- [modules/shared/src/compositor/taxonomy_compositor_ui_entity.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/taxonomy_compositor_ui_entity.py)
- [modules/shared/src/compositor/taxonomy_compositor_ui_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/taxonomy_compositor_ui_vo.py)
- [modules/shared/src/compositor/taxonomy_compositor_visual_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/compositor/taxonomy_compositor_visual_vo.py)
- [modules/shared/src/mcp/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/mcp/__init__.py)
- [modules/shared/src/mcp/contract_mcp_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/mcp/contract_mcp_protocol.py)
- [modules/shared/src/mcp/taxonomy_mcp_surface_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/mcp/taxonomy_mcp_surface_vo.py)
- [modules/shared/src/mcp/taxonomy_mcp_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/mcp/taxonomy_mcp_vo.py)
- [modules/shared/src/rendering/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/__init__.py)
- [modules/shared/src/rendering/contract_deterministic_bound_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_deterministic_bound_protocol.py)
- [modules/shared/src/rendering/contract_media_adapter_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_media_adapter_port.py)
- [modules/shared/src/rendering/contract_renderer_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_renderer_port.py)
- [modules/shared/src/rendering/contract_rendering_adapter_ports.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_rendering_adapter_ports.py)
- [modules/shared/src/rendering/contract_rendering_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/contract_rendering_protocol.py)
- [modules/shared/src/rendering/taxonomy_rendering_config_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/taxonomy_rendering_config_vo.py)
- [modules/shared/src/rendering/taxonomy_rendering_constant.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/taxonomy_rendering_constant.py)
- [modules/shared/src/rendering/taxonomy_rendering_error.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/taxonomy_rendering_error.py)
- [modules/shared/src/rendering/taxonomy_rendering_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/rendering/taxonomy_rendering_event.py)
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
- [modules/shared/src/system/__init__.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/__init__.py)
- [modules/shared/src/system/contract_io_adapter_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_io_adapter_port.py)
- [modules/shared/src/system/contract_system_adapter_ports.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_system_adapter_ports.py)
- [modules/shared/src/system/contract_system_protocol.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_system_protocol.py)
- [modules/shared/src/system/contract_telemetry_adapter_port.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/contract_telemetry_adapter_port.py)
- [modules/shared/src/system/taxonomy_system_config_vo.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/taxonomy_system_config_vo.py)
- [modules/shared/src/system/taxonomy_system_constant.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/taxonomy_system_constant.py)
- [modules/shared/src/system/taxonomy_system_event.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/taxonomy_system_event.py)
- [modules/shared/src/system/taxonomy_system_jobs_error.py](file:///home/raka/Projects/psd-timelapse/modules/shared/src/system/taxonomy_system_jobs_error.py)

---

## File: modules/shared/pyproject.toml

```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "psd-timelapse-shared"
version = "0.1.0"
description = "Shared taxonomy, contracts, and cross-cutting concerns for PSD Timelapse"
requires-python = ">=3.14"
dependencies = []

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = "test_*.py"
```

---

## File: modules/shared/src/__init__.py

```python

```

---

## File: modules/shared/src/animator/__init__.py

```python
"""
Module: shared.animator

Purpose:
    Shared types for the animator feature (brush, drag, animation, camera entities/events).
"""

from .taxonomy_animator_vo import (
    BrushSize,
    BrushPressure,
    BrushOpacity,
    DragSpeed,
    DragDistance,
    DragOffset,
)
from .taxonomy_animator_entity import (
    RevealMaskEntity,
    BrushEntity,
    DragEntity,
)
from .taxonomy_animator_event import (
    AnimationStartedEvent,
    BrushStrokeAnimatedEvent,
    DragAnimatedEvent,
    KeyframeInterpolatedEvent,
    AnimationCompletedEvent,
    AnimationFailedEvent,
)
from .taxonomy_animator_camera_vo import (
    WorldCoordinate,
    RotationAngle,
    ZoomLevel,
    ViewportDimensions,
    CameraConfig,
)
from .taxonomy_animator_camera_entity import (
    CameraSequence,
    CameraAction,
    CameraEntity,
)
from .taxonomy_animator_camera_event import (
    CameraMovedEvent,
    ZoomChangedEvent,
    ViewportUpdatedEvent,
    CameraPathComputedEvent,
    CameraFailedEvent,
)
from .taxonomy_animator_error import *
from .contract_animator_protocol import *
from .contract_animate_brush_port import *
from .contract_animate_drag_port import *
from .contract_generate_drag_path_port import *
from .contract_animator_state_protocol import *

__all__ = [
    # Value Objects
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
    # Entities
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
    # Events
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
    # Camera VOs
    "WorldCoordinate",
    "RotationAngle",
    "ZoomLevel",
    "ViewportDimensions",
    "CameraConfig",
    # Camera Entities
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
    # Camera Events
    "CameraMovedEvent",
    "ZoomChangedEvent",
    "ViewportUpdatedEvent",
    "CameraPathComputedEvent",
    "CameraFailedEvent",
]
```

---

## File: modules/shared/src/animator/contract_animate_brush_port.py

```python
# PURPOSE: Port for executing brush animation logic

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, BrushState


class AnimateBrushProtocol(ABC):
    """Outbound port for brush animation execution."""

    @abstractmethod
    def __call__(self, state: BrushState, progress: ScalarVO) -> None: ...
```

---

## File: modules/shared/src/animator/contract_animate_drag_port.py

```python
# PURPOSE: Port for executing drag animation logic

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, Vector2


class AnimateDragProtocol(ABC):
    """Outbound port for drag animation execution."""

    @abstractmethod
    def __call__(
        self,
        state: object,
        target_pos: Vector2,
        eased_progress: ScalarVO,
        raw_progress: ScalarVO,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
    ) -> None: ...
```

---

## File: modules/shared/src/animator/contract_animator_protocol.py

```python
# PURPOSE: Agent-level protocol for animator orchestrator

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, VisualLayer, AnimationConfig, AnimationAction, AnimationPath


class Animator(ABC):
    """
    Role: The Motion Director
    Responsibility: Orchestrates movement, easing, keyframes, and
    temporal interpolation across the animation timeline.
    """

    @abstractmethod
    def create_animator(self, layer: VisualLayer, config: AnimationConfig) -> VisualLayer:
        """Factory: Create an animator entity."""
        ...

    @abstractmethod
    def create_animation_path(self, target: VisualLayer, config: AnimationConfig) -> AnimationPath:
        """Factory: Create an animation path."""
        ...

    @abstractmethod
    def create_brush_tool_for_layer(self, layer_bounds: Rect2D, hardness: ScalarVO) -> object:
        """Factory: Create a brush tool for a specific layer."""
        ...

    @abstractmethod
    def generate_reveal_mask(self, layer: VisualLayer, path: AnimationPath, progress: ScalarVO) -> VisualLayer:
        """Generate a reveal mask for an animation sequence."""
        ...

    @abstractmethod
    def apply_animation(self, layer: VisualLayer, action: AnimationAction, progress: ScalarVO) -> VisualLayer:
        """Apply animation action to a layer to generate its RenderState at a given progress."""
        ...

    @abstractmethod
    def calculate_timeline(
        self, plan: object, world_id: object, validate_causality: bool = True
    ) -> object:
        """Transform an AnimationPlan into a TimelineAggregate."""
        ...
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

## File: modules/shared/src/animator/contract_generate_drag_path_port.py

```python
# PURPOSE: Port for generating drag path trajectories

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import Vector2, AnimationPath


class GenerateDragPathProtocol(ABC):
    """Outbound port for drag path generation."""

    @abstractmethod
    def __call__(
        self,
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
    ) -> AnimationPath: ...
```

---

## File: modules/shared/src/animator/taxonomy_animator_camera_entity.py

```python
# PURPOSE: Camera entity with pan/zoom/viewport transform

from dataclasses import dataclass, field
from typing import TypeAlias
import math

# Sibling imports (vertical slice - from taxonomy_animator_camera_vo)
from .taxonomy_animator_camera_vo import (
    WorldCoordinate,
    RotationAngle,
    ZoomLevel,
    ViewportDimensions,
    CameraConfig,
)

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import (
    FrameCount,
    Duration,
    EasingType,
    Keyframe,
)

# ── Entity-local type aliases (wrap primitives per AES401) ──
PixelOffset: TypeAlias = float
WorldDimension: TypeAlias = float
Coordinate: TypeAlias = float


# ── Camera Sequence ──


@dataclass
class CameraSequence:
    """Complete camera animation for the timelapse."""

    keyframes: list[Keyframe]
    total_frames: FrameCount
    canvas_dimensions: ViewportDimensions


# ── Camera Action ──


@dataclass(frozen=True)
class CameraAction:
    """Discrete camera movement event in the timeline."""

    start_time: Duration
    duration: Duration
    start_position: WorldCoordinate
    end_position: WorldCoordinate
    start_zoom: ZoomLevel
    end_zoom: ZoomLevel
    easing: EasingType = EasingType.LINEAR
    label: str | None = None

    @property
    def end_time(self) -> Duration:
        return Duration(seconds=self.start_time.seconds + self.duration.seconds)

    @property
    def is_static(self) -> bool:
        return bool(
            self.start_position == self.end_position
            and self.start_zoom == self.end_zoom
        )

    @property
    def is_zoom_only(self) -> bool:
        return bool(
            self.start_position == self.end_position
            and self.start_zoom != self.end_zoom
        )

    def get_progress_at(self, time_val: Duration) -> Coordinate:
        if time_val.seconds <= self.start_time.seconds:
            return 0.0
        if time_val.seconds >= self.end_time.seconds:
            return 1.0
        return (time_val.seconds - self.start_time.seconds) / self.duration.seconds


# ── Camera Entity (Runtime) ──


@dataclass
class CameraEntity:
    """Runtime camera entity managing viewport navigation."""

    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    zoom: ZoomLevel = field(default_factory=ZoomLevel)
    rotation: RotationAngle = field(default_factory=RotationAngle)
    viewport: ViewportDimensions = field(default_factory=ViewportDimensions)
    config: CameraConfig = field(default_factory=CameraConfig)
    target_layer_id: str | None = None

    @property
    def is_locked(self) -> bool:
        return self.config.default_is_locked

    def pan_to(self, coordinate: WorldCoordinate) -> None:
        if not self.is_locked:
            object.__setattr__(self, "position", coordinate)

    def pan_by(self, dx: PixelOffset, dy: PixelOffset) -> None:
        if not self.is_locked:
            new_pos = WorldCoordinate(x=self.position.x + dx, y=self.position.y + dy)
            object.__setattr__(self, "position", new_pos)

    def zoom_to(
        self, level: ZoomLevel, center: WorldCoordinate | None = None
    ) -> None:
        if self.is_locked:
            return
        old_zoom = self.zoom
        object.__setattr__(self, "zoom", level)
        if center is not None and old_zoom.multiplier > 0:
            scale_factor = level.multiplier / old_zoom.multiplier
            new_x = center.x - (center.x - self.position.x) * scale_factor
            new_y = center.y - (center.y - self.position.y) * scale_factor
            object.__setattr__(self, "position", WorldCoordinate(x=new_x, y=new_y))

    def zoom_in(
        self,
        center: WorldCoordinate | None = None,
        config: CameraConfig | None = None,
    ) -> None:
        cfg = config or CameraConfig()
        self.zoom_to(
            ZoomLevel(multiplier=self.zoom.multiplier * cfg.zoom_in_factor), center
        )

    def zoom_out(
        self,
        center: WorldCoordinate | None = None,
        config: CameraConfig | None = None,
    ) -> None:
        cfg = config or CameraConfig()
        self.zoom_to(
            ZoomLevel(multiplier=self.zoom.multiplier * cfg.zoom_out_factor), center
        )

    def fit_to_world(self, world_width: WorldDimension, world_height: WorldDimension) -> None:
        if self.is_locked:
            return
        zoom_x = self.viewport.width / world_width
        zoom_y = self.viewport.height / world_height
        new_zoom = ZoomLevel(multiplier=min(zoom_x, zoom_y))
        object.__setattr__(self, "zoom", new_zoom)
        new_x = (world_width - self.viewport.width / new_zoom.multiplier) / 2
        new_y = (world_height - self.viewport.height / new_zoom.multiplier) / 2
        object.__setattr__(self, "position", WorldCoordinate(x=new_x, y=new_y))

    def get_transform_matrix(self) -> list[list[float]]:
        """Get 3x3 camera transformation matrix (world to viewport)."""
        theta = self.rotation.radians
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        zoom = self.zoom.multiplier
        vpw, vph = self.viewport.width, self.viewport.height
        px, py = self.position.x, self.position.y
        return [
            [cos_t * zoom, -sin_t * zoom, -px * zoom + vpw / 2],
            [sin_t * zoom, cos_t * zoom, -py * zoom + vph / 2],
            [0.0, 0.0, 1.0],
        ]

    def world_to_viewport(self, world_x: Coordinate, world_y: Coordinate) -> tuple[Coordinate, Coordinate]:
        matrix = self.get_transform_matrix()
        x = matrix[0][0] * world_x + matrix[0][1] * world_y + matrix[0][2]
        y = matrix[1][0] * world_x + matrix[1][1] * world_y + matrix[1][2]
        return (x, y)

    def viewport_to_world(self, vx: Coordinate, vy: Coordinate) -> tuple[Coordinate, Coordinate]:
        matrix = self.get_transform_matrix()
        det = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
        if abs(det) < 1e-10:
            return (0.0, 0.0)
        inv_00, inv_01 = matrix[1][1] / det, -matrix[0][1] / det
        inv_10, inv_11 = -matrix[1][0] / det, matrix[0][0] / det
        tx = -(inv_00 * matrix[0][2] + inv_01 * matrix[1][2])
        ty = -(inv_10 * matrix[0][2] + inv_11 * matrix[1][2])
        return (inv_00 * vx + inv_01 * vy + tx, inv_10 * vx + inv_11 * vy + ty)


__all__ = [
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
]
```

---

## File: modules/shared/src/animator/taxonomy_animator_camera_event.py

```python
# PURPOSE: Camera-related domain events

from dataclasses import dataclass, field

from ..common.taxonomy_common_vo import (
    Timestamp,
    FrameNumber,
    EasingType,
)
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    CameraEventName,
    JobId,
    Coordinate2D,
    DurationMs,
    Dimensions2D,
    KeyframeCount,
    PathType,
    ErrorCode,
    ErrorMessage,
)
from .taxonomy_animator_camera_vo import (
    ZoomLevel,
)


# ── Camera Moved Event ──


@dataclass(frozen=True)
class CameraMovedEvent:
    """Public event: Camera position changed."""

    job_id: JobId
    frame_number: FrameNumber
    from_pos: Coordinate2D
    to_pos: Coordinate2D
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.CAMERA_MOVED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": self.job_id.value,
                "frame": self.frame_number,
                "from": {"x": self.from_pos.x, "y": self.from_pos.y},
                "to": {"x": self.to_pos.x, "y": self.to_pos.y},
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )


# ── Zoom Changed Event ──


@dataclass(frozen=True)
class ZoomChangedEvent:
    """Public event: Camera zoom level changed."""

    job_id: JobId
    frame_number: FrameNumber
    from_zoom: ZoomLevel
    to_zoom: ZoomLevel
    center: Coordinate2D
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.ZOOM_CHANGED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": self.job_id.value,
                "frame": self.frame_number,
                "from_zoom": self.from_zoom.value,
                "to_zoom": self.to_zoom.value,
                "center": {"x": self.center.x, "y": self.center.y},
            },
            job_id=self.job_id.value,
        )


# ── Viewport Updated Event ──


@dataclass(frozen=True)
class ViewportUpdatedEvent:
    """Public event: Viewport dimensions or transform updated."""

    job_id: JobId
    dimensions: Dimensions2D
    camera_pos: Coordinate2D
    zoom_level: ZoomLevel
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.VIEWPORT_UPDATED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": self.job_id.value,
                "viewport": {"w": self.dimensions.width, "h": self.dimensions.height},
                "camera": {"x": self.camera_pos.x, "y": self.camera_pos.y},
                "zoom": self.zoom_level.value,
            },
            job_id=self.job_id.value,
        )


# ── Camera Path Computed Event ──


@dataclass(frozen=True)
class CameraPathComputedEvent:
    """Public event: Camera animation path computed."""

    job_id: JobId
    keyframe_count: KeyframeCount
    path_type: PathType
    easing: EasingType
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.CAMERA_PATH_COMPUTED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": self.job_id.value,
                "keyframes": self.keyframe_count,
                "path_type": self.path_type.value,
                "easing": self.easing.value,
            },
            job_id=self.job_id.value,
        )


# ── Camera Failed Event ──


@dataclass(frozen=True)
class CameraFailedEvent:
    """Public event: Camera operation failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.CAMERA_FAILED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            severity=EventSeverity.ERROR,
            data={
                "job_id": self.job_id.value,
                "error_code": self.error_code.value,
                "error_message": self.error_message.value,
            },
            job_id=self.job_id.value,
        )


__all__ = [
    "CameraMovedEvent",
    "ZoomChangedEvent",
    "ViewportUpdatedEvent",
    "CameraPathComputedEvent",
    "CameraFailedEvent",
]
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

## File: modules/shared/src/animator/taxonomy_animator_entity.py

```python
# PURPOSE: Animation entity: state, timing, keyframes

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TypeAlias

# Sibling imports (vertical slice)
from .taxonomy_animator_vo import (
    BrushSize,
    BrushPressure,
    BrushOpacity,
    DragSpeed,
    DragDistance,
    DragOffset,
)

# Cross-domain imports (from Animation domain)
from ..common.taxonomy_common_vo import (
    AnimationProgress,
    WorldCoordinate,
    Opacity,
    DragState,
    BrushState,
    BrushConfig,
    NarrativeMaskType,
)
from ..common.taxonomy_base_vo import BrushRevealMask

# ── Entity-local type aliases (wrap primitives per AES401) ──
PixelCoordinate: TypeAlias = float
Pressure: TypeAlias = float
LayerIdentifier: TypeAlias = str


# ── Reveal Mask Entity ──


@dataclass
class RevealMaskEntity:
    """Mutable entity for run-time reveal mask operations."""

    type: NarrativeMaskType = NarrativeMaskType.GRAYSCALE_ALPHA
    config: BrushConfig = field(default_factory=BrushConfig)
    current_alpha: Opacity = field(default_factory=Opacity.full)
    texture_source: str | None = None

    @property
    def is_dynamic(self) -> bool:
        return self.config.reveal_mask_dynamic

    @property
    def linked_to_actor(self) -> bool:
        return self.config.reveal_mask_linked_to_actor

    def to_contract(self) -> BrushRevealMask:
        return BrushRevealMask(
            mask_type="brush", opacity_value=self.current_alpha.value, enabled=True
        )


# ── Brush Entity ──


@dataclass
class BrushEntity:
    """Runtime brush entity managing position, state, and paint operations."""

    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    state: BrushState = BrushState.IDLE
    size: BrushSize = field(default_factory=BrushSize)
    opacity: BrushOpacity = field(default_factory=BrushOpacity)
    pressure: BrushPressure = field(default_factory=BrushPressure)
    target_layer_id: str | None = None
    paint_history: Sequence[WorldCoordinate] = field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return self.state in (BrushState.PAINTING, BrushState.HOVER)

    def move_to(self, x: PixelCoordinate, y: PixelCoordinate) -> None:
        object.__setattr__(self, "position", WorldCoordinate(x=x, y=y))

    def start_paint(self) -> None:
        if self.state in (BrushState.IDLE, BrushState.HOVER):
            object.__setattr__(self, "state", BrushState.PAINTING)

    def stop_paint(self) -> None:
        object.__setattr__(self, "state", BrushState.LIFTING)
        object.__setattr__(self, "paint_history", [])

    def apply_pressure(self, value: Pressure) -> None:
        object.__setattr__(self, "pressure", BrushPressure(value=value))

    def record_stroke(self, point: WorldCoordinate) -> None:
        if self.state == BrushState.PAINTING:
            object.__getattribute__(self, "paint_history").append(point)


# ── Drag Entity ──


@dataclass
class DragEntity:
    """Runtime drag entity managing layer repositioning."""

    state: DragState = DragState.IDLE
    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    target_layer_id: str | None = None
    drag_start: WorldCoordinate | None = None
    drag_offset: DragOffset = field(default_factory=DragOffset)
    config: BrushConfig = field(default_factory=BrushConfig)
    distance: DragDistance = field(default_factory=DragDistance)
    speed: DragSpeed = field(default_factory=DragSpeed.normal)
    progress: AnimationProgress = field(default_factory=AnimationProgress)

    @property
    def can_drag(self) -> bool:
        return self.state in (DragState.IDLE, DragState.HOVER)

    @property
    def is_dragging(self) -> bool:
        return self.state in (DragState.GRABBING, DragState.DROPPING)

    def start_drag(self, layer_id: LayerIdentifier, layer_x: PixelCoordinate, layer_y: PixelCoordinate) -> bool:
        if not self.can_drag:
            return False
        object.__setattr__(self, "target_layer_id", layer_id)
        object.__setattr__(self, "drag_start", self.position)
        offset_dx = self.position.x - layer_x
        offset_dy = self.position.y - layer_y
        object.__setattr__(self, "drag_offset", DragOffset(dx=offset_dx, dy=offset_dy))
        object.__setattr__(self, "state", DragState.GRABBING)
        return True

    def update_drag(self, x: PixelCoordinate, y: PixelCoordinate) -> None:
        if not self.is_dragging:
            return
        object.__setattr__(self, "position", WorldCoordinate(x=x, y=y))

    def stop_drag(self) -> WorldCoordinate | None:
        if not self.is_dragging:
            return None
        drop_position = self.position
        object.__setattr__(self, "state", DragState.DROPPING)
        object.__setattr__(self, "progress", AnimationProgress(value=0.0))
        return drop_position

    def complete_drop(self) -> None:
        object.__setattr__(self, "state", DragState.IDLE)
        object.__setattr__(self, "target_layer_id", None)
        object.__setattr__(self, "drag_start", None)
        object.__setattr__(self, "drag_offset", DragOffset())
        object.__setattr__(self, "speed", DragSpeed())
        object.__setattr__(self, "distance", DragDistance())
        object.__setattr__(self, "progress", AnimationProgress(value=0.0))

    def get_layer_position(self) -> tuple[float, float] | None:
        if not self.is_dragging:
            return None
        return self.drag_offset.apply_to(self.position.x, self.position.y)


__all__ = [
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
]
```

---

## File: modules/shared/src/animator/taxonomy_animator_error.py

```python
# PURPOSE: Animation-related error types

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Optional

# Cross-domain imports
from ..common.taxonomy_base_event import (
    ErrorCategory,
    ErrorContext,
    ErrorMessage,
    FrameIndex,
    JobId,
    LayerNameValue,
    ReasonValue,
)
from ..common.taxonomy_common_vo import Uuid, LayerId
from ..common.taxonomy_base_error import RecoverableError, FatalError


# ── Animation Error Category ──


class AnimationErrorCategory(StrEnum):
    """Animation error category constants."""

    TIMELINE_EMPTY = "animation.timeline_empty"
    INVALID_KEYFRAME = "animation.invalid_keyframe"
    BEZIER_PATH_FAILED = "animation.bezier_path_failed"
    LAYER_NOT_FOUND = "animation.layer_not_found"
    BRUSH_REVEAL_FAILED = "animation.brush_reveal_failed"
    DRAG_ANIMATION_FAILED = "animation.drag_animation_failed"
    EASING_FAILED = "animation.easing_failed"


# ── Timeline Empty Error ──


@dataclass(frozen=True)
class TimelineEmptyError(FatalError):
    """Animation timeline has no actions to execute."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId) -> "TimelineEmptyError":
        return TimelineEmptyError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.TIMELINE_EMPTY),
            message=ErrorMessage(f"Animation timeline is empty for job {job_id.value}"),
            context=ErrorContext(data={"job_id": job_id.value}),
            job_id=job_id,
        )


# ── Invalid Keyframe Error ──


@dataclass(frozen=True)
class InvalidKeyframeError(RecoverableError):
    """Keyframe data is invalid or inconsistent."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    frame_index: FrameIndex = field(default_factory=lambda: FrameIndex(0))

    @staticmethod
    def create(
        job_id: JobId, frame_index: FrameIndex, reason: ReasonValue
    ) -> "InvalidKeyframeError":
        return InvalidKeyframeError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.INVALID_KEYFRAME),
            message=ErrorMessage(
                f"Invalid keyframe at frame {frame_index.value} for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "frame_index": frame_index.value,
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
            frame_index=frame_index,
        )


# ── Layer Not Found Error ──


@dataclass(frozen=True)
class AnimationLayerNotFoundError(RecoverableError):
    """Animation references a layer that does not exist."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    layer_id: Optional[LayerId] = None
    layer_name: LayerNameValue = field(default_factory=lambda: LayerNameValue(""))

    @staticmethod
    def create(
        job_id: JobId, layer_id: LayerId, layer_name: LayerNameValue
    ) -> "AnimationLayerNotFoundError":
        return AnimationLayerNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.LAYER_NOT_FOUND),
            message=ErrorMessage(
                f"Layer '{layer_name.value}' not found for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "layer_id": layer_id.value,
                    "layer_name": layer_name.value,
                }
            ),
            job_id=job_id,
            layer_id=layer_id,
            layer_name=layer_name,
        )


# ── Bezier Path Failed Error ──


@dataclass(frozen=True)
class BezierPathFailedError(RecoverableError):
    """Failed to compute bezier interpolation for animation path."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId, reason: ReasonValue) -> "BezierPathFailedError":
        return BezierPathFailedError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.BEZIER_PATH_FAILED),
            message=ErrorMessage(
                f"Failed to compute bezier path for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
        )


# ── Brush Reveal Failed Error ──


@dataclass(frozen=True)
class BrushRevealFailedError(RecoverableError):
    """Failed to apply brush stroke reveal animation."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    layer_id: Optional[LayerId] = None

    @staticmethod
    def create(
        job_id: JobId, layer_id: LayerId, reason: ReasonValue
    ) -> "BrushRevealFailedError":
        return BrushRevealFailedError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.BRUSH_REVEAL_FAILED),
            message=ErrorMessage(
                f"Brush reveal failed for layer {layer_id.value} in job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "layer_id": layer_id.value,
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
            layer_id=layer_id,
        )


__all__ = [
    "AnimationErrorCategory",
    "TimelineEmptyError",
    "InvalidKeyframeError",
    "AnimationLayerNotFoundError",
    "BezierPathFailedError",
    "BrushRevealFailedError",
]
```

---

## File: modules/shared/src/animator/taxonomy_animator_event.py

```python
# PURPOSE: Animation domain events

from dataclasses import dataclass, field
from typing import Dict, Optional

# Cross-domain imports
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    AnimationEventName,
    JobId,
    TimelineId,
    ActionCount,
    StrokeCount,
    DurationMs,
    Coordinate2D,
    KeyframeCount,
    ErrorCode,
    ErrorMessage,
)
from ..common.taxonomy_common_vo import Timestamp, LayerId, RevealStyle, EasingType


# ── Animation Started Event ──


@dataclass(frozen=True)
class AnimationStartedEvent:
    """Public event: Animation phase started."""

    job_id: JobId
    timeline: TimelineId
    total_actions: ActionCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.ANIMATION_STARTED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "timeline_id": self.timeline.value,
                "actions": self.total_actions.value,
            },
            job_id=self.job_id.value,
        )


# ── Brush Stroke Animated Event ──


@dataclass(frozen=True)
class BrushStrokeAnimatedEvent:
    """Public event: Brush stroke animation applied to layer."""

    job_id: JobId
    layer_id: LayerId
    stroke_count: StrokeCount
    duration: DurationMs
    reveal_style: RevealStyle
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.BRUSH_STROKE_ANIMATED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "strokes": self.stroke_count,
                "duration_ms": self.duration.value,
                "reveal_style": self.reveal_style.value,
            },
            job_id=self.job_id.value,
        )


# ── Drag Animated Event ──


@dataclass(frozen=True)
class DragAnimatedEvent:
    """Public event: Drag animation applied to layer."""

    job_id: JobId
    layer_id: LayerId
    start: Coordinate2D
    end: Coordinate2D
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.DRAG_ANIMATED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "start": {"x": self.start.x, "y": self.start.y},
                "end": {"x": self.end.x, "y": self.end.y},
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )


# ── Keyframe Interpolated Event ──


@dataclass(frozen=True)
class KeyframeInterpolatedEvent:
    """Public event: Keyframe interpolation completed."""

    job_id: JobId
    layer_id: LayerId
    keyframe_count: KeyframeCount
    easing: EasingType
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.KEYFRAME_INTERPOLATED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "keyframes": self.keyframe_count,
                "easing": self.easing.value,
            },
            job_id=self.job_id.value,
        )


# ── Animation Completed Event ──


@dataclass(frozen=True)
class AnimationCompletedEvent:
    """Public event: Animation phase completed."""

    job_id: JobId
    total_actions_applied: ActionCount
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.ANIMATION_COMPLETED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "actions": self.total_actions_applied.value,
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )


# ── Animation Failed Event ──


@dataclass(frozen=True)
class AnimationFailedEvent:
    """Public event: Animation phase failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    failed_layer_id: Optional[LayerId] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, object] = {
            "job_id": self.job_id.value,
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
        }
        if self.failed_layer_id:
            data["failed_layer_id"] = self.failed_layer_id.value
        return EventPayload.create(
            event_type=AnimationEventName.ANIMATION_FAILED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=self.job_id.value,
        )


__all__ = [
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
]
```

---

## File: modules/shared/src/animator/taxonomy_animator_vo.py

```python
# PURPOSE: Animation value objects: EasingCurve, ActionType

from dataclasses import dataclass


# ── Brush Size ──


@dataclass(frozen=True)
class BrushSize:
    """Brush tool size value object (pixels)."""

    pixels: float = 10.0

    def __post_init__(self):
        object.__setattr__(self, "pixels", max(1.0, self.pixels))

    @property
    def radius(self) -> float:
        return self.pixels / 2.0

    @property
    def area(self) -> float:
        import math

        return math.pi * self.radius**2

    def scale_by(self, factor: float) -> "BrushSize":
        return BrushSize(pixels=self.pixels * factor)


# ── Brush Pressure ──


@dataclass(frozen=True)
class BrushPressure:
    """Brush pressure value (0.0 = lightest, 1.0 = heaviest)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @property
    def is_full_pressure(self) -> bool:
        return self.value >= 0.99

    @property
    def is_light_touch(self) -> bool:
        return self.value < 0.2

    def __mul__(self, factor: float) -> "BrushPressure":
        return BrushPressure(value=self.value * factor)


# ── Brush Opacity ──


@dataclass(frozen=True)
class BrushOpacity:
    """Brush opacity value (0.0 = transparent, 1.0 = opaque)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @property
    def is_transparent(self) -> bool:
        return self.value < 0.01

    @property
    def is_opaque(self) -> bool:
        return self.value >= 0.99

    def blend_with(self, other: "BrushOpacity", factor: float = 0.5) -> "BrushOpacity":
        """Blend two opacity values."""
        blended = self.value * (1 - factor) + other.value * factor
        return BrushOpacity(value=blended)


# ── Drag Speed ──


@dataclass(frozen=True)
class DragSpeed:
    """Drag movement speed (pixels per second)."""

    pixels_per_second: float = 500.0

    def __post_init__(self):
        object.__setattr__(self, "pixels_per_second", max(0.0, self.pixels_per_second))

    @property
    def is_static(self) -> bool:
        return self.pixels_per_second < 1.0

    @classmethod
    def slow(cls) -> "DragSpeed":
        return cls(pixels_per_second=100.0)

    @classmethod
    def normal(cls) -> "DragSpeed":
        return cls(pixels_per_second=500.0)

    @classmethod
    def fast(cls) -> "DragSpeed":
        return cls(pixels_per_second=1000.0)

    def distance_in_time(self, seconds: float) -> float:
        return self.pixels_per_second * seconds


# ── Drag Distance ──


@dataclass(frozen=True)
class DragDistance:
    """Total drag displacement (pixels)."""

    pixels: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "pixels", max(0.0, self.pixels))

    @property
    def is_zero(self) -> bool:
        return self.pixels < 0.5


# ── Drag Offset ──


@dataclass(frozen=True)
class DragOffset:
    """Offset between cursor position and layer position."""

    dx: float = 0.0
    dy: float = 0.0

    @property
    def magnitude(self) -> float:
        return float((self.dx**2 + self.dy**2) ** 0.5)

    def apply_to(self, x: float, y: float) -> tuple:
        return (x - self.dx, y - self.dy)


__all__ = [
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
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

__all__ = [
    # Base taxonomy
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

## File: modules/shared/src/common/contract_adapter_port.py

```python
# PURPOSE: Port definitions for all infrastructure adapters

from abc import ABC, abstractmethod

from .taxonomy_common_vo import (
    AssetIdVO,
    BlendMode,
    ToggleVO,
    ByteSize,
    CallbackVO,
    ColorMode,
    Duration,
    EventNameVO,
    FilePath,
    FrameBufferVO,
    FrameRate,
    ImageBufferVO,
    CountVO,
    LayerCollectionVO,
    MessageVO,
    OverlayBufferVO,
    Rect2D,
    Resolution,
    ScalarVO,
    ShapeTupleVO,
    Vector2,
    VideoWriterVO,
    ArrayBufferVO,
)
from .taxonomy_base_vo import ToolType
from .taxonomy_base_event import EventPayload



class ImageLibraryPort(ABC):
    @abstractmethod
    def create_image(
        self, width: ScalarVO, height: ScalarVO, mode: ColorMode
    ) -> ImageBufferVO: ...
    @abstractmethod
    def open_image(self, path: FilePath) -> ImageBufferVO: ...
    @abstractmethod
    def composite(
        self, base: ImageBufferVO, overlay: ImageBufferVO, x: ScalarVO, y: ScalarVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def resize(
        self, image: ImageBufferVO, width: ScalarVO, height: ScalarVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def save(self, image: ImageBufferVO, path: FilePath) -> ToggleVO: ...


class ArrayMathPort(ABC):
    @abstractmethod
    def zeros(self, shape: ShapeTupleVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    @abstractmethod
    def array(self, data: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    @abstractmethod
    def concatenate(
        self, arrays: LayerCollectionVO, axis: CountVO
    ) -> ArrayBufferVO: ...
    @abstractmethod
    def reshape(self, array: ArrayBufferVO, shape: ShapeTupleVO) -> ArrayBufferVO: ...
    @abstractmethod
    def asarray(self, array: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...


class PsdReaderPort(ABC):
    @abstractmethod
    def open(self, path: FilePath) -> ImageBufferVO: ...
    @abstractmethod
    def get_layers(self, psd: ImageBufferVO) -> LayerCollectionVO: ...
    @abstractmethod
    def get_composite(self, psd: ImageBufferVO) -> ImageBufferVO: ...
    @abstractmethod
    def get_dimensions(self, psd: ImageBufferVO) -> Resolution: ...


class VideoPort(ABC):
    @abstractmethod
    def create_writer(
        self, path: FilePath, fps: FrameRate, size: Resolution
    ) -> VideoWriterVO: ...
    @abstractmethod
    def write_frame(self, writer: VideoWriterVO, frame: FrameBufferVO) -> ToggleVO: ...
    @abstractmethod
    def close_writer(self, writer: VideoWriterVO) -> ToggleVO: ...


class GpuRendererPort(ABC):
    @abstractmethod
    def to_gpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def to_cpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def composite_gpu(self, layers: LayerCollectionVO) -> ImageBufferVO: ...


class LoggerPort(ABC):
    @abstractmethod
    def info(self, msg: MessageVO) -> ToggleVO: ...
    @abstractmethod
    def warning(self, msg: MessageVO) -> ToggleVO: ...
    @abstractmethod
    def error(self, msg: MessageVO) -> ToggleVO: ...
    @abstractmethod
    def debug(self, msg: MessageVO) -> ToggleVO: ...


class NotificationPort(ABC):
    @abstractmethod
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO: ...
    @abstractmethod
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO: ...


class TimePort(ABC):
    @abstractmethod
    def now(self) -> ScalarVO: ...
    @abstractmethod
    def monotonic(self) -> ScalarVO: ...
    @abstractmethod
    def sleep(self, seconds: Duration) -> ToggleVO: ...


class FileSystemPort(ABC):
    @abstractmethod
    def read_bytes(self, path: FilePath) -> ByteSize: ...
    @abstractmethod
    def write_bytes(self, path: FilePath, data: ByteSize) -> ToggleVO: ...
    @abstractmethod
    def exists(self, path: FilePath) -> ToggleVO: ...
    @abstractmethod
    def mkdir(self, path: FilePath, parents: ToggleVO) -> ToggleVO: ...


class ExrExportPort(ABC):
    @abstractmethod
    def export_exr(self, image: ImageBufferVO, path: FilePath) -> ToggleVO: ...


class SystemMonitorPort(ABC):
    @abstractmethod
    def get_cpu_percent(self) -> ScalarVO: ...
    @abstractmethod
    def get_memory_usage(self) -> ScalarVO: ...
    @abstractmethod
    def get_gpu_usage(self) -> ScalarVO: ...


class RandomPort(ABC):
    @abstractmethod
    def random(self) -> ScalarVO: ...
    @abstractmethod
    def randint(self, low: CountVO, high: CountVO) -> CountVO: ...
    @abstractmethod
    def choice(self, seq: LayerCollectionVO) -> ImageBufferVO: ...


class VisualDebugPort(ABC):
    @abstractmethod
    def draw_rect(
        self, image: ImageBufferVO, rect: Rect2D, color: ImageBufferVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def draw_text(
        self, image: ImageBufferVO, pos: Vector2, text: MessageVO, color: ImageBufferVO
    ) -> ImageBufferVO: ...


class UIRendererPort(ABC):
    @abstractmethod
    def render_cursor(
        self, image: ImageBufferVO, pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...
    @abstractmethod
    def render_overlay(self, image: ImageBufferVO, overlay: OverlayBufferVO) -> ImageBufferVO: ...


class CompositorPort(ABC):
    @abstractmethod
    def composite(self, layers: LayerCollectionVO, size: Resolution) -> ImageBufferVO: ...


class LayerCompositorPort(ABC):
    @abstractmethod
    def composite_layer(
        self,
        base: ImageBufferVO,
        layer: ImageBufferVO,
        blend_mode: BlendMode,
        opacity: ScalarVO,
    ) -> ImageBufferVO: ...


class CursorOverlayPort(ABC):
    @abstractmethod
    def render_cursor_overlay(
        self, image: ImageBufferVO, cursor_pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...


class ImageProcessingPort(ABC):
    @abstractmethod
    def process(self, image: ImageBufferVO) -> ImageBufferVO: ...


class RendererPort(ABC):
    @abstractmethod
    def render_frame(self, frame: FrameBufferVO) -> ImageBufferVO: ...


class CachePort(ABC):
    @abstractmethod
    def get(self, key: AssetIdVO) -> ImageBufferVO: ...
    @abstractmethod
    def set(
        self, key: AssetIdVO, value: ImageBufferVO, ttl: CountVO
    ) -> ToggleVO: ...
    @abstractmethod
    def delete(self, key: AssetIdVO) -> ToggleVO: ...


class AssetProviderPort(ABC):
    @abstractmethod
    def get_asset(self, asset_id: AssetIdVO) -> ImageBufferVO: ...
    @abstractmethod
    def list_assets(self) -> LayerCollectionVO: ...


__all__ = [
    "ImageLibraryPort",
    "ArrayMathPort",
    "PsdReaderPort",
    "VideoPort",
    "GpuRendererPort",
    "LoggerPort",
    "NotificationPort",
    "TimePort",
    "FileSystemPort",
    "ExrExportPort",
    "SystemMonitorPort",
    "RandomPort",
    "VisualDebugPort",
    "UIRendererPort",
    "CompositorPort",
    "LayerCompositorPort",
    "CursorOverlayPort",
    "ImageProcessingPort",
    "RendererPort",
    "CachePort",
    "AssetProviderPort",
]
```

---

## File: modules/shared/src/common/contract_adapter_registry_port.py

```python
# PURPOSE: Registry of external adapters injected by bootstrap

from dataclasses import dataclass
from typing import Optional

from .taxonomy_common_vo import FilePath
from .contract_adapter_port import (
    PsdReaderPort,
    VideoPort,
    LoggerPort,
    NotificationPort,
    TimePort,
    FileSystemPort,
)
from ..rendering.contract_rendering_adapter_ports import (
    ImageLibraryPort,
    ArrayMathPort,
    ExrExportPort,
    GpuRendererPort,
)
from ..system.contract_system_adapter_ports import SystemMonitorPort


@dataclass
class ExternalAdapters:
    """
    Registry of required external adapters.
    Populated by Bootstrap via Infrastructure.
    """

    image_lib: ImageLibraryPort
    array_math: ArrayMathPort
    psd_reader: PsdReaderPort

    # Extended Capabilities
    video_port: Optional[VideoPort] = None
    gpu_renderer: Optional[GpuRendererPort] = None
    logger: Optional[LoggerPort] = None
    notifier: Optional[NotificationPort] = None
    time_port: Optional[TimePort] = None
    file_system: Optional[FileSystemPort] = None
    exr_export: Optional[ExrExportPort] = None
    system_monitor: Optional[SystemMonitorPort] = None

    def validate(self) -> None:
        """Ensure all required adapters are present."""
        if not self.image_lib:
            raise ValueError("ExternalAdapters: Missing image_lib implementation")
        if not self.array_math:
            raise ValueError("ExternalAdapters: Missing array_math implementation")
        if not self.psd_reader:
            raise ValueError("ExternalAdapters: Missing psd_reader implementation")

        # Optional validation for typically required services
        # if not self.logger:
        #     raise ValueError("ExternalAdapters: Missing logger implementation")
```

---

## File: modules/shared/src/common/contract_renderable_protocol.py

```python
from abc import ABC, abstractmethod
# PURPOSE: Renderable requirements and spec definitions



from .taxonomy_common_vo import (
    RenderableRequirements,
    CameraType,
    TimelineCapability,
)


class Renderable(ABC):
    """Protocol for objects that can be rendered into a video timeline.

    Any domain object that participates in the final render must be able to
    describe its resource needs (requirements), the camera movement it expects
    (camera type), and the timeline capability it relies on.
    """

    @abstractmethod
    def renderable_requirements(self) -> RenderableRequirements:
        """Return the resource requirements needed to render this object."""
        ...

    @abstractmethod
    def camera_type(self) -> CameraType:
        """Return the camera movement type used when rendering."""
        ...

    @abstractmethod
    def timeline_capability(self) -> TimelineCapability:
        """Return the timeline capability required for rendering."""
        ...


SpecRenderable = RenderableRequirements

__all__ = [
    "Renderable",
    "SpecRenderable",
    "RenderableRequirements",
    "CameraType",
    "TimelineCapability",
]
```

---

## File: modules/shared/src/common/taxonomy_base_entity.py

```python
# PURPOSE: Base entity classes for domain objects

from typing import Protocol, TypeVar, runtime_checkable

from .taxonomy_event_constant import LIFECYCLEEVENTNAME_JOB_SUBMITTED

T = TypeVar("T", bound="BaseEntity")


@runtime_checkable
class BaseEntity(Protocol):
    """Protocol for all Domain Entities. Every entity must have identity and serialization."""

    _default_event: str = LIFECYCLEEVENTNAME_JOB_SUBMITTED

    @property
    def id(self) -> object:
        """Entities must have a unique identifier."""
        ...

    def to_dict(self):
        """Serialize entity state to dictionary."""
        ...

    @classmethod
    def from_dict(cls, data) -> "BaseEntity":
        """Reconstruct entity from dictionary."""
        ...


__all__ = ["BaseEntity", "LIFECYCLEEVENTNAME_JOB_SUBMITTED"]
```

---

## File: modules/shared/src/common/taxonomy_base_error.py

```python
# PURPOSE: Base error types for domain exceptions

from dataclasses import dataclass, field

from .taxonomy_common_vo import Uuid
from .taxonomy_base_event import ErrorCategory, ErrorMessage, ErrorContext


# ── Base Domain Error ──


@dataclass(frozen=True)
class BaseDomainError(Exception):
    """Base for all domain errors. Caught uniformly by error handlers."""

    error_id: Uuid
    category: ErrorCategory
    message: ErrorMessage
    context: ErrorContext = field(default_factory=ErrorContext)

    def __str__(self) -> str:
        ctx = f" | context: {self.context.data}" if self.context.data else ""
        return f"[{self.category.value}] {self.message.value}{ctx}"


# ── Recoverable Error ──


@dataclass(frozen=True)
class RecoverableError(BaseDomainError):
    """Error that can be retried or recovered from."""

    retry_count: int = 0
    max_retries: int = 3

    @property
    def can_retry(self) -> bool:
        return self.retry_count < self.max_retries


# ── Fatal Error ──


@dataclass(frozen=True)
class FatalError(BaseDomainError):
    """Error that cannot be recovered from. Pipeline must abort."""


# ── Warning ──


@dataclass(frozen=True)
class SystemWarning:
    """Non-fatal warning that does not stop processing."""

    category: ErrorCategory
    message: ErrorMessage
    context: ErrorContext = field(default_factory=ErrorContext)

    def __str__(self) -> str:
        ctx = f" | context: {self.context.data}" if self.context.data else ""
        return f"[WARNING:{self.category.value}] {self.message.value}{ctx}"


__all__ = [
    "BaseDomainError",
    "RecoverableError",
    "FatalError",
    "SystemWarning",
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

## File: modules/shared/src/common/taxonomy_event_constant.py

```python
# PURPOSE: Event name constants for the domain event bus


# ── LifecycleEventName ──

LIFECYCLEEVENTNAME_JOB_SUBMITTED = "lifecycle.job_submitted"
LIFECYCLEEVENTNAME_JOB_STARTED = "lifecycle.job_started"
LIFECYCLEEVENTNAME_JOB_COMPLETED = "lifecycle.job_completed"
LIFECYCLEEVENTNAME_JOB_FAILED = "lifecycle.job_failed"
LIFECYCLEEVENTNAME_JOB_CANCELLED = "lifecycle.job_cancelled"

# ── ProgressEventName ──

PROGRESSEVENTNAME_PHASE_CHANGED = "progress.phase_changed"
PROGRESSEVENTNAME_FRAME_COMPLETED = "progress.frame_completed"
PROGRESSEVENTNAME_PROGRESS_UPDATED = "progress.updated"
PROGRESSEVENTNAME_ETA_UPDATED = "progress.eta_updated"

# ── ScriptingEventName ──

SCRIPTINGEVENTNAME_PSD_PARSED = "scripting.psd_parsed"
SCRIPTINGEVENTNAME_LAYER_ANALYZED = "scripting.layer_analyzed"
SCRIPTINGEVENTNAME_TIMELINE_GENERATED = "scripting.timeline_generated"
SCRIPTINGEVENTNAME_SCRIPTING_FAILED = "scripting.failed"
SCRIPTINGEVENTNAME_LAYER_CLASSIFIED = "scripting.layer_classified"

# ── AnimationEventName ──

ANIMATIONEVENTNAME_ANIMATION_STARTED = "animation.started"
ANIMATIONEVENTNAME_ANIMATION_COMPLETED = "animation.completed"
ANIMATIONEVENTNAME_BRUSH_STROKE_ANIMATED = "animation.brush_stroke"
ANIMATIONEVENTNAME_DRAG_ANIMATED = "animation.drag"
ANIMATIONEVENTNAME_KEYFRAME_INTERPOLATED = "animation.keyframe_interpolated"
ANIMATIONEVENTNAME_ANIMATION_FAILED = "animation.failed"

# ── CompositingEventName ──

COMPOSITINGEVENTNAME_COMPOSITING_STARTED = "compositing.started"
COMPOSITINGEVENTNAME_COMPOSITING_COMPLETED = "compositing.completed"
COMPOSITINGEVENTNAME_FRAME_COMPOSITED = "compositing.frame_composited"
COMPOSITINGEVENTNAME_BLEND_MODE_APPLIED = "compositing.blend_applied"
COMPOSITINGEVENTNAME_CURSOR_OVERLAY_ADDED = "compositing.cursor_overlay"
COMPOSITINGEVENTNAME_UI_OVERLAY_ADDED = "compositing.ui_overlay"
COMPOSITINGEVENTNAME_COMPOSITING_FAILED = "compositing.failed"

# ── CameraEventName ──

CAMERAEVENTNAME_CAMERA_MOVED = "camera.moved"
CAMERAEVENTNAME_ZOOM_CHANGED = "camera.zoom_changed"
CAMERAEVENTNAME_VIEWPORT_UPDATED = "camera.viewport_updated"
CAMERAEVENTNAME_CAMERA_PATH_COMPUTED = "camera.path_computed"
CAMERAEVENTNAME_CAMERA_FAILED = "camera.failed"

# ── TemperamentEventName ──

TEMPERAMENTEVENTNAME_TEMPERAMENT_APPLIED = "temperament.applied"
TEMPERAMENTEVENTNAME_HESITATION_OCCURRED = "temperament.hesitation"
TEMPERAMENTEVENTNAME_VARIATION_ADDED = "temperament.variation"
TEMPERAMENTEVENTNAME_SPEED_CHANGED = "temperament.speed_changed"

# ── RenderingEventName ──

RENDERINGEVENTNAME_ENCODING_STARTED = "rendering.encoding_started"
RENDERINGEVENTNAME_ENCODING_PROGRESS = "rendering.encoding_progress"
RENDERINGEVENTNAME_ENCODING_COMPLETED = "rendering.encoding_completed"
RENDERINGEVENTNAME_ENCODING_FAILED = "rendering.encoding_failed"
RENDERINGEVENTNAME_OUTPUT_GENERATED = "rendering.output_generated"

# ── DecisionEventName ──

DECISIONEVENTNAME_LAYER_CLASSIFIED = "decision.layer_classified"
DECISIONEVENTNAME_NARRATIVE_PLANNED = "decision.narrative_planned"
DECISIONEVENTNAME_TIMELINE_ORDERED = "decision.timeline_ordered"
DECISIONEVENTNAME_DECISION_OVERRIDDEN = "decision.overridden"

# ── HealthEventName ──

HEALTHEVENTNAME_WARNING_RAISED = "health.warning"
HEALTHEVENTNAME_ERROR_OCCURRED = "health.error"
HEALTHEVENTNAME_SYSTEM_RECOVERED = "health.recovered"
HEALTHEVENTNAME_MEMORY_HIGH = "health.memory_high"
HEALTHEVENTNAME_DISK_SPACE_LOW = "health.disk_low"


__all__ = [
    "LIFECYCLEEVENTNAME_JOB_SUBMITTED",
    "LIFECYCLEEVENTNAME_JOB_STARTED",
    "LIFECYCLEEVENTNAME_JOB_COMPLETED",
    "LIFECYCLEEVENTNAME_JOB_FAILED",
    "LIFECYCLEEVENTNAME_JOB_CANCELLED",
    "PROGRESSEVENTNAME_PHASE_CHANGED",
    "PROGRESSEVENTNAME_FRAME_COMPLETED",
    "PROGRESSEVENTNAME_PROGRESS_UPDATED",
    "PROGRESSEVENTNAME_ETA_UPDATED",
    "SCRIPTINGEVENTNAME_PSD_PARSED",
    "SCRIPTINGEVENTNAME_LAYER_ANALYZED",
    "SCRIPTINGEVENTNAME_TIMELINE_GENERATED",
    "SCRIPTINGEVENTNAME_SCRIPTING_FAILED",
    "SCRIPTINGEVENTNAME_LAYER_CLASSIFIED",
    "ANIMATIONEVENTNAME_ANIMATION_STARTED",
    "ANIMATIONEVENTNAME_ANIMATION_COMPLETED",
    "ANIMATIONEVENTNAME_BRUSH_STROKE_ANIMATED",
    "ANIMATIONEVENTNAME_DRAG_ANIMATED",
    "ANIMATIONEVENTNAME_KEYFRAME_INTERPOLATED",
    "ANIMATIONEVENTNAME_ANIMATION_FAILED",
    "COMPOSITINGEVENTNAME_COMPOSITING_STARTED",
    "COMPOSITINGEVENTNAME_COMPOSITING_COMPLETED",
    "COMPOSITINGEVENTNAME_FRAME_COMPOSITED",
    "COMPOSITINGEVENTNAME_BLEND_MODE_APPLIED",
    "COMPOSITINGEVENTNAME_CURSOR_OVERLAY_ADDED",
    "COMPOSITINGEVENTNAME_UI_OVERLAY_ADDED",
    "COMPOSITINGEVENTNAME_COMPOSITING_FAILED",
    "CAMERAEVENTNAME_CAMERA_MOVED",
    "CAMERAEVENTNAME_ZOOM_CHANGED",
    "CAMERAEVENTNAME_VIEWPORT_UPDATED",
    "CAMERAEVENTNAME_CAMERA_PATH_COMPUTED",
    "CAMERAEVENTNAME_CAMERA_FAILED",
    "TEMPERAMENTEVENTNAME_TEMPERAMENT_APPLIED",
    "TEMPERAMENTEVENTNAME_HESITATION_OCCURRED",
    "TEMPERAMENTEVENTNAME_VARIATION_ADDED",
    "TEMPERAMENTEVENTNAME_SPEED_CHANGED",
    "RENDERINGEVENTNAME_ENCODING_STARTED",
    "RENDERINGEVENTNAME_ENCODING_PROGRESS",
    "RENDERINGEVENTNAME_ENCODING_COMPLETED",
    "RENDERINGEVENTNAME_ENCODING_FAILED",
    "RENDERINGEVENTNAME_OUTPUT_GENERATED",
    "DECISIONEVENTNAME_LAYER_CLASSIFIED",
    "DECISIONEVENTNAME_NARRATIVE_PLANNED",
    "DECISIONEVENTNAME_TIMELINE_ORDERED",
    "DECISIONEVENTNAME_DECISION_OVERRIDDEN",
    "HEALTHEVENTNAME_WARNING_RAISED",
    "HEALTHEVENTNAME_ERROR_OCCURRED",
    "HEALTHEVENTNAME_SYSTEM_RECOVERED",
    "HEALTHEVENTNAME_MEMORY_HIGH",
    "HEALTHEVENTNAME_DISK_SPACE_LOW",
]
```

---

## File: modules/shared/src/compositor/__init__.py

```python
"""
Module: shared.compositor

Purpose:
    Shared types for the compositor feature (events, layer, UI, visual types, contracts).
"""

from .taxonomy_compositor_event import (
    CompositingStartedEvent,
    FrameCompositedEvent,
    BlendModeAppliedEvent,
    CursorOverlayAddedEvent,
    CompositingCompletedEvent,
    CompositingFailedEvent,
)
from .taxonomy_compositor_layer_vo import (
    LayerName,
    LayerCount,
    LayerPosition,
    LayerOpacity,
    LayerVisibility,
    LayerConfig,
)
from .taxonomy_compositor_layer_entity import VisualHierarchy, VisualLayer
from .taxonomy_compositor_ui_vo import (
    CursorStyle,
    CursorTrailPoint,
    OverlayType,
    OverlayAnchor,
    ColorTuple,
    OverlayContent,
    CursorConfig,
    TrailConfig,
    OverlayConfig,
)
from .taxonomy_compositor_ui_entity import (
    CursorEntity,
    UIOverlayEntity,
    OverlayStack,
)
from .taxonomy_compositor_visual_vo import (
    BlendMode,
    BorderValue,
    ImageData,
    RenderPass,
    ResolutionManager,
    MotionBlur,
    StaticOverlay,
    UITheme,
    VisibilityStateValue,
    ZOrder,
)
from .contract_compositor_protocol import *
from .contract_compositor_adapter_ports import *
from .contract_ui_overlay_port import *
from .contract_reveal_mask_port import *
from .contract_draw_cursor_ui_port import *
from .contract_draw_cursor_icon_port import *
from .contract_brush_cursor_pos_port import *
from .contract_image_processor_port import *
from .contract_image_processing_adapter_port import *

__all__ = [
    # Events
    "CompositingStartedEvent",
    "FrameCompositedEvent",
    "BlendModeAppliedEvent",
    "CursorOverlayAddedEvent",
    "CompositingCompletedEvent",
    "CompositingFailedEvent",
    # Layer VOs
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
    # Layer Entities
    "VisualHierarchy",
    "VisualLayer",
    # UI VOs
    "CursorStyle",
    "CursorTrailPoint",
    "OverlayType",
    "OverlayAnchor",
    "ColorTuple",
    "OverlayContent",
    "CursorConfig",
    "TrailConfig",
    "OverlayConfig",
    # UI Entities
    "CursorEntity",
    "UIOverlayEntity",
    "OverlayStack",
    # Visual VOs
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
]
```

---

## File: modules/shared/src/compositor/contract_brush_cursor_pos_port.py

```python
# PURPOSE: Function type for brush cursor position lookup

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO


class BrushCursorPosFn(ABC):
    @abstractmethod
    def __call__(
        self, w: ScalarVO, h: ScalarVO, progress: ScalarVO
    ) -> tuple[float, float, float]: ...
```

---

## File: modules/shared/src/compositor/contract_brush_tool_factory_port.py

```python
# PURPOSE: Port for creating brush tool instances

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class BrushToolFactoryProtocol(ABC):
    """Outbound port for brush tool factory operations."""

    @abstractmethod
    def __call__(self, bounds: Rect2D) -> ImageBufferVO: ...
```

---

## File: modules/shared/src/compositor/contract_compositor_adapter_ports.py

```python
from abc import ABC, abstractmethod
# PURPOSE: Compositor-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    BlendMode,
    ImageBufferVO,
    LayerCollectionVO,
    OverlayBufferVO,
    Resolution,
    ScalarVO,
    Vector2,
)
from ..common.taxonomy_base_vo import ToolType


class LayerCompositorPort(ABC):
    @abstractmethod
    def composite_layer(
        self,
        base: ImageBufferVO,
        layer: ImageBufferVO,
        blend_mode: BlendMode,
        opacity: ScalarVO,
    ) -> ImageBufferVO: ...


class CursorOverlayPort(ABC):
    @abstractmethod
    def render_cursor_overlay(
        self, image: ImageBufferVO, cursor_pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...


class UIRendererPort(ABC):
    @abstractmethod
    def render_cursor(
        self, image: ImageBufferVO, pos: Vector2, tool: ToolType
    ) -> ImageBufferVO: ...
    @abstractmethod
    def render_overlay(self, image: ImageBufferVO, overlay: OverlayBufferVO) -> ImageBufferVO: ...


class CompositorPort(ABC):
    @abstractmethod
    def composite(self, layers: LayerCollectionVO, size: Resolution) -> ImageBufferVO: ...


class ImageProcessingPort(ABC):
    @abstractmethod
    def process(self, image: ImageBufferVO) -> ImageBufferVO: ...
```

---

## File: modules/shared/src/compositor/contract_compositor_protocol.py

```python
# PURPOSE: Agent-level protocol for compositor orchestrator


from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ResultBox, BlendMode, ScalarVO, LayerId


class Compositor(ABC):
    """
    Role: The Visual Assembler
    Responsibility: Combines layers, applies blend modes, manages
    visual hierarchy, and produces the final composite image.
    """

    @abstractmethod
    def composite_layers(self, layer_ids: LayerCollectionVO) -> ResultBox:
        """Merge multiple layers into a single composite."""
        ...

    @abstractmethod
    def set_blend_mode(self, layer_id: LayerId, mode: BlendMode) -> ResultBox:
        """Apply a blend mode to a specific layer."""
        ...

    @abstractmethod
    def reorder_layer(self, layer_id: LayerId, new_index: ScalarVO) -> ResultBox:
        """Move a layer to a new position in the stack."""
        ...

    @abstractmethod
    def flatten(self) -> ResultBox:
        """Flatten all visible layers into a single output."""
        ...


__all__ = ["Compositor", "CompositorAgent"]

CompositorAgent = Compositor
```

---

## File: modules/shared/src/compositor/contract_draw_cursor_icon_port.py

```python
# PURPOSE: Function type for drawing cursor icons

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class DrawCursorIconFn(ABC):
    @abstractmethod
    def __call__(self, target: ImageBufferVO, x: ScalarVO, y: ScalarVO, cursor_type: ScalarVO) -> None: ...
```

---

## File: modules/shared/src/compositor/contract_draw_cursor_ui_port.py

```python
# PURPOSE: Function type for drawing cursor UI overlays

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class DrawCursorUIFn(ABC):
    @abstractmethod
    def __call__(self, target: ImageBufferVO, x: ScalarVO, y: ScalarVO, r: ScalarVO) -> None: ...
```

---

## File: modules/shared/src/compositor/contract_image_processing_adapter_port.py

```python
# PURPOSE: Port for image processing adapter operations

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class ImageProcessingAdapterProtocol(ABC):
    """Outbound port for image processing adapter operations."""

    @abstractmethod
    def load_image(self, path: FilePath) -> ImageBufferVO: ...

    @abstractmethod
    def save_image(self, image: ImageBufferVO, path: FilePath) -> None: ...

    @abstractmethod
    def composite_alpha(
        self, base: ImageBufferVO, overlay: ImageBufferVO, position: tuple[int, int]
    ) -> ImageBufferVO: ...
```

---

## File: modules/shared/src/compositor/contract_image_processor_port.py

```python
# PURPOSE: Port for image processing operations

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class ImageProcessorProtocol(ABC):
    """Outbound port for image processor operations."""

    @abstractmethod
    def apply_mask(self, image: ImageBufferVO, mask: ImageBufferVO) -> ImageBufferVO: ...

    @abstractmethod
    def create_empty_image(
        self,
        width: int,
        height: int,
        color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0),
        mode: str = "RGBA",
    ) -> ImageBufferVO: ...

    @abstractmethod
    def paste_image(
        self,
        target: ImageBufferVO,
        source: ImageBufferVO,
        position: tuple[int, int],
        use_alpha: bool = True,
    ) -> ImageBufferVO: ...

    @abstractmethod
    def draw_rectangle(
        self,
        image: ImageBufferVO,
        top_left: tuple[int, int],
        bottom_right: tuple[int, int],
        color: tuple[int, int, int, int],
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> ImageBufferVO: ...

    @abstractmethod
    def draw_ellipse(
        self, image: ImageBufferVO, bbox: tuple[float, float, float, float], fill: tuple[int, ...]
    ) -> ImageBufferVO: ...

    @abstractmethod
    def draw_ellipse_outline(
        self,
        image: ImageBufferVO,
        bbox: tuple[float, float, float, float],
        color: tuple[int, ...],
        width: int = 1,
    ) -> ImageBufferVO: ...

    @abstractmethod
    def composite(self, background: ImageBufferVO, foreground: ImageBufferVO) -> ImageBufferVO: ...

    @abstractmethod
    def get_size(self, image: ImageBufferVO) -> Resolution: ...

    @abstractmethod
    def copy_image(self, image: ImageBufferVO) -> ImageBufferVO: ...
```

---

## File: modules/shared/src/compositor/contract_mask_generator_port.py

```python
# PURPOSE: Port for generating reveal masks

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class MaskGeneratorProtocol(ABC):
    """Outbound port for mask generation operations."""

    @abstractmethod
    def __call__(  # noqa: PLR0913
        self,
        layer_size: tuple[int, int],
        path: list[tuple[float, float]],
        progress: float,
        brush_size: int,
        blur_radius: int,
        layer_origin: tuple[int, int],
        image_processor: "ImageProcessorProtocol",
    ) -> ImageBufferVO: ...
```

---

## File: modules/shared/src/compositor/contract_path_generator_port.py

```python
# PURPOSE: Port for generating brush/drag paths

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO


class PathGeneratorProtocol(ABC):
    """Outbound port for path generation operations."""

    @abstractmethod
    def __call__(self, bounds: Rect2D, duration: ScalarVO, brush_size: ScalarVO) -> LayerCollectionVO: ...
```

---

## File: modules/shared/src/compositor/contract_reveal_mask_port.py

```python
# PURPOSE: Function type for applying reveal masks

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class RevealMaskFn(ABC):
    @abstractmethod
    def __call__(self, img: ImageBufferVO, progress: ScalarVO) -> ImageBufferVO: ...
```

---

## File: modules/shared/src/compositor/contract_ui_overlay_port.py

```python
# PURPOSE: Port for UI overlay rendering

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class UIOverlayProtocol(ABC):
    """Outbound port for UI overlay rendering operations."""

    @abstractmethod
    def draw_toolbar(
        self, frame: ImageBufferVO, image_processor: ImageBufferVO, active_tool: ScalarVO = ScalarVO("move")
    ) -> ImageBufferVO:
        """Draw side toolbars on the frame."""
        ...

    @abstractmethod
    def draw_layers_panel(
        self, frame: ImageBufferVO, image_processor: ImageBufferVO, layers: list[ImageBufferVO], active_layer_idx: ScalarVO
    ) -> ImageBufferVO:
        """Draw the layers panel on the frame."""
        ...

    @abstractmethod
    def draw_header(self, frame: ImageBufferVO, image_processor: ImageBufferVO, project_name: ScalarVO) -> ImageBufferVO:
        """Draw the application header/top bar."""
        ...
```

---

## File: modules/shared/src/compositor/taxonomy_compositor_event.py

```python
# PURPOSE: Compositing domain events

from dataclasses import dataclass, field
from typing import Dict, Optional

from ..common.taxonomy_common_vo import (
    LayerId,
    Timestamp,
    FrameNumber,
    FrameCount,
)
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    CompositingEventName,
    JobId,
    DurationMs,
    LayerCount,
    BlendCount,
    ErrorCode,
    ErrorMessage,
    Coordinate2D,
    Dimensions2D,
    BlendModeName,
    CursorStyleName,
    FrameIndex,
)


@dataclass(frozen=True)
class CompositingStartedEvent:
    """Public event: Compositing phase started."""

    job_id: JobId
    frame_count: FrameIndex
    blend_mode_count: FrameIndex
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.COMPOSITING_STARTED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "frames": self.frame_count.value,
                "blend_modes": self.blend_mode_count.value,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class FrameCompositedEvent:
    """Public event: Single frame composited and ready for encoding."""

    job_id: JobId
    frame_number: FrameNumber
    layer_count: LayerCount
    blend_count: BlendCount
    dimensions: Dimensions2D
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.FRAME_COMPOSITED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "frame": self.frame_number.frame,
                "layers": self.layer_count.count,
                "blends": self.blend_count.count,
                "dimensions": {"w": self.dimensions.width, "h": self.dimensions.height},
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class BlendModeAppliedEvent:
    """Public event: Blend mode applied during compositing."""

    job_id: JobId
    frame_number: FrameNumber
    layer_id: LayerId
    blend_mode: BlendModeName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.BLEND_MODE_APPLIED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "frame": self.frame_number.frame,
                "layer_id": self.layer_id.value,
                "blend_mode": self.blend_mode.value,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class CursorOverlayAddedEvent:
    """Public event: Cursor overlay composited onto frame."""

    job_id: JobId
    frame_number: FrameNumber
    cursor_pos: Coordinate2D
    cursor_style: CursorStyleName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.CURSOR_OVERLAY_ADDED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "frame": self.frame_number.frame,
                "cursor": {"x": self.cursor_pos.x, "y": self.cursor_pos.y},
                "style": self.cursor_style.value,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class CompositingCompletedEvent:
    """Public event: All frames composited successfully."""

    job_id: JobId
    total_frames: FrameCount
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.COMPOSITING_COMPLETED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "frames": self.total_frames.count,
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class CompositingFailedEvent:
    """Public event: Compositing phase failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    failed_frame: Optional[int] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, object] = {
            "job_id": self.job_id.value,
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
        }
        if self.failed_frame is not None:
            data["failed_frame"] = self.failed_frame
        return EventPayload.create(
            event_type=CompositingEventName.COMPOSITING_FAILED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=self.job_id.value,
        )


__all__ = [
    "CompositingStartedEvent",
    "FrameCompositedEvent",
    "BlendModeAppliedEvent",
    "CursorOverlayAddedEvent",
    "CompositingCompletedEvent",
    "CompositingFailedEvent",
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

## File: modules/shared/src/compositor/taxonomy_compositor_layer_vo.py

```python
# PURPOSE: Layer value objects: LayerName, LayerOpacity, LayerVisibility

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

## File: modules/shared/src/compositor/taxonomy_compositor_ui_entity.py

```python
# PURPOSE: UI entity for overlay and cursor rendering

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias

# Sibling imports (vertical slice - from taxonomy_compositor_ui_vo)
from .taxonomy_compositor_ui_vo import (
    CursorStyle,
    CursorTrailPoint,
    OverlayType,
    OverlayAnchor,
    OverlayContent,
    CursorConfig,
    TrailConfig,
    OverlayConfig,
)

# Cross-domain imports
from ..animator.taxonomy_animator_camera_vo import WorldCoordinate, ViewportCoordinate
from ..common.taxonomy_common_vo import Opacity
from ..common.taxonomy_base_entity import BaseEntity

# ── Entity-local type aliases (wrap primitives per AES401) ──
CursorIdentifier: TypeAlias = str
OverlayIdentifier: TypeAlias = str
ToolType: TypeAlias = str
OverlayText: TypeAlias = str
FrameIndex: TypeAlias = int
ViewportPixel: TypeAlias = int


# ── Cursor Entity ──


@dataclass
class CursorEntity(BaseEntity):
    """Runtime cursor entity managing position, visibility, style, and trail."""

    cursor_id: CursorIdentifier
    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    viewport_position: ViewportCoordinate = field(default_factory=ViewportCoordinate)
    style: CursorStyle = CursorStyle.DEFAULT
    opacity: Opacity = field(default_factory=Opacity.full)
    config: CursorConfig = field(default_factory=CursorConfig)
    trail: Sequence[CursorTrailPoint] = field(default_factory=list)
    trail_config: TrailConfig = field(default_factory=TrailConfig)
    linked_tool_id: str | None = None

    @property
    def id(self) -> str:
        return self.cursor_id

    @property
    def size(self) -> float:
        return self.config.default_size

    @property
    def is_visible(self) -> bool:
        return self.config.default_is_visible

    @property
    def is_active(self) -> bool:
        return self.config.default_is_active

    @property
    def trail_enabled(self) -> bool:
        return not self.trail_config.is_disabled and self.is_active

    def move_to(
        self, world_x: float, world_y: float, viewport_x: float, viewport_y: float
    ) -> None:
        old_position = self.position
        object.__setattr__(self, "position", WorldCoordinate(x=world_x, y=world_y))
        object.__setattr__(
            self, "viewport_position", ViewportCoordinate(x=viewport_x, y=viewport_y)
        )
        if self.trail_enabled and (
            old_position.x != world_x or old_position.y != world_y
        ):
            self._record_trail_point()

    def _record_trail_point(self) -> None:
        from ..common.taxonomy_common_vo import FrameNumber

        trail = object.__getattribute__(self, "trail")
        trail.append(
            CursorTrailPoint(
                position=self.viewport_position,
                frame=FrameNumber(frame=len(trail)),
            )
        )
        if len(trail) > self.trail_config.max_length:
            trail.pop(0)

    def fade_trail(self) -> None:
        if self.trail_config.is_disabled:
            return
        trail = object.__getattribute__(self, "trail")
        faded = [
            CursorTrailPoint(
                position=tp.position,
                frame=tp.frame,
                opacity=max(0.0, tp.opacity - self.trail_config.fade_speed),
                size=tp.size,
            )
            for tp in trail
        ]
        trail[:] = [tp for tp in faded if tp.opacity > self.trail_config.min_opacity]

    def set_style(self, style: CursorStyle) -> None:
        object.__setattr__(self, "style", style)

    def set_tool_cursor(self, tool_type: ToolType) -> None:
        object.__setattr__(self, "style", CursorStyle.for_tool(tool_type))

    def show(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=True,
            default_is_active=self.config.default_is_active,
        )
        object.__setattr__(self, "config", new_cfg)

    def hide(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=False,
            default_is_active=self.config.default_is_active,
        )
        object.__setattr__(self, "config", new_cfg)

    def activate(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=self.config.default_is_visible,
            default_is_active=True,
        )
        object.__setattr__(self, "config", new_cfg)

    def deactivate(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=self.config.default_is_visible,
            default_is_active=False,
        )
        object.__setattr__(self, "config", new_cfg)
        object.__setattr__(self, "trail", [])

    def to_dict(self) -> dict:
        return {
            "id": self.cursor_id,
            "pos": {"x": self.position.x, "y": self.position.y},
            "vp": {"x": self.viewport_position.x, "y": self.viewport_position.y},
            "style": self.style.value,
            "opacity": self.opacity.value,
            "size": self.size,
            "visible": self.is_visible,
            "active": self.is_active,
            "trail_len": len(self.trail),
            "tool": self.linked_tool_id,
        }

    @classmethod
    def from_dict(cls, data) -> "CursorEntity":
        pos = data.get("pos", {})
        vp = data.get("vp", {})
        cursor_cfg = CursorConfig(
            default_size=data.get("size", 16.0),
            default_is_visible=data.get("visible", True),
            default_is_active=data.get("active", False),
        )
        return cls(
            cursor_id=data["id"],
            position=WorldCoordinate(x=pos.get("x", 0), y=pos.get("y", 0)),
            viewport_position=ViewportCoordinate(x=vp.get("x", 0), y=vp.get("y", 0)),
            style=CursorStyle(data.get("style", "default")),
            opacity=Opacity(value=data.get("opacity", 1.0)),
            config=cursor_cfg,
            linked_tool_id=data.get("tool"),
        )


# ── UI Overlay Entity ──


@dataclass
class UIOverlayEntity(BaseEntity):
    """Runtime UI overlay entity managing position, content, and visibility."""

    overlay_id: OverlayIdentifier
    overlay_type: OverlayType
    anchor: OverlayAnchor = OverlayAnchor.BOTTOM_CENTER
    position: ViewportCoordinate = field(default_factory=ViewportCoordinate)
    config: OverlayConfig = field(default_factory=OverlayConfig)
    content: OverlayContent = field(default_factory=OverlayContent)
    opacity: Opacity = field(default_factory=Opacity.full)
    start_frame: FrameIndex = 0
    end_frame: FrameIndex = 0
    metadata: Mapping[str, object] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.overlay_id

    @property
    def is_visible(self) -> bool:
        return self.config.default_is_visible

    @property
    def is_persistent(self) -> bool:
        return self.config.default_is_persistent

    @property
    def offset_x(self) -> int:
        return self.config.default_offset_x

    @property
    def offset_y(self) -> int:
        return self.config.default_offset_y

    @property
    def width(self) -> int:
        return self.config.default_width

    @property
    def height(self) -> int:
        return self.config.default_height

    @property
    def layer_order(self) -> int:
        return self.config.default_layer_order

    @property
    def is_timed(self) -> bool:
        return bool(self.start_frame > 0 or self.end_frame > 0)

    def is_visible_at(self, frame: FrameIndex) -> bool:
        if not self.is_visible:
            return False
        if self.is_timed:
            if self.start_frame > 0 and frame < self.start_frame:
                return False
            if self.end_frame > 0 and frame > self.end_frame:
                return False
        return True

    def move_to_anchor(self, viewport_width: ViewportPixel, viewport_height: ViewportPixel) -> None:
        x, y = self.anchor.resolve_position(
            viewport_width,
            viewport_height,
            self.offset_x,
            self.offset_y,
            self.config.viewport_padding,
        )
        object.__setattr__(self, "position", ViewportCoordinate(x=x, y=y))

    def show(self) -> None:
        new_cfg = OverlayConfig(
            default_layer_order=self.config.default_layer_order,
            viewport_padding=self.config.viewport_padding,
            default_font_size=self.config.default_font_size,
            default_opacity=self.config.default_opacity,
            default_start_frame=self.config.default_start_frame,
            default_end_frame=self.config.default_end_frame,
            default_width=self.config.default_width,
            default_height=self.config.default_height,
            default_offset_x=self.config.default_offset_x,
            default_offset_y=self.config.default_offset_y,
            default_is_visible=True,
            default_is_persistent=self.config.default_is_persistent,
        )
        object.__setattr__(self, "config", new_cfg)

    def hide(self) -> None:
        new_cfg = OverlayConfig(
            default_layer_order=self.config.default_layer_order,
            viewport_padding=self.config.viewport_padding,
            default_font_size=self.config.default_font_size,
            default_opacity=self.config.default_opacity,
            default_start_frame=self.config.default_start_frame,
            default_end_frame=self.config.default_end_frame,
            default_width=self.config.default_width,
            default_height=self.config.default_height,
            default_offset_x=self.config.default_offset_x,
            default_offset_y=self.config.default_offset_y,
            default_is_visible=False,
            default_is_persistent=self.config.default_is_persistent,
        )
        object.__setattr__(self, "config", new_cfg)

    def set_text(self, text: OverlayText) -> None:
        object.__setattr__(
            self,
            "content",
            OverlayContent(
                text=text,
                font_size=self.config.default_font_size,
                color=self.content.color,
                icon=self.content.icon,
                data=self.content.data,
            ),
        )

    def to_dict(self):
        return {
            "id": self.overlay_id,
            "type": self.overlay_type.value,
            "anchor": self.anchor.value,
            "pos": {"x": self.position.x, "y": self.position.y},
            "offset": {"x": self.offset_x, "y": self.offset_y},
            "size": {"w": self.width, "h": self.height},
            "content": self.content.text,
            "opacity": self.opacity.value,
            "visible": self.is_visible,
            "persistent": self.is_persistent,
            "timing": {"start": self.start_frame, "end": self.end_frame},
            "order": self.layer_order,
        }

    @classmethod
    def from_dict(cls, data) -> "UIOverlayEntity":
        pos = data.get("pos", {})
        timing = data.get("timing", {})
        cfg = OverlayConfig(
            default_layer_order=data.get("order", 100),
            default_is_visible=data.get("visible", True),
            default_is_persistent=data.get("persistent", True),
        )
        return cls(
            overlay_id=data["id"],
            overlay_type=OverlayType(data.get("type", "label")),
            anchor=OverlayAnchor(data.get("anchor", "bottom_center")),
            position=ViewportCoordinate(x=pos.get("x", 0), y=pos.get("y", 0)),
            config=cfg,
            content=OverlayContent(text=data.get("content", "")),
            opacity=Opacity(value=data.get("opacity", 1.0)),
            start_frame=timing.get("start", 0),
            end_frame=timing.get("end", 0),
        )


# ── Overlay Stack ──


@dataclass
class OverlayStack:
    """Manages stacking order and visibility of UI overlays."""

    overlays: Sequence[UIOverlayEntity] = field(default_factory=list)

    def add(self, overlay: UIOverlayEntity) -> None:
        object.__getattribute__(self, "overlays").append(overlay)
        self._sort_by_order()

    def remove(self, overlay_id: OverlayIdentifier) -> bool:
        overlays = object.__getattribute__(self, "overlays")
        before = len(overlays)
        object.__setattr__(
            self, "overlays", [o for o in overlays if o.overlay_id != overlay_id]
        )
        return len(object.__getattribute__(self, "overlays")) < before

    def _sort_by_order(self) -> None:
        overlays = object.__getattribute__(self, "overlays")
        object.__setattr__(
            self, "overlays", sorted(overlays, key=lambda o: o.layer_order)
        )

    def get_visible_at(self, frame: FrameIndex) -> list[UIOverlayEntity]:
        return [
            o
            for o in object.__getattribute__(self, "overlays")
            if o.is_visible_at(frame)
        ]

    def get_by_type(self, overlay_type: OverlayType) -> list[UIOverlayEntity]:
        return [
            o
            for o in object.__getattribute__(self, "overlays")
            if o.overlay_type == overlay_type
        ]

    def clear_all(self) -> None:
        object.__setattr__(self, "overlays", [])


__all__ = [
    "CursorEntity",
    "UIOverlayEntity",
    "OverlayStack",
]
```

---

## File: modules/shared/src/compositor/taxonomy_compositor_ui_vo.py

```python
# PURPOSE: UI value objects for interface elements

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, Tuple

# Cross-domain imports
from ..animator.taxonomy_animator_camera_vo import ViewportCoordinate
from ..common.taxonomy_common_vo import FrameNumber


# ── Cursor Style ──


class CursorStyle(Enum):
    """Visual cursor style options."""

    DEFAULT = "default"
    HAND = "hand"
    BRUSH = "brush"
    TEXT = "text"
    CROSSHAIR = "crosshair"
    WAIT = "wait"

    @staticmethod
    def for_tool(tool_type: str) -> "CursorStyle":
        tool_map = {
            "brush": CursorStyle.BRUSH,
            "text": CursorStyle.TEXT,
            "move": CursorStyle.HAND,
            "crop": CursorStyle.CROSSHAIR,
        }
        return tool_map.get(tool_type, CursorStyle.DEFAULT)


# ── Cursor Trail Point ──


@dataclass(frozen=True)
class CursorTrailPoint:
    """Single point in the cursor trail history."""

    position: ViewportCoordinate
    frame: FrameNumber
    opacity: float = 1.0
    size: float = 1.0

    @property
    def is_faded(self) -> bool:
        return self.opacity < 0.3


# ── Overlay Type ──


class OverlayType(Enum):
    """Types of UI overlay elements for the output video."""

    LABEL = "label"
    PROGRESS_BAR = "progress_bar"
    WATERMARK = "watermark"
    ANNOTATION = "annotation"
    FRAME_COUNTER = "frame_counter"
    BRUSH_INDICATOR = "brush_indicator"
    CUSTOM = "custom"

    @property
    def is_overlay(self) -> bool:
        return self in (
            OverlayType.WATERMARK,
            OverlayType.PROGRESS_BAR,
            OverlayType.FRAME_COUNTER,
        )


# ── Overlay Anchor ──


class OverlayAnchor(Enum):
    """Position anchoring for overlays within the viewport."""

    TOP_LEFT = "top_left"
    TOP_CENTER = "top_center"
    TOP_RIGHT = "top_right"
    CENTER_LEFT = "center_left"
    CENTER = "center"
    CENTER_RIGHT = "center_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_CENTER = "bottom_center"
    BOTTOM_RIGHT = "bottom_right"

    @property
    def is_top(self) -> bool:
        return "top" in self.value

    @property
    def is_bottom(self) -> bool:
        return "bottom" in self.value

    @property
    def is_center_vertical(self) -> bool:
        return self == OverlayAnchor.CENTER

    def resolve_position(
        self,
        viewport_width: int,
        viewport_height: int,
        offset_x: int,
        offset_y: int,
        padding: int = 20,
    ) -> Tuple[int, int]:
        x_map = {
            OverlayAnchor.TOP_LEFT: padding,
            OverlayAnchor.CENTER_LEFT: padding,
            OverlayAnchor.BOTTOM_LEFT: padding,
            OverlayAnchor.TOP_CENTER: viewport_width // 2,
            OverlayAnchor.CENTER: viewport_width // 2,
            OverlayAnchor.BOTTOM_CENTER: viewport_width // 2,
            OverlayAnchor.TOP_RIGHT: viewport_width - padding,
            OverlayAnchor.CENTER_RIGHT: viewport_width - padding,
            OverlayAnchor.BOTTOM_RIGHT: viewport_width - padding,
        }
        y_map = {
            OverlayAnchor.TOP_LEFT: padding,
            OverlayAnchor.TOP_CENTER: padding,
            OverlayAnchor.TOP_RIGHT: padding,
            OverlayAnchor.CENTER_LEFT: viewport_height // 2,
            OverlayAnchor.CENTER: viewport_height // 2,
            OverlayAnchor.CENTER_RIGHT: viewport_height // 2,
            OverlayAnchor.BOTTOM_LEFT: viewport_height - padding,
            OverlayAnchor.BOTTOM_CENTER: viewport_height - padding,
            OverlayAnchor.BOTTOM_RIGHT: viewport_height - padding,
        }
        return (x_map.get(self, 0) + offset_x, y_map.get(self, 0) + offset_y)


# ── Color Tuple Type ──

ColorTuple = Tuple[int, int, int, int]


# ── Overlay Content ──


@dataclass(frozen=True)
class OverlayContent:
    """Content payload for a UI overlay."""

    text: str = ""
    font_size: int = 14
    color: ColorTuple = (255, 255, 255, 255)
    icon: Optional[str] = None
    data: Dict[str, object] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return not self.text and not self.icon


# ── Cursor Config ──


@dataclass(frozen=True)
class CursorConfig:
    """Default cursor configuration."""

    default_size: float = 16.0
    default_is_visible: bool = True
    default_is_active: bool = False


# ── Trail Config ──


@dataclass(frozen=True)
class TrailConfig:
    """Default cursor trail configuration."""

    max_length: int = 50
    fade_speed: float = 0.05
    min_opacity: float = 0.05

    @property
    def is_disabled(self) -> bool:
        return self.max_length <= 0 or self.fade_speed <= 0.0


# ── Overlay Config ──


@dataclass(frozen=True)
class OverlayConfig:
    """Default UI overlay configuration."""

    default_layer_order: int = 100
    viewport_padding: int = 20
    default_font_size: int = 14
    default_opacity: float = 1.0
    default_start_frame: int = 0
    default_end_frame: int = 0
    default_width: int = 0
    default_height: int = 0
    default_offset_x: int = 0
    default_offset_y: int = 0
    default_is_visible: bool = True
    default_is_persistent: bool = True

    @property
    def is_top_layer(self) -> bool:
        return self.default_layer_order >= 100


__all__ = [
    "CursorStyle",
    "CursorTrailPoint",
    "OverlayType",
    "OverlayAnchor",
    "ColorTuple",
    "OverlayContent",
    "CursorConfig",
    "TrailConfig",
    "OverlayConfig",
]
```

---

## File: modules/shared/src/compositor/taxonomy_compositor_visual_vo.py

```python
# PURPOSE: Visual value objects: ColorMode, Resolution

from dataclasses import dataclass
from enum import Enum
from typing import Tuple

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import ColorTuple, ColorMode


class BlendMode(Enum):
    """Photoshop blend modes."""

    NORMAL = "normal"
    DISSOLVE = "dissolve"
    DARKEN = "darken"
    MULTIPLY = "multiply"
    COLOR_BURN = "color_burn"
    LINEAR_BURN = "linear_burn"
    LIGHTEN = "lighten"
    SCREEN = "screen"
    COLOR_DODGE = "color_dodge"
    LINEAR_DODGE = "linear_dodge"
    OVERLAY = "overlay"
    SOFT_LIGHT = "soft_light"
    HARD_LIGHT = "hard_light"
    VIVID_LIGHT = "vivid_light"
    DIFFERENCE = "difference"
    EXCLUSION = "exclusion"
    HUE = "hue"
    SATURATION = "saturation"
    COLOR = "color"
    LUMINOSITY = "luminosity"

    @property
    def is_darken_mode(self) -> bool:
        return self in (
            BlendMode.DARKEN,
            BlendMode.MULTIPLY,
            BlendMode.COLOR_BURN,
            BlendMode.LINEAR_BURN,
        )

    @property
    def is_lighten_mode(self) -> bool:
        return self in (
            BlendMode.LIGHTEN,
            BlendMode.SCREEN,
            BlendMode.COLOR_DODGE,
            BlendMode.LINEAR_DODGE,
        )


@dataclass(frozen=True)
class BorderValue:
    """Border configuration for visual elements."""

    width: int = 0
    color: ColorTuple = (0, 0, 0, 255)
    style: str = "solid"

    @property
    def is_visible(self) -> bool:
        return self.width > 0 and self.color[3] > 0


@dataclass(frozen=True)
class ImageData:
    """Image data wrapper."""

    width: int
    height: int
    channels: int = 4
    color_mode: ColorMode = ColorMode.RGBA

    @property
    def pixel_count(self) -> int:
        return self.width * self.height


class RenderPass(Enum):
    """Render pass types."""

    BASE = "base"
    BLEND = "blend"
    CURSOR = "cursor"
    UI = "ui"
    FINAL = "final"


class ResolutionManager:
    """Utility for resolution conversions."""

    @staticmethod
    def scale_dimensions(width: int, height: int, factor: float) -> Tuple[int, int]:
        return (int(width * factor), int(height * factor))


@dataclass(frozen=True)
class MotionBlur:
    """Motion blur configuration."""

    enabled: bool = False
    samples: int = 8
    shutter_angle: float = 180.0


@dataclass(frozen=True)
class StaticOverlay:
    """Static UI overlay configuration."""

    enabled: bool = False
    opacity: float = 1.0
    position: str = "center"


@dataclass(frozen=True)
class UITheme:
    """UI theme configuration."""

    name: str = "dark"
    background: ColorTuple = (30, 30, 30, 255)
    foreground: ColorTuple = (240, 240, 240, 255)
    accent: ColorTuple = (0, 120, 215, 255)


class VisibilityStateValue(Enum):
    """Visibility states."""

    HIDDEN = "hidden"
    VISIBLE = "visible"
    TRANSITIONING = "transitioning"


class ZOrder(Enum):
    """Z-ordering for layers."""

    BACK = "back"
    MIDDLE = "middle"
    TOP = "top"
    TOPMOST = "topmost"


__all__ = [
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
]
```

---

## File: modules/shared/src/mcp/__init__.py

```python
"""
Module: shared.mcp

Purpose:
    Shared types for the MCP feature (surface API types, protocols).
"""

from .taxonomy_mcp_surface_vo import (
    ApiErrorCode,
    SortOrder,
    PaginationParams,
    PaginatedResponse,
    JobCreateRequest,
    JobResponse,
    WebSocketEventType,
    WebSocketMessage,
)

__all__ = [
    "ApiErrorCode",
    "SortOrder",
    "PaginationParams",
    "PaginatedResponse",
    "JobCreateRequest",
    "JobResponse",
    "WebSocketEventType",
    "WebSocketMessage",
]
```

---

## File: modules/shared/src/mcp/contract_mcp_protocol.py

```python
from __future__ import annotations

from abc import ABC, abstractmethod

# PURPOSE: Shared MCP contracts for tool, resource, and prompt surfaces



from modules.shared.src.mcp.taxonomy_mcp_vo import (
    MCPPromptContextVO,
    MCPResourceMetadataVO,
    MCPToolRequestVO,
    MCPToolResponseVO,
)


class MCPToolHandlerProtocol(ABC):
    async def handle(self, request: MCPToolRequestVO) -> MCPToolResponseVO: ...


class MCPResourceProviderProtocol(ABC):
    async def provide(self, metadata: MCPResourceMetadataVO) -> str: ...


class MCPPromptBuilderProtocol(ABC):
    async def build(self, context: MCPPromptContextVO) -> str: ...
```

---

## File: modules/shared/src/mcp/taxonomy_mcp_surface_vo.py

```python
# PURPOSE: Surface-related value objects

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


# ── API Error Code ──


class ApiErrorCode(Enum):
    """Standardized API error codes."""

    INVALID_REQUEST = "invalid_request"
    FILE_TOO_LARGE = "file_too_large"
    UNSUPPORTED_FORMAT = "unsupported_format"
    PSD_PARSE_FAILED = "psd_parse_failed"
    JOB_NOT_FOUND = "job_not_found"
    JOB_CANCELLED = "job_cancelled"
    RENDER_FAILED = "render_failed"
    INTERNAL_ERROR = "internal_error"
    RATE_LIMITED = "rate_limited"
    UNAUTHORIZED = "unauthorized"

    @property
    def http_status(self) -> int:
        status_map = {
            ApiErrorCode.INVALID_REQUEST: 400,
            ApiErrorCode.FILE_TOO_LARGE: 413,
            ApiErrorCode.UNSUPPORTED_FORMAT: 415,
            ApiErrorCode.PSD_PARSE_FAILED: 422,
            ApiErrorCode.JOB_NOT_FOUND: 404,
            ApiErrorCode.JOB_CANCELLED: 409,
            ApiErrorCode.RENDER_FAILED: 500,
            ApiErrorCode.INTERNAL_ERROR: 500,
            ApiErrorCode.RATE_LIMITED: 429,
            ApiErrorCode.UNAUTHORIZED: 401,
        }
        return status_map.get(self, 500)


# ── Sort Order ──


class SortOrder(Enum):
    """Sort order for list endpoints."""

    ASCENDING = "asc"
    DESCENDING = "desc"

    @property
    def is_descending(self) -> bool:
        return self == SortOrder.DESCENDING


# ── Pagination ──


@dataclass(frozen=True)
class PaginationParams:
    """Pagination parameters for list endpoints."""

    page: int = 1
    per_page: int = 20
    sort_by: str = "created_at"
    sort_order: SortOrder = SortOrder.DESCENDING

    def __post_init__(self):
        object.__setattr__(self, "page", max(1, self.page))
        object.__setattr__(self, "per_page", max(1, min(100, self.per_page)))

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.per_page

    @property
    def limit(self) -> int:
        return self.per_page


# ── Paginated Response ──


@dataclass(frozen=True)
class PaginatedResponse:
    """Paginated response wrapper."""

    items: List[Dict[str, object]]
    total: int
    page: int
    per_page: int

    @property
    def total_pages(self) -> int:
        return (
            (self.total + self.per_page - 1) // self.per_page
            if self.per_page > 0
            else 0
        )

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1


# ── Job Create Request ──


@dataclass(frozen=True)
class JobCreateRequest:
    """Request body for creating a new job."""

    filename: str
    file_size_bytes: int
    output_width: int = 1920
    output_height: int = 1080
    frame_rate: int = 30
    codec: str = "h264"
    quality: str = "high"
    temperament: str = "methodical"
    enable_camera: bool = True
    enable_cursor: bool = False
    enable_annotations: bool = False
    metadata: Optional[Dict[str, str]] = None

    def __post_init__(self):
        if not self.filename.endswith(".psd"):
            raise ValueError("File must be a PSD file")
        if self.output_width <= 0 or self.output_height <= 0:
            raise ValueError("Output dimensions must be positive")


# ── Job Response ──


@dataclass(frozen=True)
class JobResponse:
    """Response body for a single job."""

    job_id: str
    status: str
    stage: str
    progress: float
    filename: str
    created_at: str
    output_url: Optional[str] = None
    error_message: Optional[str] = None
    metrics: Optional[Dict[str, object]] = None

    @property
    def is_complete(self) -> bool:
        return self.status == "complete"

    @property
    def is_downloadable(self) -> bool:
        return self.is_complete and self.output_url is not None


# ── WebSocket Event Type ──


class WebSocketEventType(Enum):
    """Types of WebSocket events for job progress."""

    JOB_STARTED = "job_started"
    PROGRESS = "progress"
    PHASE_CHANGE = "phase_change"
    JOB_COMPLETED = "job_completed"
    JOB_FAILED = "job_failed"
    JOB_CANCELLED = "job_cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in (
            WebSocketEventType.JOB_COMPLETED,
            WebSocketEventType.JOB_FAILED,
            WebSocketEventType.JOB_CANCELLED,
        )


# ── WebSocket Message ──


@dataclass(frozen=True)
class WebSocketMessage:
    """WebSocket message for real-time job progress."""

    event_type: WebSocketEventType
    job_id: str
    timestamp: str
    data: Dict[str, object] = field(default_factory=dict)

    @property
    def event(self) -> str:
        return self.event_type.value

    def to_json(self) -> Dict[str, object]:
        return {
            "event": self.event,
            "job_id": self.job_id,
            "timestamp": self.timestamp,
            "data": self.data,
        }

    @staticmethod
    def progress(
        job_id: str, stage: str, progress: float, frame: int, total: int
    ) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.PROGRESS,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"stage": stage, "progress": progress, "frame": frame, "total": total},
        )

    @staticmethod
    def phase_change(job_id: str, old_stage: str, new_stage: str) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.PHASE_CHANGE,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"from": old_stage, "to": new_stage},
        )

    @staticmethod
    def completed(
        job_id: str, output_url: str, duration_seconds: float
    ) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.JOB_COMPLETED,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"output_url": output_url, "duration_seconds": duration_seconds},
        )

    @staticmethod
    def failed(job_id: str, error: str) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.JOB_FAILED,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"error": error},
        )


__all__ = [
    "ApiErrorCode",
    "SortOrder",
    "PaginationParams",
    "PaginatedResponse",
    "JobCreateRequest",
    "JobResponse",
    "WebSocketEventType",
    "WebSocketMessage",
]
```

---

## File: modules/shared/src/mcp/taxonomy_mcp_vo.py

```python
# PURPOSE: MCP-facing value objects shared across modules/mcp

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MCPToolRequestVO:
    tool_name: str
    arguments: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class MCPToolResponseVO:
    tool_name: str
    content: dict[str, object] = field(default_factory=dict)
    is_error: bool = False
    error_message: str = ""


@dataclass(frozen=True)
class MCPResourceMetadataVO:
    uri: str
    name: str
    description: str = ""


@dataclass(frozen=True)
class MCPPromptContextVO:
    prompt_name: str
    arguments: dict[str, object] = field(default_factory=dict)
```

---

## File: modules/shared/src/rendering/__init__.py

```python
"""
Module: shared.rendering

Purpose:
    Shared types for the rendering feature (events, errors, config, protocols).
"""

from .taxonomy_rendering_event import (
    EncodingStartedEvent,
    EncodingProgressEvent,
    EncodingCompletedEvent,
    EncodingFailedEvent,
)
from .taxonomy_rendering_error import (
    RenderErrorCategory,
    EncodingFailedError,
    FFmpegNotFoundError,
    InvalidCodecError,
    OutputWriteFailedError,
    ResourceExhaustedError,
)
from .taxonomy_rendering_config_vo import (
    VideoOutputConfig,
)
from .taxonomy_rendering_constant import *
from .contract_rendering_protocol import *
from .contract_renderer_port import *
from .contract_media_adapter_port import *
from .contract_rendering_adapter_ports import *
from .contract_deterministic_bound_protocol import *

__all__ = [
    # Events
    "EncodingStartedEvent",
    "EncodingProgressEvent",
    "EncodingCompletedEvent",
    "EncodingFailedEvent",
    # Errors
    "RenderErrorCategory",
    "EncodingFailedError",
    "FFmpegNotFoundError",
    "InvalidCodecError",
    "OutputWriteFailedError",
    "ResourceExhaustedError",
    # Config VOs
    "VideoOutputConfig",
]
```

---

## File: modules/shared/src/rendering/contract_deterministic_bound_protocol.py

```python
from __future__ import annotations

from abc import ABC, abstractmethod

# PURPOSE: Protocol for deterministic bound constraints



from ..common.taxonomy_common_vo import RenderLoopConfig


class DeterministicBoundGuard(ABC):
    @abstractmethod
    def check(self, config: RenderLoopConfig) -> ToggleVO: ...

    @abstractmethod
    def enforce(self, config: RenderLoopConfig) -> None: ...
```

---

## File: modules/shared/src/rendering/contract_media_adapter_port.py

```python
from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import FilePath
# PURPOSE: Adapter protocol for media output operations




class MediaAdapterProtocol(ABC):
    """Protocol for generating playable media from frames."""

    @abstractmethod
    def compile_video(
        self, frame_directory: FilePath, output_path: FilePath, fps: ScalarVO
    ) -> ToggleVO: ...
    @abstractmethod
    def extract_frames(self, video_path: FilePath, output_directory: FilePath) -> ScalarVO: ...
```

---

## File: modules/shared/src/rendering/contract_renderer_port.py

```python
# PURPOSE: Outbound port for single-frame rendering


from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ResultBox, Resolution, ScalarVO


class RendererPort(ABC):
    """Outbound port: renders a single frame to pixel data."""

    @abstractmethod
    def render_frame(self, frame_index: ScalarVO, resolution: Resolution) -> ResultBox:
        """Render a single frame at the specified resolution."""
        ...
```

---

## File: modules/shared/src/rendering/contract_rendering_adapter_ports.py

```python
from abc import ABC, abstractmethod
# PURPOSE: Rendering-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    ToggleVO,
    FilePath,
    ImageBufferVO,
    CountVO,
    LayerCollectionVO,
    ScalarVO,
    ShapeTupleVO,
    ArrayBufferVO,
)


class ImageLibraryPort(ABC):
    @abstractmethod
    def create_image(
        self, width: ScalarVO, height: ScalarVO, mode: str
    ) -> ImageBufferVO: ...
    @abstractmethod
    def open_image(self, path: FilePath) -> ImageBufferVO: ...
    @abstractmethod
    def composite(
        self, base: ImageBufferVO, overlay: ImageBufferVO, x: ScalarVO, y: ScalarVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def resize(
        self, image: ImageBufferVO, width: ScalarVO, height: ScalarVO
    ) -> ImageBufferVO: ...
    @abstractmethod
    def save(self, image: ImageBufferVO, path: FilePath) -> ToggleVO: ...


class ArrayMathPort(ABC):
    @abstractmethod
    def zeros(self, shape: ShapeTupleVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    @abstractmethod
    def array(self, data: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...
    @abstractmethod
    def concatenate(
        self, arrays: LayerCollectionVO, axis: CountVO
    ) -> ArrayBufferVO: ...
    @abstractmethod
    def reshape(self, array: ArrayBufferVO, shape: ShapeTupleVO) -> ArrayBufferVO: ...
    @abstractmethod
    def asarray(self, array: ArrayBufferVO, dtype: ScalarVO) -> ArrayBufferVO: ...


class ExrExportPort(ABC):
    @abstractmethod
    def export_exr(self, image: ImageBufferVO, path: FilePath) -> ToggleVO: ...


class GpuRendererPort(ABC):
    @abstractmethod
    def to_gpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def to_cpu(self, array: ArrayBufferVO) -> ArrayBufferVO: ...
    @abstractmethod
    def composite_gpu(self, layers: LayerCollectionVO) -> ImageBufferVO: ...
```

---

## File: modules/shared/src/rendering/contract_rendering_protocol.py

```python
# PURPOSE: Inbound protocol for rendering orchestrator


from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ResultBox, Resolution, ScalarVO


class RendererProtocol(ABC):
    """Inbound protocol: orchestrates multi-frame rendering operations."""

    @abstractmethod
    def render_sequence(
        self,
        start_frame: int,
        end_frame: int,
        resolution: Resolution,
    ) -> ResultBox:
        """Render a sequence of frames."""
        ...

    @abstractmethod
    def cancel_render(self) -> ResultBox:
        """Abort the current rendering operation."""
        ...

    @abstractmethod
    def get_render_progress(self) -> ScalarVO:
        """Return current render progress as 0.0 to 1.0."""
        ...
```

---

## File: modules/shared/src/rendering/taxonomy_rendering_config_vo.py

```python
# PURPOSE: Rendering configuration value objects

from dataclasses import dataclass

from .taxonomy_rendering_constant import (
    VIDEO_CODEC_H264,
    VIDEO_CODEC_H265,
    PIXEL_FORMAT_YUV420P,
    QUALITY_PRESET_HIGH,
)


# ── Video Output Config ──


@dataclass(frozen=True)
class VideoOutputConfig:
    """Complete video encoding configuration."""

    width: int = 1920
    height: int = 1080
    frame_rate: int = 30
    codec: str = VIDEO_CODEC_H264
    quality: int = QUALITY_PRESET_HIGH
    pixel_format: str = PIXEL_FORMAT_YUV420P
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
        return self.quality

    def to_ffmpeg_args(self) -> list[str]:
        return [
            "-c:v",
            self.codec,
            "-crf",
            str(self.crf_value),
            "-pix_fmt",
            self.pixel_format,
            "-r",
            str(self.frame_rate),
            "-s",
            f"{self.width}x{self.height}",
        ]


__all__ = [
    "VideoOutputConfig",
]
```

---

## File: modules/shared/src/rendering/taxonomy_rendering_constant.py

```python
# PURPOSE: Rendering configuration constants (codec, pixel format, quality)

# ── Video Codec ──
VIDEO_CODEC_H264 = "libx264"
VIDEO_CODEC_H265 = "libx265"
VIDEO_CODEC_VP9 = "libvpx-vp9"
VIDEO_CODEC_AV1 = "libaom-av1"

# ── Pixel Format ──
PIXEL_FORMAT_YUV420P = "yuv420p"
PIXEL_FORMAT_YUV422P = "yuv422p"
PIXEL_FORMAT_YUV444P = "yuv444p"
PIXEL_FORMAT_RGB24 = "rgb24"
PIXEL_FORMAT_RGBA = "rgba"

# ── Quality Preset (CRF numeric bounds) ──
QUALITY_PRESET_LOSSLESS = 0
QUALITY_PRESET_HIGH = 18
QUALITY_PRESET_MEDIUM = 23
QUALITY_PRESET_LOW = 28


__all__ = [
    "VIDEO_CODEC_H264",
    "VIDEO_CODEC_H265",
    "VIDEO_CODEC_VP9",
    "VIDEO_CODEC_AV1",
    "PIXEL_FORMAT_YUV420P",
    "PIXEL_FORMAT_YUV422P",
    "PIXEL_FORMAT_YUV444P",
    "PIXEL_FORMAT_RGB24",
    "PIXEL_FORMAT_RGBA",
    "QUALITY_PRESET_LOSSLESS",
    "QUALITY_PRESET_HIGH",
    "QUALITY_PRESET_MEDIUM",
    "QUALITY_PRESET_LOW",
]
```

---

## File: modules/shared/src/rendering/taxonomy_rendering_error.py

```python
# PURPOSE: Rendering error types

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Optional

# Cross-domain imports
from ..common.taxonomy_base_event import (
    Codec,
    ErrorCategory,
    ErrorContext,
    ErrorMessage,
    FFmpegStderr,
    JobId,
    OutputPath,
    ResourceType,
)
from ..common.taxonomy_common_vo import Uuid
from ..common.taxonomy_base_error import RecoverableError, FatalError


# ── Render Error Category ──


class RenderErrorCategory(StrEnum):
    """Rendering error category constants."""

    ENCODING_FAILED = "render.encoding_failed"
    FFMPEG_NOT_FOUND = "render.ffmpeg_not_found"
    INVALID_CODEC = "render.invalid_codec"
    OUTPUT_WRITE_FAILED = "render.output_write_failed"
    FRAME_BUFFER_OVERFLOW = "render.frame_buffer_overflow"
    RESOURCE_EXHAUSTED = "render.resource_exhausted"


# ── Encoding Failed Error ──


@dataclass(frozen=True)
class EncodingFailedError(RecoverableError):
    """FFmpeg encoding failed during rendering."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    ffmpeg_stderr: Optional[FFmpegStderr] = None

    @staticmethod
    def create(
        job_id: JobId, ffmpeg_stderr: Optional[str] = None
    ) -> "EncodingFailedError":
        return EncodingFailedError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.ENCODING_FAILED),
            message=ErrorMessage(f"Video encoding failed for job {job_id.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "ffmpeg_stderr": ffmpeg_stderr,
                }
            ),
            job_id=job_id,
            ffmpeg_stderr=FFmpegStderr(ffmpeg_stderr) if ffmpeg_stderr else None,
        )


# ── FFmpeg Not Found Error ──


@dataclass(frozen=True)
class FFmpegNotFoundError(FatalError):
    """FFmpeg binary not found in system PATH."""

    @staticmethod
    def create() -> "FFmpegNotFoundError":
        return FFmpegNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.FFMPEG_NOT_FOUND),
            message=ErrorMessage(
                "FFmpeg binary not found. Please install FFmpeg and ensure it's in PATH."
            ),
            context=ErrorContext(
                data={"hint": "apt install ffmpeg or download from https://ffmpeg.org"}
            ),
        )


# ── Invalid Codec Error ──


@dataclass(frozen=True)
class InvalidCodecError(FatalError):
    """Specified codec is not supported by FFmpeg."""

    requested_codec: Codec = field(default_factory=lambda: Codec(""))

    @staticmethod
    def create(requested_codec: Codec) -> "InvalidCodecError":
        return InvalidCodecError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.INVALID_CODEC),
            message=ErrorMessage(f"Unsupported codec: {requested_codec.value}"),
            context=ErrorContext(
                data={
                    "requested_codec": requested_codec.value,
                    "supported": ["libx264", "libx265", "libvpx-vp9"],
                }
            ),
            requested_codec=requested_codec,
        )


# ── Output Write Failed Error ──


@dataclass(frozen=True)
class OutputWriteFailedError(FatalError):
    """Failed to write output video file."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    output_path: OutputPath = field(default_factory=lambda: OutputPath(""))

    @staticmethod
    def create(
        job_id: JobId, output_path: OutputPath, original_error: str
    ) -> "OutputWriteFailedError":
        return OutputWriteFailedError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.OUTPUT_WRITE_FAILED),
            message=ErrorMessage(f"Failed to write output to {output_path.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "output_path": output_path.value,
                    "original_error": original_error,
                }
            ),
            job_id=job_id,
            output_path=output_path,
        )


# ── Resource Exhausted Error ──


@dataclass(frozen=True)
class ResourceExhaustedError(RecoverableError):
    """System resources (memory/disk) exhausted during rendering."""

    resource_type: ResourceType = field(default_factory=lambda: ResourceType(""))
    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(
        job_id: JobId, resource_type: ResourceType, available: float, required: float
    ) -> "ResourceExhaustedError":
        return ResourceExhaustedError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.RESOURCE_EXHAUSTED),
            message=ErrorMessage(
                f"{resource_type.value} exhausted: available={available:.0f}, required={required:.0f}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "resource_type": resource_type.value,
                    "available": available,
                    "required": required,
                }
            ),
            job_id=job_id,
            resource_type=resource_type,
        )


__all__ = [
    "RenderErrorCategory",
    "EncodingFailedError",
    "FFmpegNotFoundError",
    "InvalidCodecError",
    "OutputWriteFailedError",
    "ResourceExhaustedError",
]
```

---

## File: modules/shared/src/rendering/taxonomy_rendering_event.py

```python
# PURPOSE: Rendering domain events: encoding progress

from dataclasses import dataclass, field
from typing import Dict, Optional

# Cross-domain imports
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    RenderingEventName,
    JobId,
    ErrorCode,
    ErrorMessage,
    FFmpegStderr,
    Dimensions2D,
    Codec,
    QualityPresetName,
    Fps,
    FrameCount,
    FrameNumber,
    ProgressPercent,
    OutputPath,
    FileSize,
    DurationSeconds,
)
from ..common.taxonomy_common_vo import Timestamp


# ── Encoding Started Event ──


@dataclass(frozen=True)
class EncodingStartedEvent:
    """Public event: Video encoding started."""

    job_id: JobId
    codec: Codec
    quality: QualityPresetName
    dimensions: Dimensions2D
    frame_rate: Fps
    total_frames: FrameCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_STARTED,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "codec": self.codec.value,
                "quality": self.quality.value,
                "dimensions": {"w": self.dimensions.width, "h": self.dimensions.height},
                "frame_rate": self.frame_rate.value,
                "total_frames": self.total_frames.count,
            },
            job_id=self.job_id.value,
        )


# ── Encoding Progress Event ──


@dataclass(frozen=True)
class EncodingProgressEvent:
    """Public event: Video encoding progress update."""

    job_id: JobId
    frames_encoded: FrameNumber
    total_frames: FrameCount
    progress: ProgressPercent
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_PROGRESS,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "encoded": self.frames_encoded.frame,
                "total": self.total_frames.count,
                "progress": self.progress.value,
            },
            job_id=self.job_id.value,
        )


# ── Encoding Completed Event ──


@dataclass(frozen=True)
class EncodingCompletedEvent:
    """Public event: Video encoding completed successfully."""

    job_id: JobId
    output_path: OutputPath
    file_size: FileSize
    duration: DurationSeconds
    codec: Codec
    total_frames: FrameCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_COMPLETED,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "output_path": self.output_path.value,
                "file_size": self.file_size.value,
                "duration_seconds": self.duration.value,
                "codec": self.codec.value,
                "frames": self.total_frames.count,
            },
            job_id=self.job_id.value,
        )


# ── Encoding Failed Event ──


@dataclass(frozen=True)
class EncodingFailedEvent:
    """Public event: Video encoding failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    ffmpeg_stderr: Optional[FFmpegStderr] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, object] = {
            "job_id": self.job_id.value,
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
        }
        if self.ffmpeg_stderr:
            data["ffmpeg_stderr"] = self.ffmpeg_stderr.value
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_FAILED,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=self.job_id.value,
        )


__all__ = [
    "EncodingStartedEvent",
    "EncodingProgressEvent",
    "EncodingCompletedEvent",
    "EncodingFailedEvent",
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
from .taxonomy_scripting_document_vo import (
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
    WorldId,
)
from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_document_error import (
    PSDParseErrorCategory,
    PSDFileNotFoundError,
    PSDFileTooLargeError,
    UnsupportedFormatError,
    PSDParseFailedError,
    LayerExtractionFailedError,
    PSDParseTimeoutError,
)
from .taxonomy_scripting_asset_vo import (
    AssetValidationResult,
    AssetMetadata,
    AssetContext,
)
from .taxonomy_scripting_config_vo import (
    LayerFilterMode,
    PSDParseConfig,
    RenderConfig,
)
from .contract_layer_classifier_protocol import LayerClassifierProtocol
from .contract_scripting_protocol import ScriptingAgent
from .contract_scripting_aggregate import ScriptingAggregate
from .contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from .contract_narrative_resolver_protocol import NarrativeResolverProtocol
from .contract_timeline_builder_protocol import TimelineBuilderProtocol
from .contract_agent_asset_manager_protocol import AssetManager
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
    # Narrative VOs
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
    # Temperament VOs
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
    # Events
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
    # Document VOs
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
    # Document Entity
    "DocumentEntity",
    # Document Errors
    "PSDParseErrorCategory",
    "PSDFileNotFoundError",
    "PSDFileTooLargeError",
    "UnsupportedFormatError",
    "PSDParseFailedError",
    "LayerExtractionFailedError",
    "PSDParseTimeoutError",
    # Asset VOs
    "AssetValidationResult",
    "AssetMetadata",
    "AssetContext",
    # Config VOs
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderConfig",
    # Protocols
    "LayerClassifierProtocol",
    "ScriptingAgent",
    "ScriptingAggregate",
    "LayerAnalyzerProtocol",
    "NarrativeResolverProtocol",
    "TimelineBuilderProtocol",
    "AssetManager",
    # Shared VOs
    "Bounds",
    "Layer",
    "Document",
    "TimelineAction",
    "Timeline",
    # Analysis VOs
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
from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import VisualLayer, ScalarVO, LayerCollectionVO
# PURPOSE: Protocol for classifying PSD layers



from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ClassifiedLayer


class LayerClassifierProtocol(ABC):
    """Protocol for classifying layers."""

    @abstractmethod
    def classify(self, document: DocumentEntity) -> LayerCollectionVO: ...
```

---

## File: modules/shared/src/scripting/contract_narrative_resolver_protocol.py

```python
from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import VisualLayer, LayerCollectionVO
# PURPOSE: Protocol for resolving narrative from classified layers



from .taxonomy_scripting_analysis_vo import ClassifiedLayer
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

from ..common.taxonomy_common_vo import VisualLayer, ScalarVO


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

from dataclasses import dataclass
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

## File: modules/shared/src/system/__init__.py

```python
"""
Module: shared.system

Purpose:
    Shared types for the system feature (events, config, job management, protocols).
"""

from .taxonomy_system_event import (
    PhaseChangedEvent,
    FrameCompletedEvent,
    ProgressUpdatedEvent,
    ETAUpdatedEvent,
)
from .taxonomy_system_config_vo import (
    SystemConfig,
    PipelineStage,
    JobStatus,
    JobMetadata,
    PipelineMetrics,
    JobManifest,
)
from .taxonomy_system_constant import *
from .taxonomy_system_jobs_error import (
    JobErrorCategory,
    JobNotFoundError,
    JobCancelledError,
    InvalidJobStateError,
    DuplicateJobError,
    JobQueueFullError,
)
from .contract_system_protocol import *
from .contract_system_adapter_ports import *
from .contract_io_adapter_port import *
from .contract_telemetry_adapter_port import *

__all__ = [
    # Events
    "PhaseChangedEvent",
    "FrameCompletedEvent",
    "ProgressUpdatedEvent",
    "ETAUpdatedEvent",
    # Config VOs
    "SystemConfig",
    "PipelineStage",
    "JobStatus",
    "JobMetadata",
    "PipelineMetrics",
    "JobManifest",
    # Jobs Errors
    "JobErrorCategory",
    "JobNotFoundError",
    "JobCancelledError",
    "InvalidJobStateError",
    "DuplicateJobError",
    "JobQueueFullError",
]
```

---

## File: modules/shared/src/system/contract_io_adapter_port.py

```python
from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import FilePath, ByteSize
# PURPOSE: Adapter protocol for IO operations (read/write/exists)




class IOAdapterProtocol(ABC):
    """Protocol for reading and writing payload data."""

    @abstractmethod
    def read_bytes(self, path: FilePath) -> ByteSize: ...
    @abstractmethod
    def write_bytes(self, path: FilePath, data: ByteSize) -> None: ...
    @abstractmethod
    def path_exists(self, path: FilePath) -> ToggleVO: ...
```

---

## File: modules/shared/src/system/contract_system_adapter_ports.py

```python
from abc import ABC, abstractmethod
# PURPOSE: System-specific infrastructure adapter ports



from ..common.taxonomy_common_vo import (
    AssetIdVO,
    ToggleVO,
    ImageBufferVO,
    CountVO,
    ScalarVO,
)


class CachePort(ABC):
    @abstractmethod
    def get(self, key: AssetIdVO) -> ImageBufferVO: ...
    @abstractmethod
    def set(
        self, key: AssetIdVO, value: ImageBufferVO, ttl: CountVO
    ) -> ToggleVO: ...
    @abstractmethod
    def delete(self, key: AssetIdVO) -> ToggleVO: ...


class SystemMonitorPort(ABC):
    @abstractmethod
    def get_cpu_percent(self) -> ScalarVO: ...
    @abstractmethod
    def get_memory_usage(self) -> ScalarVO: ...
    @abstractmethod
    def get_gpu_usage(self) -> ScalarVO: ...
```

---

## File: modules/shared/src/system/contract_system_protocol.py

```python
# PURPOSE: Agent-level protocol for system orchestrator


from abc import ABC, abstractmethod
from pathlib import Path

from ..common.taxonomy_common_vo import ResultBox, ScalarVO, FilePath, ResourceType


class SystemGovernor(ABC):
    """
    Role: The Resource Manager
    Responsibility: Handles file I/O, memory management, resource
    allocation, and cross-system coordination (document loading, saving).
    """

    @abstractmethod
    def load_document(self, path: Path) -> ResultBox:
        """Load a document from the filesystem."""
        ...

    @abstractmethod
    def save_document(self, path: Path) -> ResultBox:
        """Persist the current document to the filesystem."""
        ...

    @abstractmethod
    def allocate_resource(self, resource_type: ResourceType, amount: ScalarVO) -> ResultBox:
        """Request allocation of a system resource."""
        ...

    @abstractmethod
    def release_resource(self, resource_id: ScalarVO) -> ResultBox:
        """Release a previously allocated resource."""
        ...

    @abstractmethod
    def get_system_health(self) -> SystemHealthVO:
        """Return current system health metrics (memory, CPU, etc.)."""
        ...
```

---

## File: modules/shared/src/system/contract_telemetry_adapter_port.py

```python
# PURPOSE: Port for telemetry and monitoring adapter operations

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO


class TelemetryAdapterProtocol(ABC):
    """Outbound port for telemetry and monitoring operations."""

    @abstractmethod
    def log_event(self, event_name: ScalarVO, payload: EventPayload) -> None: ...

    @abstractmethod
    def record_metric(self, metric_name: ScalarVO, value: ScalarVO) -> None: ...
```

---

## File: modules/shared/src/system/taxonomy_system_config_vo.py

```python
# PURPOSE: System-level configuration and manifest value objects

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from .taxonomy_system_constant import (
    JOB_PRIORITY_LOW,
)


# ── System Config ──


@dataclass(frozen=True)
class SystemConfig:
    """Complete system configuration combining all sub-configs."""

    video: object = None  # VideoOutputConfig — lazy to avoid circular
    parsing: object = None  # PSDParseConfig
    rendering: object = None  # RenderConfig
    custom_metadata: Dict[str, str] = field(default_factory=dict)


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

    def to_dict(self) -> Dict[str, object]:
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
    "SystemConfig",
    "PipelineStage",
    "JobPriority",
    "JobStatus",
    "JobMetadata",
    "PipelineMetrics",
    "JobManifest",
]
```

---

## File: modules/shared/src/system/taxonomy_system_constant.py

```python
# PURPOSE: System configuration constants (job priority)

# ── Job Priority (numeric bounds) ──
JOB_PRIORITY_LOW = 0
JOB_PRIORITY_NORMAL = 1
JOB_PRIORITY_HIGH = 2
JOB_PRIORITY_CRITICAL = 3


__all__ = [
    "JOB_PRIORITY_LOW",
    "JOB_PRIORITY_NORMAL",
    "JOB_PRIORITY_HIGH",
    "JOB_PRIORITY_CRITICAL",
]
```

---

## File: modules/shared/src/system/taxonomy_system_event.py

```python
# PURPOSE: System domain events: health, lifecycle, progress

from dataclasses import dataclass, field

from ..common.taxonomy_common_vo import Timestamp
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    ProgressEventName,
    JobId,
    DurationMs,
    PhaseName,
    FrameNumber,
    FrameCount,
    ProgressPercent,
    EtaSeconds,
    Fps,
    RemainingFrames,
)


@dataclass(frozen=True)
class PhaseChangedEvent:
    """Public event: Pipeline phase transition."""

    job_id: JobId
    from_phase: PhaseName
    to_phase: PhaseName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.PHASE_CHANGED,
            category=EventCategory.PROGRESS,
            source=EventSource.AGENT,
            data={
                "job_id": self.job_id.value,
                "from_phase": self.from_phase.value,
                "to_phase": self.to_phase.value,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class FrameCompletedEvent:
    """Public event: Single frame rendered and saved."""

    job_id: JobId
    frame_number: FrameNumber
    total_frames: FrameCount
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.FRAME_COMPLETED,
            category=EventCategory.PROGRESS,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "frame": self.frame_number.frame,
                "total": self.total_frames.count,
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )

    @property
    def progress_percent(self) -> float:
        if self.total_frames.count == 0:
            return 100.0
        return (self.frame_number.frame / self.total_frames.count) * 100.0


@dataclass(frozen=True)
class ProgressUpdatedEvent:
    """Public event: Overall job progress update."""

    job_id: JobId
    phase: PhaseName
    progress: ProgressPercent
    current_frame: FrameNumber
    total_frames: FrameCount
    eta: EtaSeconds
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.PROGRESS_UPDATED,
            category=EventCategory.PROGRESS,
            source=EventSource.AGENT,
            data={
                "job_id": self.job_id.value,
                "phase": self.phase.value,
                "progress": self.progress.value,
                "frame": self.current_frame.frame,
                "total": self.total_frames.count,
                "eta": self.eta.value,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class ETAUpdatedEvent:
    """Public event: Estimated time remaining update."""

    job_id: JobId
    eta: EtaSeconds
    fps: Fps
    remaining: RemainingFrames
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.ETA_UPDATED,
            category=EventCategory.PROGRESS,
            source=EventSource.AGENT,
            data={
                "job_id": self.job_id.value,
                "eta_seconds": self.eta.value,
                "fps": self.fps.value,
                "remaining": self.remaining.value,
            },
            job_id=self.job_id.value,
        )


__all__ = [
    "PhaseChangedEvent",
    "FrameCompletedEvent",
    "ProgressUpdatedEvent",
    "ETAUpdatedEvent",
]
```

---

## File: modules/shared/src/system/taxonomy_system_jobs_error.py

```python
# PURPOSE: Job-related error types

from dataclasses import dataclass, field
from enum import StrEnum

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import Uuid
from ..common.taxonomy_base_event import (
    ErrorCategory,
    ErrorContext,
    ErrorMessage,
    Filename,
    JobId,
    JobState,
    QueueSize,
    ReasonValue,
)
from ..common.taxonomy_base_error import RecoverableError, FatalError


# ── Job Error Category ──


class JobErrorCategory(StrEnum):
    """Job lifecycle error category constants."""

    JOB_NOT_FOUND = "job.not_found"
    JOB_CANCELLED = "job.cancelled"
    INVALID_STATE = "job.invalid_state"
    DUPLICATE_JOB = "job.duplicate"
    QUEUE_FULL = "job.queue_full"


# ── Job Not Found Error ──


@dataclass(frozen=True)
class JobNotFoundError(FatalError):
    """Requested job does not exist."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId) -> "JobNotFoundError":
        return JobNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.JOB_NOT_FOUND),
            message=ErrorMessage(f"Job not found: {job_id.value}"),
            context=ErrorContext(data={"job_id": job_id.value}),
            job_id=job_id,
        )


# ── Job Cancelled Error ──


@dataclass(frozen=True)
class JobCancelledError(FatalError):
    """Job was cancelled and cannot be resumed."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    reason: ReasonValue = field(default_factory=lambda: ReasonValue(""))

    @staticmethod
    def create(job_id: JobId, reason: ReasonValue) -> "JobCancelledError":
        return JobCancelledError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.JOB_CANCELLED),
            message=ErrorMessage(f"Job cancelled: {job_id.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
            reason=reason,
        )


# ── Invalid State Error ──


@dataclass(frozen=True)
class InvalidJobStateError(RecoverableError):
    """Job is in an invalid state for the requested operation."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    current_state: JobState = field(default_factory=lambda: JobState(""))
    expected_state: JobState = field(default_factory=lambda: JobState(""))

    @staticmethod
    def create(
        job_id: JobId, current_state: JobState, expected_state: JobState
    ) -> "InvalidJobStateError":
        return InvalidJobStateError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.INVALID_STATE),
            message=ErrorMessage(
                f"Job {job_id.value} is in state '{current_state.value}', expected '{expected_state.value}'"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "current_state": current_state.value,
                    "expected_state": expected_state.value,
                }
            ),
            job_id=job_id,
            current_state=current_state,
            expected_state=expected_state,
        )


# ── Duplicate Job Error ──


@dataclass(frozen=True)
class DuplicateJobError(FatalError):
    """Job with same filename already exists."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    filename: Filename = field(default_factory=lambda: Filename(""))

    @staticmethod
    def create(job_id: JobId, filename: Filename) -> "DuplicateJobError":
        return DuplicateJobError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.DUPLICATE_JOB),
            message=ErrorMessage(f"Duplicate job for file: {filename.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "filename": filename.value,
                    "existing_job_id": job_id.value,
                }
            ),
            job_id=job_id,
            filename=filename,
        )


# ── Queue Full Error ──


@dataclass(frozen=True)
class JobQueueFullError(RecoverableError):
    """Job queue is full, cannot accept new jobs."""

    current_queue_size: QueueSize = field(default_factory=lambda: QueueSize(0))
    max_queue_size: QueueSize = field(default_factory=lambda: QueueSize(0))

    @staticmethod
    def create(current_queue_size: QueueSize, max_queue_size: QueueSize) -> "JobQueueFullError":
        return JobQueueFullError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.QUEUE_FULL),
            message=ErrorMessage(
                f"Job queue full: {current_queue_size.value}/{max_queue_size.value}"
            ),
            context=ErrorContext(
                data={
                    "current_queue_size": current_queue_size.value,
                    "max_queue_size": max_queue_size.value,
                }
            ),
            current_queue_size=current_queue_size,
            max_queue_size=max_queue_size,
        )


__all__ = [
    "JobErrorCategory",
    "JobNotFoundError",
    "JobCancelledError",
    "InvalidJobStateError",
    "DuplicateJobError",
    "JobQueueFullError",
]
```

---
