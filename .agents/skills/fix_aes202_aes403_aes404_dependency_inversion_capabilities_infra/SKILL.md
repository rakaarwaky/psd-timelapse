---
name: "fix_aes202_aes403_aes404_dependency_inversion_capabilities_infra"
description: "Enforce dependency inversion on capability and infrastructure layers by binding them strictly to contract protocols and ports."
---

# Dependency Inversion — Capabilities & Infrastructure Layer

This skill covers **AES202** (missing mandatory protocol import) and **AES403/AES404** (no protocol/port implementation) for capability and infrastructure files.

Both violations almost always appear together: a capability that has no protocol to implement will also be missing the mandatory protocol import.

---

## Two Distinct Scenarios

### Scenario A — Protocol EXISTS, capability just doesn't implement it
Use the `fix_aes403_aes404_protocol_implementation` skill.

### Scenario B — Protocol does NOT exist yet (most common with AES202 + AES403 together)
Follow the full workflow below to **create the protocol first**, then wire it.

---

## Workflow — Create Protocol From Scratch (Scenario B)

### Step 1 — Understand what the capability does

Read the capability file. Identify its **primary responsibility** — the core operation it exists to perform. Ignore helpers; focus on the top-level public methods.

| Capability | Core Responsibility | Protocol Name |
|---|---|---|
| `capabilities_validation.py` | PSD compliance + integrity checking | `PsdValidatorProtocol` |
| `capabilities_output_pipeline.py` | Manifest generation and persistence | `ManifestGeneratorProtocol` |
| `capabilities_layer_pipeline.py` | Layer classification and analysis | `LayerPipelineProtocol` |

### Step 2 — Select the 2–4 most important public methods for the protocol

Do **not** put every static method into the protocol. Pick the methods that represent the capability's **core contract** — the ones callers outside this file would depend on.

```python
# capabilities_validation.py — 4 public methods, all are core:
resolve_compliance_level(raw: str) -> PsdComplianceLevel
validate_psd_integrity(constraints, spec) -> PsdValidationResult
verify_plan_integrity(rules, plan_spec) -> ResultBox
validate_module() -> ModuleValidationReport
```

### Step 3 — Create the protocol file in shared

File path: `modules/shared/src/<domain>/contract_<concept>_protocol.py`

**AES102 rule:** suffix must be `_protocol`. AES101: lowercase underscore, min 2 words.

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

**Key rules for the protocol file:**
- Only import from `taxonomy` and other `contract` files — never from `capabilities` or `infrastructure`
- Abstract methods must mirror the concrete signatures exactly (same param types, same return types)
- Use `@staticmethod @abstractmethod` for static capability methods
- Use `@abstractmethod` (instance) for stateful methods

### Step 4 — Wire the capability to the protocol

Add the import and the base class in the capability file:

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

### Step 5 — Verify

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

## Infrastructure — AES404 (Scenario B variant)

Same workflow, but for `infrastructure_*` files and `_port` contracts:

1. Create `contract_<concept>_port.py` in shared — suffix `_port`, not `_protocol`
2. Infrastructure class inherits from the port ABC
3. Infrastructure must contain ZERO business logic — only I/O adaptation

```python
# contract_psd_reader_port.py
class PsdInputPort(ABC):
    @abstractmethod
    def load_psd(self, file_path: PsdFilePathVO) -> List[VisualLayer]: ...
```

---

## Real Examples from `modules/scripting`

| Capability | Protocol Created | Violation Fixed |
|---|---|---|
| `capabilities_validation.py` | `contract_psd_validator_protocol.py` | AES202 + AES403 |
| `capabilities_output_pipeline.py` | `contract_manifest_generator_protocol.py` | AES202 + AES403 |
| `capabilities_layer_pipeline.py` | `contract_layer_pipeline_protocol.py` | AES201 + AES403 |
