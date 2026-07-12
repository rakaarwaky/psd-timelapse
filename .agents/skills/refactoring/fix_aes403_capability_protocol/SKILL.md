---
name: "fix_aes403_capability_protocol"
description: "Create and implement protocol contracts (ABC) for capabilities_*.py classes. Covers AES403 (capability missing protocol implementation) and AES202 (missing mandatory protocol import). Capabilities inherit a shared _protocol ABC and implement domain logic — never I/O."
---

# Capability Protocol Implementation (AES403)

Capability classes (`modules/*/src/capabilities_*.py`) hold domain/business logic. They MUST inherit from a shared `_protocol` ABC and implement its abstract methods. They MUST NOT do I/O (that belongs to infrastructure/ports).

Violations this skill fixes:
- **AES403** — capability class does not inherit a protocol ABC, or inherits but leaves abstract methods unimplemented.
- **AES202** — capability class is missing the mandatory import of the protocol contract.

---

## Scenario A — Protocol ALREADY EXISTS

1. Locate the protocol in `modules/shared/src/<domain>/contract_<concept>_protocol.py` (e.g. `PsdValidatorProtocol`, `ManifestGeneratorProtocol`).
2. Change the capability class signature to inherit it: `class ScriptingValidation(PsdValidatorProtocol):`.
3. Implement every `@abstractmethod` (the existing method bodies usually already contain the logic — only formalize the relationship).
4. Remove any local `contract_` file holding concrete code — relocate logic to shared taxonomy, then delete it.

---

## Scenario B — Protocol does NOT exist yet

### Step1 — Identify the core responsibility
Read the `capabilities_*.py` file. Focus on the top-level public methods — the class's primary operation. Ignore helpers.

| Capability | Core Responsibility | Protocol Name |
|------------|---------------------|---------------|
| `capabilities_validation.py` | PSD compliance + integrity | `PsdValidatorProtocol` |
| `capabilities_output_pipeline.py` | Manifest generation | `ManifestGeneratorProtocol` |
| `capabilities_layer_pipeline.py` | Layer classification | `LayerPipelineProtocol` |

### Step2 — Include ALL methods in the protocol

**CRITICAL**: The protocol must define the COMPLETE interface for the capability class. Include ALL methods — both public AND helper methods.

**Rule**: Every method in the capability class MUST have a corresponding abstract method in the protocol. No exceptions.

```python
# Example: ALL methods from capability must be in protocol
class LayerPipelineProtocol(ABC):
    # Public methods
    @staticmethod
    @abstractmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult: ...

    @staticmethod
    @abstractmethod
    def analyze_layer(layer: LayerEntity, width: int, height: int) -> LayerAnalysis: ...

    # Helper methods - ALSO in protocol
    @staticmethod
    @abstractmethod
    def get_orientation(layer: LayerEntity) -> Orientation: ...

    @staticmethod
    @abstractmethod
    def calculate_complexity(layer: VisualLayer) -> float: ...

    @staticmethod
    @abstractmethod
    def calculate_duration(layer: LayerEntity, width: int, height: int) -> float: ...
```

### Step3 — Create the protocol in shared
Path: `modules/shared/src/<domain>/contract_<concept>_protocol.py`
(AES102: suffix `_protocol`. AES101: lowercase underscore, min 2 words.)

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

**Protocol file rules:**
- Import ONLY from `taxonomy` and other `contract` files — never `capabilities` or `infrastructure`.
- Abstract methods must mirror concrete signatures exactly (same param types, same return types).
- Use `@staticmethod @abstractmethod` for static capability methods; `@abstractmethod` (instance) for stateful methods.
- Use VO/constant types in signatures — no primitives (AES402).

### Step4 — Wire the capability class

```python
# capabilities_validation.py — BEFORE
class ScriptingValidation:
    ...

# capabilities_validation.py — AFTER
from modules.shared.src.scripting.contract_psd_validator_protocol import PsdValidatorProtocol

class ScriptingValidation(PsdValidatorProtocol):
    ...
```

Existing method bodies do NOT need to change — only formalize the contract relationship.

---

## Hard Rules for Capabilities (AES403)

- **Subclass the protocol ABC.** `class X(PsdValidatorProtocol):` — never a bare class.
- **Implement ALL abstract methods**, matching signatures exactly.
- **ALL methods in capability → MUST be in protocol.** Public AND helper methods are part of the contract. No exceptions.
- **NO I/O.** Domain logic only. Any filesystem/network/cloud call must go through a port (infrastructure) injected via an agent.
- **Import the protocol** from shared. Missing import = AES202.

---

## Verify

```bash
python -c "
import ast, pathlib
fname, proto = 'modules/scripting/src/capabilities_validation.py', 'PsdValidatorProtocol'
tree = ast.parse(pathlib.Path(fname).read_text())
imports = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
has_import = any(any(a.name == proto for a in getattr(n,'names',[])) for n in imports)
classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
has_base = any(any(getattr(b,'id',getattr(b,'attr','')) == proto for b in c.bases) for c in classes)
print(f'{fname.split(\"/\")[-1]}: AES202={\"OK\" if has_import else \"MISSING\"} AES403={\"OK\" if has_base else \"MISSING\"}')
"
lint-arwaky-cli scan modules/<module_name>
```

## Real Examples from `modules/scripting`

| Class | Protocol Created | Violation Fixed |
|-------|------------------|-----------------|
| `capabilities_validation.py` | `contract_psd_validator_protocol.py` | AES202 + AES403 |
| `capabilities_output_pipeline.py` | `contract_manifest_generator_protocol.py` | AES202 + AES403 |
| `capabilities_layer_pipeline.py` | `contract_layer_pipeline_protocol.py` | AES201 + AES403 |
