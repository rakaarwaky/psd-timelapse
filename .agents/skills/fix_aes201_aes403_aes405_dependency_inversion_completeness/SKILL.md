---
name: "fix_aes201_aes403_aes405_dependency_inversion_completeness"
description: "Ensure every capability, infrastructure, and agent layer has abstract methods defined in shared contract protocols, ports, and aggregates respectively."
---

# Dependency Inversion Completeness — All Layers

This skill enforces that **every** definition class in capabilities, infrastructure, and agents has corresponding abstract methods in shared contracts. It covers three violation patterns:

- **Capability → Protocol**: Capability classes must inherit from a shared `contract_*_protocol` (AES201 + AES403)
- **Infrastructure → Port**: Infrastructure classes must inherit from a shared `contract_*_port` (AES404)
- **Agent → Aggregate**: Agent orchestrators must use a shared `contract_*_aggregate` facade (AES405)

---

## Detection — Scan for Missing Contracts

### Step 1 — Enumerate definition classes per layer

```python
import ast, pathlib, glob

layer_files = {
    "capability": glob.glob("modules/*/src/capabilities_*.py"),
    "infrastructure": glob.glob("modules/*/src/infrastructure_*.py"),
    "agent": glob.glob("modules/*/src/*agent*.py") + glob.glob("modules/*/src/*orchestrator*.py"),
}

for layer, files in layer_files.items():
    for fpath in files:
        src = pathlib.Path(fpath).read_text()
        tree = ast.parse(src)
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        # Find classes that are NOT abstract (have method bodies)
        concrete = []
        for c in classes:
            methods = [m for m in c.body if isinstance(m, ast.FunctionDef)]
            has_body = any(m.body for m in methods)
            if has_body and not c.bases:
                concrete.append(c.name)  # no base class — missing contract
        if concrete:
            print(f"{layer}: {fpath} — missing base classes: {concrete}")
```

### Step 2 — Check for existing shared contracts

For each layer, look in `modules/shared/src/`:

| Layer | Contract Suffix | Expected File Pattern |
|---|---|---|
| Capability | `_protocol` | `contract_<concept>_protocol.py` |
| Infrastructure | `_port` | `contract_<concept>_port.py` |
| Agent | `_aggregate` | `contract_<concept>_aggregate.py` |

If no matching contract exists in shared, the class is orphaned.

---

## Remediation — Create Missing Contracts

### Capability → Protocol

1. **Identify core methods**: Pick 2-4 public methods that represent the capability's primary responsibility
2. **Create protocol file** at `modules/shared/src/<domain>/contract_<concept>_protocol.py`
3. **Copy signatures**: Mirror method signatures exactly with `@abstractmethod`
4. **Wire**: Add base class inheritance to the capability class

```python
# shared/contract_layer_pipeline_protocol.py
from abc import ABC, abstractmethod

class LayerPipelineProtocol(ABC):
    @abstractmethod
    def classify(self, layer_data: dict) -> str: ...
    
    @abstractmethod
    def analyze(self, layer_data: dict) -> dict: ...

# capabilities_layer_pipeline.py — AFTER wiring
from modules.shared.src.scripting.contract_layer_pipeline_protocol import LayerPipelineProtocol

class LayerPipeline(LayerPipelineProtocol):
    def classify(self, layer_data: dict) -> str:
        # existing implementation unchanged
```

### Infrastructure → Port

Same workflow but suffix is `_port`:

```python
# shared/contract_psd_reader_port.py
from abc import ABC, abstractmethod

class PsdInputPort(ABC):
    @abstractmethod
    def load_layers(self, path: str) -> list: ...

# infrastructure_psdtools_adapter.py — AFTER wiring
class PsdToolsAdapter(PsdInputPort):
    def load_layers(self, path: str) -> list:
        # existing I/O adaptation unchanged
```

### Agent → Aggregate

Agents must use aggregate contracts as their facade interface:

1. **Create aggregate** at `modules/shared/src/<domain>/contract_<concept>_aggregate.py`
2. **Aggregate wraps** all cross-cutting concerns (protocols + ports)
3. **Agent inherits** from the aggregate or accepts it via constructor DI

```python
# shared/contract_scripting_aggregate.py
class ScriptingAggregate:
    """Facade for scripting subsystem."""
    
    def validate_psd(self, ...): ...
    def build_timeline(self, ...): ...
    def render_frame(self, ...): ...

# scripting_agent.py — AFTER wiring
class ScriptingAgent(ScriptingAggregate):
    pass  # inherits all facade methods
```

---

## Verification Checklist

After fixing, verify:

- [ ] Every capability class inherits from exactly one `_protocol` ABC
- [ ] Every infrastructure class inherits from exactly one `_port` ABC
- [ ] Every agent class uses `contract_*_aggregate` via inheritance or DI
- [ ] Shared contracts contain ONLY abstract methods (no concrete implementations)
- [ ] No capability imports concrete infrastructure classes
- [ ] No agent imports concrete capabilities directly (uses aggregate instead)

Run the linter:
```bash
lint-arwaky-cli scan modules/
```

---

## Real Examples

| Layer | File | Contract Created | Pattern |
|---|---|---|---|
| Capability | `capabilities_validation.py` | `contract_psd_validator_protocol.py` | Protocol |
| Capability | `capabilities_layer_pipeline.py` | `contract_layer_pipeline_protocol.py` | Protocol |
| Infrastructure | `infrastructure_psdtools.py` | `contract_psd_reader_port.py` | Port |
| Agent | `scripting_agent.py` | `contract_scripting_aggregate.py` | Aggregate |
