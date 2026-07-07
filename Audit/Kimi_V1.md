
Based on my thorough analysis of the codebase, here is the **AES compliance audit and remediation plan** for the **scripting feature**. The goal is to make the scripting module fully compliant with all AES architecture rules.

---

## Current State: Two Parallel Implementations

The codebase has **two versions** of the scripting module:

| Location                                             | Status                                               | AES Compliance                                    |
| ---------------------------------------------------- | ---------------------------------------------------- | ------------------------------------------------- |
| `.worktrees/feat/scripting/modules/scripting/src/` | ✅**Proper AES files** (GREEN implementations) | Mostly compliant                                  |
| `modules/scripting/src/` (root)                    | ❌**Legacy pipeline files**                    | Violates AES101, AES201, has undefined references |
| `src/` (workspace root)                            | ❌**Orphaned contracts/taxonomy**              | Duplicates, violates layer boundaries             |

---

## Critical Issues Found

### 1. **Legacy Pipeline Files Must Be Deleted** (Highest Priority)

The 4 legacy files in `modules/scripting/src/` violate AES rules:

| File                                   | Violations                                                                                                                        |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `capabilities_layer_pipeline.py`     | References undefined`LayerEntity`                                                                                               |
| `capabilities_narrative_pipeline.py` | References undefined`CameraEntity`, `LayerEntity`, `TimelineEntity`, `ViewportEntity`, `WorldEntity`, `PsdReaderPort` |
| `capabilities_output_pipeline.py`    | References undefined`LayerEntity`, `TimelineEntity`                                                                           |
| `capabilities_timeline_pipeline.py`  | References undefined`LayerEntity`, `TimelineEntity`, `AnimatorProtocol`, `CompositorProtocol`                             |

**Action:** Delete these 4 files. They are superseded by the proper `_checker` files.

```bash
rm modules/scripting/src/capabilities_layer_pipeline.py
rm modules/scripting/src/capabilities_narrative_pipeline.py
rm modules/scripting/src/capabilities_output_pipeline.py
rm modules/scripting/src/capabilities_timeline_pipeline.py
```

### 2. **Orphaned Files in `src/` (Workspace Root)**

The `src/` directory contains duplicate/legacy contracts and taxonomy that shadow the proper shared module:

| File in`src/`                            | Conflict With                                  | Action                                  |
| ------------------------------------------ | ---------------------------------------------- | --------------------------------------- |
| `src/capabilities_layer_pipeline.py`     | Proper checker in worktree                     | **Delete**                        |
| `src/capabilities_narrative_pipeline.py` | Proper checker in worktree                     | **Delete**                        |
| `src/capabilities_output_pipeline.py`    | Proper checker in worktree                     | **Delete**                        |
| `src/capabilities_timeline_pipeline.py`  | Proper checker in worktree                     | **Delete**                        |
| `src/contract_*.py` (multiple)           | `modules/shared/src/scripting/contract_*.py` | **Delete** — use shared versions |
| `src/taxonomy_*.py` (multiple)           | `modules/shared/src/scripting/taxonomy_*.py` | **Delete** — use shared versions |

### 3. **Contract Signatures Using Primitives (AES102 Violations)**

Two contract files use `Any` and `str` in method signatures:

**`contract_psd_reader_port.py`:**

```python
# BEFORE (violates AES102):
def get_layers(self, handle: Any) -> List[VisualLayer]: ...
def extract_layer_image(self, layer_handle: Any) -> Any: ...

# AFTER (compliant):
def get_layers(self, handle: PsdHandleVO) -> List[VisualLayer]: ...
def extract_layer_image(self, layer_handle: LayerHandleVO) -> ImageDataVO: ...
```

**`contract_scripting_aggregate.py`:**

```python
# BEFORE (violates AES102):
def parse_psd(self, file_path: PsdFilePathVO, **kwargs: Any) -> Any: ...
def classify_layers(self, layers: Any) -> List[ClassifiedLayer]: ...
def plan_narrative(self, layers: Any, project_key: str = "PSDTL") -> DesignNarrative: ...

# AFTER (compliant):
def parse_psd(self, file_path: PsdFilePathVO, options: ParseOptionsVO) -> PsdParseResultVO: ...
def classify_layers(self, layers: List[VisualLayer]) -> List[ClassifiedLayer]: ...
def plan_narrative(self, layers: List[ClassifiedLayer], project_key: ProjectKeyVO) -> DesignNarrative: ...
```

### 4. **Missing VOs for Contract Compliance**

Need to create these VOs in `modules/shared/src/scripting/taxonomy_scripting_vo.py` or new files:

| Missing VO           | Used By                             | Suggested Definition                                                                                    |
| -------------------- | ----------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `PsdHandleVO`      | `contract_psd_reader_port.py`     | `@dataclass(frozen=True) class PsdHandleVO: handle_ref: str`                                          |
| `LayerHandleVO`    | `contract_psd_reader_port.py`     | `@dataclass(frozen=True) class LayerHandleVO: layer_ref: str`                                         |
| `ImageDataVO`      | `contract_psd_reader_port.py`     | `@dataclass(frozen=True) class ImageDataVO: data: bytes; format: str`                                 |
| `ParseOptionsVO`   | `contract_scripting_aggregate.py` | `@dataclass(frozen=True) class ParseOptionsVO: include_hidden: bool = False`                          |
| `ProjectKeyVO`     | `contract_scripting_aggregate.py` | `@dataclass(frozen=True) class ProjectKeyVO: value: str`                                              |
| `PsdParseResultVO` | `contract_scripting_aggregate.py` | `@dataclass(frozen=True) class PsdParseResultVO: layers: List[VisualLayer]; document: DocumentEntity` |

### 5. **Agent Orchestrator Incomplete**

`agent_scripting_orchestrator.py` uses `object` types instead of proper protocol types:

```python
# BEFORE:
def wire(self, psd_input_port: Optional[PsdInputPort] = None,
         classifier: Optional[object] = None,
         analyzer: Optional[object] = None) -> None: ...

# AFTER:
def wire(self, psd_input_port: Optional[PsdInputPort] = None,
         classifier: Optional[LayerClassifierProtocol] = None,
         analyzer: Optional[LayerAnalyzerProtocol] = None,
         narrative_resolver: Optional[NarrativeResolverProtocol] = None,
         timeline_builder: Optional[TimelineBuilderProtocol] = None) -> None: ...
```

### 6. **Root Container Incomplete**

`root_scripting_container.py` doesn't wire all dependencies:

```python
# BEFORE:
class ScriptingContainer:
    def __init__(self, psd_adapter: Optional[PsdInputPort] = None):
        self._psd_adapter = psd_adapter or PsdToolsAdapter()
        self._analyzer = LayerAnalyzerChecker()
        self._classifier = LayerClassifierChecker()

# AFTER:
class ScriptingContainer:
    def __init__(self, psd_adapter: Optional[PsdInputPort] = None):
        self._psd_adapter = psd_adapter or PsdToolsAdapter()
        self._analyzer = LayerAnalyzerChecker()
        self._classifier = LayerClassifierChecker()
        self._narrative_resolver = NarrativeResolverChecker()
        self._timeline_builder = TimelineBuilderChecker()
        self._orchestrator = self._build_orchestrator()

    def _build_orchestrator(self) -> ScriptingAggregate:
        agent = ScriptingAgent()
        agent.wire(
            psd_input_port=self._psd_adapter,
            classifier=self._classifier,
            analyzer=self._analyzer,
            narrative_resolver=self._narrative_resolver,
            timeline_builder=self._timeline_builder,
        )
        return agent
```

### 7. **Surface Command Missing `run_full_pipeline`**

Add to `surface_scripting_command.py`:

```python
def run_pipeline(self, file_path: str, output_dir: str) -> Dict[str, Any]:
    """Run the complete scripting pipeline."""
    try:
        # Parse → Classify → Resolve Narrative → Build Timeline
        layers = self._orchestrator.parse_psd(PsdFilePathVO(file_path))
        classified = self._orchestrator.classify_layers(layers)
        narrative = self._orchestrator.plan_narrative(classified)
        timeline = self._orchestrator.generate_timeline(narrative, classified)
        return {
            "success": True,
            "layer_count": len(layers),
            "classified_count": len(classified),
            "narrative": narrative,
            "timeline": timeline,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
```

### 8. **Missing Entry Point**

Create `src/root_cli_main_entry.py` at workspace root:

```python
"""CLI entry point for PSD Timelapse Engine."""

import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.scripting.src.surface_scripting_command import ScriptingCommand


def main() -> None:
    container = ScriptingContainer()
    command = ScriptingCommand(container.orchestrator)
  
    if len(sys.argv) < 3:
        print("Usage: python -m src.root_cli_main_entry <command> <psd_file>")
        print("Commands: parse, classify, validate, pipeline")
        sys.exit(1)
  
    cmd, file_path = sys.argv[1], sys.argv[2]
  
    if cmd == "parse":
        result = command.run_parse(file_path)
    elif cmd == "classify":
        result = command.run_classify(file_path)
    elif cmd == "validate":
        result = command.run_validate(file_path)
    elif cmd == "pipeline":
        result = command.run_pipeline(file_path, ".")
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
  
    print(result)


if __name__ == "__main__":
    main()
```

---

## Remediation Checklist

| #  | Task                                              | Priority        | File(s)                                                          |
| -- | ------------------------------------------------- | --------------- | ---------------------------------------------------------------- |
| 1  | Delete 4 legacy pipeline files                    | 🔴 Critical     | `modules/scripting/src/capabilities_*_pipeline.py`             |
| 2  | Delete orphaned`src/` contracts/taxonomy        | 🔴 Critical     | `src/contract_*.py`, `src/taxonomy_*.py`                     |
| 3  | Delete orphaned`src/` capabilities              | 🔴 Critical     | `src/capabilities_*_pipeline.py`                               |
| 4  | Fix`contract_psd_reader_port.py` primitives     | 🟡 High         | `modules/shared/src/scripting/contract_psd_reader_port.py`     |
| 5  | Fix`contract_scripting_aggregate.py` primitives | 🟡 High         | `modules/shared/src/scripting/contract_scripting_aggregate.py` |
| 6  | Create missing VOs                                | 🟡 High         | `modules/shared/src/scripting/taxonomy_scripting_vo.py`        |
| 7  | Complete agent orchestrator wiring                | 🟡 High         | `modules/scripting/src/agent_scripting_orchestrator.py`        |
| 8  | Complete root container                           | 🟡 High         | `modules/scripting/src/root_scripting_container.py`            |
| 9  | Add`run_pipeline` to surface                    | 🟢 Medium       | `modules/scripting/src/surface_scripting_command.py`           |
| 10 | Create CLI entry point                            | 🟢 Medium       | `src/root_cli_main_entry.py`                                   |
| 11 | Run`lint-arwaky-cli check`                      | 🔵 Verification | All files                                                        |

---

## Final Clean Structure

After cleanup, the scripting module should look like this:

```
modules/
├── shared/
│   └── src/
│       └── scripting/
│           ├── taxonomy_scripting_*.py      # All VOs, entities, errors, events, constants
│           └── contract_*.py                # All protocols, ports, aggregates
│
└── scripting/
    └── src/
        ├── capabilities_layer_analyzer_checker.py
        ├── capabilities_layer_classifier_checker.py
        ├── capabilities_narrative_resolver_checker.py
        ├── capabilities_timeline_builder_checker.py
        ├── infrastructure_psdtools_adapter.py
        ├── agent_scripting_orchestrator.py
        ├── surface_scripting_command.py
        └── root_scripting_container.py

src/
└── root_cli_main_entry.py                   # Single entry point
```

This structure enforces **strict downward dependencies**: `surface` → `agent` → (`capabilities` | `infrastructure`) → `contract` → `taxonomy`, with no cross-layer violations and no primitive types in contract signatures.
