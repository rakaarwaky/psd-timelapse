---
name: "fix_aes202_aes403_aes404_contract_creation"
description: "Create and/or implement nominal interface contracts (ABC ports/protocols) for capability and infrastructure classes in shared, then wire concrete classes to inherit from them. Covers AES202 (missing mandatory protocol import), AES403 (no protocol/port implementation), and AES404 (infrastructure missing port)."
---
# Contract & Protocol Implementation — Capabilities & Infrastructure Layer

---
name: "fix_aes403_aes404_layer_missing_contracts"
description: "Identify capability, infrastructure, and agent definitions missing their shared contract (protocol/port/aggregate) and create the missing abstract method files."
---
# Missing Shared Contract Detection & Creation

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

| Layer          | Contract Suffix | Expected File Pattern               |
| -------------- | --------------- | ----------------------------------- |
| Capability     | `_protocol`   | `contract_<concept>_protocol.py`  |
| Infrastructure | `_port`       | `contract_<concept>_port.py`      |
| Agent          | `_aggregate`  | `contract_<concept>_aggregate.py` |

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

| Layer          | File                               | Contract Created                        | Pattern   |
| -------------- | ---------------------------------- | --------------------------------------- | --------- |
| Capability     | `capabilities_validation.py`     | `contract_psd_validator_protocol.py`  | Protocol  |
| Capability     | `capabilities_layer_pipeline.py` | `contract_layer_pipeline_protocol.py` | Protocol  |
| Infrastructure | `infrastructure_psdtools.py`     | `contract_psd_reader_port.py`         | Port      |
| Agent          | `scripting_agent.py`             | `contract_scripting_aggregate.py`     | Aggregate |

This skill covers the full workflow for making concrete `capabilities_*` and `infrastructure_*` classes honor their abstract contracts in `modules/shared/src/`.

It unifies two cases that almost always appear together:

- **AES202** — missing mandatory protocol/port import in the concrete class.
- **AES403** — capability has no protocol implementation (does not inherit / does not override abstract methods).
- **AES404** — infrastructure class has no port implementation (does not inherit the port ABC, or carries business logic).

AES202 and AES403/AES404 nearly always co-occur: a class with no protocol to implement will also be missing the mandatory import.

---

## Two Scenarios

### Scenario A — Protocol/Port ALREADY EXISTS, class just doesn't implement it

Use the implementation steps below. (Equivalent to the old `fix_aes403_aes404_protocol_implementation` skill.)

### Scenario B — Protocol/Port does NOT exist yet (most common with AES202 + AES403/AES404 together)

Use the full creation workflow below, then the wiring steps.

---

## Shared Steps — Implement an Existing Protocol (Scenario A)

1. **Locate Shared Protocols**: Identify abstract base classes (`ABC` with `@abstractmethod`) in `modules/shared/src/` (e.g. `LayerClassifierProtocol`, `TimelineBuilderProtocol`). Note the suffix convention:
   - Protocols for **capabilities** live in `contract_<concept>_protocol.py`.
   - Ports for **infrastructure** live in `contract_<concept>_port.py`.
2. **Inherit from the Protocol/Port**: Modify the class signature of the concrete class to inherit from the shared contract(s) (e.g., `class LayerPipeline(LayerClassifierProtocol, LayerAnalyzerProtocol):`).
3. **Implement Abstract Methods**: Add the concrete method implementations in the subclass (e.g. implementing `classify(self, document: DocumentEntity) -> LayerCollectionVO` in `LayerPipeline`). Existing method bodies usually already contain the right logic — you are only formalizing the contract relationship.
4. **Delete Concrete Contract Files**: Scan for local `contract_` files containing concrete code or helpers. Relocate their implementation logic to capability or shared taxonomy files, and delete the concrete contract file.

---

## Workflow — Create Protocol/Port From Scratch (Scenario B)

### Step 1 — Understand what the class does

Read the capability or infrastructure file. Identify its **primary responsibility** — the core operation it exists to perform. Ignore helpers; focus on the top-level public methods.

| Class                               | Core Responsibility                 | Contract Name                 |
| ----------------------------------- | ----------------------------------- | ----------------------------- |
| `capabilities_validation.py`      | PSD compliance + integrity checking | `PsdValidatorProtocol`      |
| `capabilities_output_pipeline.py` | Manifest generation and persistence | `ManifestGeneratorProtocol` |
| `capabilities_layer_pipeline.py`  | Layer classification and analysis   | `LayerPipelineProtocol`     |

### Step 2 — Select the 2–4 most important public methods

Do **not** put every static method into the contract. Pick the methods that represent the class's **core contract** — the ones callers outside this file would depend on.

```python
# capabilities_validation.py — 4 public methods, all are core:
resolve_compliance_level(raw: str) -> PsdComplianceLevel
validate_psd_integrity(constraints, spec) -> PsdValidationResult
verify_plan_integrity(rules, plan_spec) -> ResultBox
validate_module() -> ModuleValidationReport
```

### Step 3 — Create the contract file in shared

File path:

- Capability → `modules/shared/src/<domain>/contract_<concept>_protocol.py`
- Infrastructure → `modules/shared/src/<domain>/contract_<concept>_port.py`

**AES102 rule:** suffix must be `_protocol` (capability) or `_port` (infrastructure). AES101: lowercase underscore, min 2 words.

```python
# contract_psd_validator_protocol.py
from abc import ABC, abstractmethod
from typing import List

from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ModuleValidationReport, PsdComplianceLevel, PsdIntegrityConstraints,
    ResultBox, SpecPsdIntegrity, SpecRenderable, ValidationRuleValue,
)
from modules.shared.src.common.taxonomy_common_vo import PsdValidationResult

class PsdValidatorProtocol(ABC):
    """Protocol for PSD validation capabilities."""

    @staticmethod
    @abstractmethod
    def resolve_compliance_level(raw: str) -> PsdComplianceLevel: ...

    @staticmethod
    @abstractmethod
    def validate_psd_integrity(
        constraints: PsdIntegrityConstraints, spec: SpecPsdIntegrity
    ) -> PsdValidationResult: ...

    @staticmethod
    @abstractmethod
    def verify_plan_integrity(
        rules: List[ValidationRuleValue], plan_spec: SpecRenderable
    ) -> ResultBox: ...

    @staticmethod
    @abstractmethod
    def validate_module() -> ModuleValidationReport: ...
```

**Key rules for the contract file:**

- Only import from `taxonomy` and other `contract` files — never from `capabilities` or `infrastructure`.
- Abstract methods must mirror the concrete signatures exactly (same param types, same return types).
- Use `@staticmethod @abstractmethod` for static capability methods.
- Use `@abstractmethod` (instance) for stateful methods.

### Step 4 — Wire the class to the contract

Add the import and the base class in the concrete file:

```python
# capabilities_validation.py — BEFORE
class ScriptingValidation:
    ...

# capabilities_validation.py — AFTER
from modules.shared.src.scripting.contract_psd_validator_protocol import PsdValidatorProtocol

class ScriptingValidation(PsdValidatorProtocol):
    ...
```

The existing method bodies do **not** need to change — they already implement the correct logic. You are only formalizing the contract relationship.

---

## Infrastructure — AES404

Same workflow, but for `infrastructure_*` files and `_port` contracts:

1. Create `contract_<concept>_port.py` in shared — suffix `_port`, not `_protocol`.
2. Infrastructure class inherits from the port ABC.
3. **Infrastructure must contain ZERO business logic — only I/O adaptation.**

```python
# contract_psd_reader_port.py
from abc import ABC, abstractmethod
from typing import List

from modules.shared.src.<domain>.taxonomy_xxx_vo import PsdFilePathVO, VisualLayer

class PsdInputPort(ABC):
    @abstractmethod
    def load_psd(self, file_path: PsdFilePathVO) -> List[VisualLayer]: ...
```

```python
# infrastructure_psd_reader.py
from modules.shared.src.<domain>.contract_psd_reader_port import PsdInputPort

class PsdReaderAdapter(PsdInputPort):
    def load_psd(self, file_path: PsdFilePathVO) -> List[VisualLayer]:
        # I/O adaptation only — no business logic
        ...
```

---

## Verify

```bash
python -c "
import ast, pathlib
for fname, proto in [
    ('modules/scripting/src/capabilities_validation.py', 'PsdValidatorProtocol'),
    ('modules/scripting/src/capabilities_output_pipeline.py', 'ManifestGeneratorProtocol'),
]:
    src = pathlib.Path(fname).read_text()
    tree = ast.parse(src)
    imports = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    has_import = any(any(a.name == proto for a in getattr(n, 'names', [])) for n in imports)
    classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    has_base = any(any(getattr(b, 'id', getattr(b, 'attr', '')) == proto for b in c.bases) for c in classes)
    print(f'{fname.split(\"/\")[-1]}: AES202={\"OK\" if has_import else \"MISSING\"} AES403={\"OK\" if has_base else \"MISSING\"}')
"
```

Then run the linter:

```bash
lint-arwaky-cli scan modules/<module_name>
```

---

## Real Examples from `modules/scripting`

| Class                               | Contract Created                            | Violation Fixed |
| ----------------------------------- | ------------------------------------------- | --------------- |
| `capabilities_validation.py`      | `contract_psd_validator_protocol.py`      | AES202 + AES403 |
| `capabilities_output_pipeline.py` | `contract_manifest_generator_protocol.py` | AES202 + AES403 |
| `capabilities_layer_pipeline.py`  | `contract_layer_pipeline_protocol.py`     | AES201 + AES403 |
