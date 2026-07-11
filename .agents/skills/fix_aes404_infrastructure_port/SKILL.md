---
name: "fix_aes404_infrastructure_port"
description: "Create and implement port contracts (ABC) for infrastructure_*.py classes. Covers AES404 (infrastructure missing/incomplete port implementation) and AES202 (missing mandatory port import). Infrastructure must subclass the port ABC and contain ZERO business logic — only I/O adaptation."
---
# Infrastructure Port Implementation (AES404)

Infrastructure classes (`modules/*/src/infrastructure_*.py`) adapt external I/O (filesystem, network, cloud, GPU, ffmpeg, etc.) to the engine's abstract ports. They MUST inherit from a shared `_port` ABC and contain NO business logic.

Violations this skill fixes:

- **AES404** — infrastructure class does not inherit a port ABC, or inherits but leaves abstract methods unimplemented.
- **AES202** — infrastructure class is missing the mandatory import of the port contract.

---

## Scenario A — Port ALREADY EXISTS

1. Locate the port in `modules/shared/src/<domain>/contract_<concept>_port.py` (e.g. `PsdInputPort`, `IStorageProvider`).
2. Change the infrastructure class signature to inherit it: `class AdapterPsdTools(PsdInputPort):`.
3. Implement every `@abstractmethod` with concrete I/O code.
4. Remove any local `contract_` file holding concrete code — relocate logic to capability/shared taxonomy, then delete it.

---

## Scenario B — Port does NOT exist yet

### Step1 — Identify the I/O responsibility

Read the `infrastructure_*.py` file. Pick the 2–4 public methods that represent its core I/O contract — the operations callers depend on (e.g. `load_psd`, `upload`, `download`).

### Step2 — Create the port in shared

Path: `modules/shared/src/<domain>/contract_<concept>_port.py`
(AES102: suffix `_port`. AES101: lowercase underscore, min 2 words.)

```python
# contract_psd_reader_port.py
from abc import ABC, abstractmethod
from typing import List

from modules.shared.src.<domain>.taxonomy_xxx_vo import PsdFilePathVO, VisualLayer

class PsdInputPort(ABC):
    """Port for reading PSD source files."""

    @abstractmethod
    def load_psd(self, file_path: PsdFilePathVO) -> List[VisualLayer]: ...
```

**Port file rules:**

- Import ONLY from `taxonomy` and other `contract` files — never `capabilities` or `infrastructure`.
- Abstract methods must mirror the concrete signatures exactly (same param types, same return types).
- Use VO/constant types in signatures — no primitives (AES402).

### Step3 — Wire the infrastructure class

```python
# infrastructure_psd_reader.py
from modules.shared.src.<domain>.contract_psd_reader_port import PsdInputPort

class PsdReaderAdapter(PsdInputPort):
    def load_psd(self, file_path: PsdFilePathVO) -> List[VisualLayer]:
        # I/O adaptation ONLY — no business logic
        ...
```

---

## Hard Rules for Infrastructure (AES404)

- **ZERO business logic.** Only I/O adaptation (open/read/write/network/call external lib).
- **Subclass the port ABC.** `class X(PsdInputPort):` — never a bare class.
- **No `multiple inheritance` with non-port mixins** that break linter detection (e.g. `class AdapterPsdTools(PsdInputPort, AdapterMixin, PsdReaderPort)` where `AdapterMixin` extends nothing → AES404 false-positive). Keep the base list to port ABCs only.
- **Import the port** from shared (`from modules.shared.src...contract_*_port import ...`). Missing import = AES202.

---

## Verify

```bash
lint-arwaky-cli scan modules/<module_name>
```

Then confirm the class subclasses a port and implements all abstract methods:

```bash
python -c "
import ast, pathlib
fname = 'modules/<module>/src/infrastructure_xxx.py'
tree = ast.parse(pathlib.Path(fname).read_text())
classes = [c for c in ast.walk(tree) if isinstance(c, ast.ClassDef)]
for c in classes:
    bases = [getattr(b,'id',getattr(b,'attr','')) for b in c.bases]
    print(c.name, '-> bases:', bases)
"
```
