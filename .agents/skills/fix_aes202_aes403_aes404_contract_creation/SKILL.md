---
name: "fix_aes202_aes403_aes404_contract_creation"
description: "Create and/or implement nominal interface contracts (ABC ports/protocols) for capability and infrastructure classes in shared, then wire concrete classes to inherit from them. Covers AES202 (missing mandatory protocol import), AES403 (no protocol/port implementation), and AES404 (infrastructure missing port)."
---

# Contract & Protocol Implementation — Capabilities & Infrastructure Layer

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

| Class | Core Responsibility | Contract Name |
|-------|---------------------|---------------|
| `capabilities_validation.py` | PSD compliance + integrity checking | `PsdValidatorProtocol` |
| `capabilities_output_pipeline.py` | Manifest generation and persistence | `ManifestGeneratorProtocol` |
| `capabilities_layer_pipeline.py` | Layer classification and analysis | `LayerPipelineProtocol` |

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

| Class | Contract Created | Violation Fixed |
|-------|------------------|-----------------|
| `capabilities_validation.py` | `contract_psd_validator_protocol.py` | AES202 + AES403 |
| `capabilities_output_pipeline.py` | `contract_manifest_generator_protocol.py` | AES202 + AES403 |
| `capabilities_layer_pipeline.py` | `contract_layer_pipeline_protocol.py` | AES201 + AES403 |
