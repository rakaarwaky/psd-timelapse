---
name: "fix_aes201_aes405_agent_contract"
description: "Wire agent_* orchestrators to their aggregate contracts (ABC) via dependency injection. Covers AES201 (agent importing forbidden layers: capabilities/infrastructure directly) and AES405 (orchestrator calling ports/protocols directly instead of through injected dependencies). Agents coordinate capabilities, never do I/O themselves."
---

# Agent Contract Wiring (AES201 / AES405)

Agent orchestrators (`modules/*/src/agent_*.py`) coordinate capabilities and infrastructure through abstract contracts. They MUST:

- Inherit from a shared **`_aggregate`** ABC (e.g. `ScriptingAggregate`, `CompositorAggregate`).
- Import ONLY from `taxonomy_*`, `contract_aggregate_*`, `contract_port_*`, `contract_protocol_*` (AES201).
- Receive ports/protocols via **dependency injection** (`wire(...)`), never instantiate or call them directly (AES405).
- Contain NO direct I/O and NO direct import of `capabilities_*` / `infrastructure_*`.

Violations this skill fixes:
- **AES201** — agent imports capabilities/infrastructure/surface directly (forbidden import).
- **AES405** — orchestrator calls a port/protocol directly instead of going through injected dependencies.

---

## Step1 — Locate the aggregate contract

Find `modules/shared/src/<domain>/contract_<concept>_aggregate.py`:

```python
# contract_scripting_aggregate.py
from abc import ABC, abstractmethod
from typing import List, Optional

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO, ManifestPathVO, PsdFilePathVO,
    PsdInfoVO, ProjectKeyVO, TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline

class ScriptingAggregate(ABC):
    @abstractmethod
    def parse_psd(self, _file_path: PsdFilePathVO, _options: Optional[TimelineConfigVO] = None) -> List[VisualLayer]: ...
    @abstractmethod
    def classify_layers(self, _layers: List[VisualLayer]) -> List[LayerClassificationVO]: ...
    @abstractmethod
    def plan_narrative(self, _layers: List[VisualLayer], _project_key: ProjectKeyVO = ProjectKeyVO("PSDTL")) -> object: ...
    @abstractmethod
    def generate_timeline(self, _layers: List[VisualLayer], _config: Optional[TimelineConfigVO] = None) -> Timeline: ...
```

## Step2 — Inherit the aggregate in the agent

```python
# agent_scripting_orchestrator.py
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort  # port type hint only
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO, PsdFilePathVO, TimelineConfigVO,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer

class ScriptingAgent(ScriptingAggregate):
    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None
        self._classify_fn: Optional[Callable[..., object]] = None
        # ... other injected deps

    def wire(self, psd_input_port: Optional[PsdInputPort] = None, **kwargs) -> None:
        self._psd_input_port = psd_input_port
        # store other injected deps
```

## Step3 — Inject, don't import/call directly (AES405)

The agent receives capabilities and ports through `wire(...)`. It NEVER imports `capabilities_*` or calls a port constructor itself.

```python
def parse_psd(self, _file_path: PsdFilePathVO, _options=None) -> List[VisualLayer]:
    layers: List[object] = []
    if self._psd_input_port is not None:          # injected, not constructed
        try:
            layers = list(self._psd_input_port.load_psd(_file_path))
        except Exception:
            layers = []
    if self._classify_fn is not None:             # injected capability fn
        self._classify_fn(layers, ...)
    return [layer for layer in layers if isinstance(layer, VisualLayer)]
```

## Step4 — Fix forbidden imports (AES201)

Remove any direct import from `capabilities_*` / `infrastructure_*` / `agent_*` (other than the aggregate). Replace with:
- Type hints / injection of `contract_port_*` / `contract_protocol_*` ABCs.
- Coordination of `capabilities_*` logic ONLY through injected callables or via the aggregate facade.

Allowed import scope for agents (per RULES_AES / FRD):
`taxonomy_*`, `contract_aggregate_*`, `contract_port_*`, `contract_protocol_*`.

## Step5 — Agent-specific port protocols

Some agents implement their own shared protocol (e.g. `AssetManager` in `modules/shared/src/scripting/contract_agent_asset_manager_protocol.py`). If the agent IS the implementor of such a protocol, inherit both the aggregate and that protocol:

```python
from ..common.taxonomy_common_vo import FilePath
from .taxonomy_scripting_asset_vo import AssetValidationResult, AssetContext
from abc import ABC, abstractmethod

class AssetManager(ABC):
    @abstractmethod
    def validate_asset(self, asset_path: FilePath) -> AssetValidationResult: ...
    @abstractmethod
    def load_asset_context(self, asset_path: FilePath) -> AssetContext: ...
```

---

## Hard Rules for Agents (AES201 / AES405)

- **Subclass the `_aggregate` ABC.** `class X(ScriptingAggregate):`.
- **Import boundary:** only `taxonomy`, `contract_aggregate`, `contract_port`, `contract_protocol`. Anything from `capabilities`/`infrastructure`/`surface` is a violation.
- **DI only for ports/protocols.** Receive them via `wire(...)`. Never `from modules.x.src.infrastructure_y import Z` or `Z()`.
- **No I/O in the agent.** Reading files, network, cloud = infrastructure ports, injected.
- **Orchestrate 2+ capabilities** — an agent that touches only one capability may be better expressed as that capability.

---

## Verify

```bash
lint-arwaky-cli scan modules/<module_name>
```

Confirm import boundary and aggregate inheritance:

```bash
python -c "
import ast, pathlib
fname, agg = 'modules/scripting/src/agent_scripting_orchestrator.py', 'ScriptingAggregate'
tree = ast.parse(pathlib.Path(fname).read_text())
imports = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module]
bad = [n.module for n in imports if any(s in n.module.split('.') for s in ('capabilities', 'infrastructure'))]
classes = [c for c in ast.walk(tree) if isinstance(c, ast.ClassDef)]
has_base = any(any(getattr(b,'id',getattr(b,'attr','')) == agg for b in c.bases) for c in classes)
print(f'AES201 forbidden imports: {bad if bad else \"NONE\"}')
print(f'AES405 aggregate base present: {has_base}')
"
```
