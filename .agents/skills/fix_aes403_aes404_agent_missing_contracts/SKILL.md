---
name: "fix_aes403_aes404_agent_missing_contracts"
description: "Identify definitions missing shared contracts (protocol/port/aggregate) and create the abstract method files in shared layer."
---

# Missing Shared Contract Detection & Creation

This skill identifies capability, infrastructure, and agent definitions that lack corresponding abstract contracts in the shared layer, then creates the missing protocol/port/aggregate files.

---

## Three Target Layers

| Layer | What to check | Contract suffix | Where contract lives |
|-------|---------------|-----------------|---------------------|
| `capabilities_` | Must implement `_protocol` | `contract_*_protocol.py` / `.rs` | `modules/shared/src/<feature>/` |
| `infrastructure_` | Must implement `_port` | `contract_*_port.py` / `.rs` | `modules/shared/src/<feature>/` |
| `agent_` | Must implement `_aggregate` | `contract_*_aggregate.py` / `.rs` | `modules/shared/src/<feature>/` |

---

## Workflow — Step by Step

### Step 1 — Scan for definitions without contracts

For each target file, check if a corresponding contract file exists in shared:

```python
import pathlib
import ast

# Example scan for Python modules
shared_base = pathlib.Path("modules/shared/src")

def find_orphan_definitions(module_dir, prefix, suffix_pattern):
    """Find capability/infra/agent files missing their shared contract."""
    module_path = pathlib.Path(module_dir)
    orphans = []

    for fname in module_path.glob(f"{prefix}*"):
        src = fname.read_text()
        tree = ast.parse(src)
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        class_names = [c.name for c in classes]

        # Extract feature name from module path
        parts = str(fname).split("/")
        feature = parts[-2] if len(parts) > 1 else "common"

        # Check shared contract existence
        contract_glob = f"{shared_base}/{feature}/contract_*{suffix_pattern}"
        exists = any(shared_base.glob(contract_glob))

        if not exists:
            orphans.append({
                "file": fname.name,
                "classes": class_names,
                "feature": feature,
                "contract_missing": suffix_pattern,
            })

    return orphans
```

**Scan targets:**
- `capabilities_*` → look for `contract_*_protocol.*` in shared
- `infrastructure_*` → look for `contract_*_port.*` in shared
- `agent_*` → look for `contract_*_aggregate.*` in shared

### Step 2 — Report findings

For each orphan definition, report:

```
ORPHAN DETECTED:
  File:       modules/scripting/src/capabilities_validation.py
  Classes:    ScriptingValidation (4 public methods)
  Feature:    scripting
  Missing:    contract_psd_validator_protocol.py (no _protocol in shared)
```

### Step 3 — Extract abstract methods from the definition

For each orphan, read the concrete class and extract its public method signatures to form the protocol/port/aggregate:

```python
def extract_abstract_methods(class_node):
    """Extract @staticmethod @abstractmethod or plain public method signatures."""
    methods = []
    for item in class_node.body:
        if isinstance(item, ast.FunctionDef):
            # Skip private helpers (leading underscore)
            if item.name.startswith("_") and item.name != "__init__":
                continue
            # Skip dunder methods
            if item.name.startswith("__") and item.name.endswith("__"):
                continue
            methods.append({
                "name": item.name,
                "args": [arg.arg for arg in item.args.args],
                "returns": None,  # AST doesn't always resolve type annotations
            })
    return methods
```

**Rules for extraction:**
- Only public methods (no `_` prefix, no `__` dunder)
- Skip helper methods like `validate`, `check`, `build` that are called internally
- Pick the 2-4 most important methods that represent the class's core contract
- Use `@staticmethod @abstractmethod` for static capability methods
- Use plain `@abstractmethod` (instance method) for stateful methods

### Step 4 — Create the shared contract file

**File path:** `modules/shared/src/<feature>/contract_<concept>_<suffix>.py`

**Naming rules:**
- AES102 suffix must match: `_protocol` for capabilities, `_port` for infrastructure, `_aggregate` for agents
- AES101: lowercase_underscore, min 2 words (prefix_concept_suffix)

```python
# modules/shared/src/scripting/contract_psd_validator_protocol.py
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
- Only import from `taxonomy` and other `contract` files — never from `capabilities`, `infrastructure`, or `agent`
- Abstract methods must mirror concrete signatures exactly (same param types, same return types)
- Use ellipsis (`...`) for method bodies — no implementation
- For `_port` contracts: use instance methods (infrastructure adapts external I/O)
- For `_aggregate` contracts: compose multiple protocol/port references into a facade

### Step 5 — Wire the concrete class to the contract

Add import and base class inheritance in the concrete file:

```python
# BEFORE
class ScriptingValidation:
    ...

# AFTER
from modules.shared.src.scripting.contract_psd_validator_protocol import PsdValidatorProtocol

class ScriptingValidation(PsdValidatorProtocol):
    ...  # existing methods stay exactly the same
```

### Step 6 — Verify

Run the linter to confirm violations are resolved:

```bash
lint-arwaky-cli scan modules/<module_name>
```

Expected results:
- `capabilities_*` → AES403 OK (implements _protocol)
- `infrastructure_*` → AES404 OK (implements _port)
- `agent_*` → AES405 OK (implements _aggregate)

---

## Quick Scan Command

```bash
# Check all modules for missing contracts
python -c "
import pathlib, glob

shared = pathlib.Path('modules/shared/src')
patterns = [
    ('capabilities', '*_protocol*', 'AES403'),
    ('infrastructure', '*_port*', 'AES404'),
    ('agent', '*_aggregate*', 'AES405'),
]

for layer_prefix, contract_glob, rule in patterns:
    # Find concrete files
    concrete = list(pathlib.Path('modules').glob(f'{layer_prefix}_*'))
    for f in concrete:
        src = f.read_text()
        if 'class' not in src:
            continue
        # Check if any contract exists in shared
        found = any(shared.glob(contract_glob))
        status = 'OK' if found else 'MISSING CONTRACT'
        print(f'{rule}: {f.name} -> {status}')
"
```

---

## Real Examples from `modules/scripting`

| Concrete File | Contract Created | Rule Fixed |
|---------------|-----------------|------------|
| `capabilities_validation.py` | `contract_psd_validator_protocol.py` | AES403 |
| `capabilities_output_pipeline.py` | `contract_manifest_generator_protocol.py` | AES403 |
| `infrastructure_psdtools_adapter.py` | `contract_psd_reader_port.py` | AES404 |
| `agent_psd_orchestrator.py` | `contract_psd_aggregate.py` | AES405 |
