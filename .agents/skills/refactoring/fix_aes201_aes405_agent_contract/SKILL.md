---
name: fix_aes201_aes405_agent_contract
version: 2.0.0
category: refactoring
tags: [aes, agent, contract, dependency-injection, aes201, aes405]
triggers:
  - "fix agent import"
  - "wire agent contract"
  - "agent aggregate"
  - "aes201 violation"
  - "aes405 violation"
dependencies: []
related:
  - check_module_logic
  - fix_aes201_aes405_dependency_inversion_agent
  - fix_aes201_capability_cross_import
---

# fix_aes201_aes405_agent_contract

Wire agent orchestrators to their aggregate contracts via dependency injection.

## Purpose

Fix violations where agents:
- Import capabilities/infrastructure directly (AES201)
- Call ports/protocols directly instead of through injected dependencies (AES405)

## When to Use

- Agent file has `from modules.*.capabilities_* import` or `from modules.*.infrastructure_* import`
- Agent directly instantiates capability or infrastructure classes
- Agent calls methods on ports/protocols without DI

## AES Rules

| Rule | Violation | Fix |
|------|-----------|-----|
| AES201 | Agent imports `capabilities_*` directly | Import from `contract_*` or `taxonomy_*` only |
| AES201 | Agent imports `infrastructure_*` directly | Use DI via `wire()` method |
| AES405 | Agent calls port/protocol directly | Inject via constructor, call through dependency |

## Step-by-Step Fix

### Step 1: Locate Aggregate Contract

Find `modules/shared/src/<domain>/contract_<concept>_aggregate.py`:

```python
# Example: contract_scripting_aggregate.py
class ScriptingAggregate(ABC):
    @abstractmethod
    def parse_psd(self, file_path: PsdFilePathVO) -> List[VisualLayer]: ...
    
    @abstractmethod
    def classify_layers(self, layers: List[VisualLayer]) -> List[LayerClassificationVO]: ...
```

### Step 2: Inherit Aggregate in Agent

```python
# agent_scripting_orchestrator.py
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate

class ScriptingAgent(ScriptingAggregate):  # ← Inherit ABC
    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None
        self._classify_fn: Optional[Callable[..., object]] = None
```

### Step 3: Remove Forbidden Imports

```python
# ❌ BEFORE
from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline
from modules.scripting.src.infrastructure_psdtools_adapter import PsdToolsAdapter

# ✅ AFTER
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO
```

### Step 4: Add DI Wire Method

```python
def wire(
    self,
    psd_input_port: PsdInputPort,
    classify_fn: Callable[..., object],
    calculate_duration_fn: Callable[..., object],
) -> None:
    """Inject dependencies via DI container."""
    self._psd_input_port = psd_input_port
    self._classify_fn = classify_fn
    self._calculate_duration_fn = calculate_duration_fn
```

### Step 5: Update Container

```python
# root_scripting_container.py
def wire(self) -> None:
    agent = ScriptingAgent()
    agent.wire(
        psd_input_port=self._psd_input_port,
        classify_fn=LayerPipeline.classify_layer,
        calculate_duration_fn=LayerPipeline.calculate_duration,
    )
```

## Example

### Before (Violation)

```python
# agent_scripting_orchestrator.py ❌
from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline  # AES201
from modules.scripting.src.capabilities_timeline_pipeline import TimelinePipeline  # AES201

class ScriptingAgent:
    def parse_psd(self, file_path: str) -> List[VisualLayer]:
        adapter = PsdToolsAdapter()  # AES405 - direct instantiation
        return adapter.read(file_path)
```

### After (Compliant)

```python
# agent_scripting_orchestrator.py ✅
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO

class ScriptingAgent(ScriptingAggregate):
    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None
    
    def wire(self, psd_input_port: PsdInputPort) -> None:
        self._psd_input_port = psd_input_port
    
    def parse_psd(self, file_path: PsdFilePathVO) -> List[VisualLayer]:
        return self._psd_input_port.read(file_path)  # ← Through DI
```

## Verification

```bash
# Check no forbidden imports remain
grep -n "from modules.*capabilities_" modules/*/src/agent_*.py
grep -n "from modules.*infrastructure_" modules/*/src/agent_*.py

# Run compliance check
lint-arwaky-cli scan modules/
```

## See Also

- [INDEX.md](../INDEX.md) — Skills library overview
- [fix_aes201_aes405_dependency_inversion_agent](fix_aes201_aes405_dependency_inversion_agent/SKILL.md) — Constructor DI
- [check_module_logic](../validation/check_module_logic/SKILL.md) — Verify compliance
