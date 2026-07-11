---
name: "fix_aes201_capability_cross_import"
description: "Fix AES201 forbidden cross-capability imports: when capability A imports concrete class from capability B, replace with a shared protocol abstraction in the contract layer so both capabilities depend only on the shared interface."
---

# Fix AES201 — Capability Cross-Import via Protocol Abstraction

## When Does This Trigger?

AES201 is violated when a `capabilities_*` file imports from another `capabilities_*` file.

**Example violation:**
```python
# capabilities_timeline_pipeline.py  ← WRONG
from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline
```

Per AES201 row 6: `capabilities` → forbidden imports include `capabilities*`.

---

## Root Cause

Capability A needs helper behaviour (functions, methods) that happen to live in Capability B's concrete class. Instead of importing the abstraction, the developer imported the implementation directly — creating a peer dependency between two capabilities.

---

## Fix Strategy

> **Rule**: If capability A needs a function from capability B, create a `contract_*_protocol.py` in `modules/shared/src/<domain>/`. Capability B implements it. Capability A imports only the protocol, never the concrete class.

---

## Step-by-Step Workflow

### Step 1 — Identify what's being borrowed

Find every symbol that capability A actually uses from capability B's import.

```python
# What does TimelinePipeline actually call from LayerPipeline?
LayerPipeline.sort_layers_by_z_index(...)
# → only one method — inline the sort lambda directly OR expose via protocol
```

If the borrowed set is ≤ 2 small pure helpers (no state, no side effects), consider inlining them directly to eliminate the dependency entirely.

If the borrowed set is ≥ 3 methods or they carry domain meaning, proceed to extract a protocol.

### Step 2 — Create the shared protocol

Create a new file: `modules/shared/src/<domain>/contract_<concept>_protocol.py`

```python
# contract_layer_pipeline_protocol.py
from abc import ABC, abstractmethod

class LayerPipelineProtocol(ABC):
    @staticmethod
    @abstractmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult: ...

    @staticmethod
    @abstractmethod
    def get_duration_for_action(action_type: RevealStyleVO) -> float: ...

    # ... one abstract method per borrowed function
```

**Naming rules (AES101/AES102):**
- File suffix must be `_protocol`
- Class name: `<Concept>Protocol`
- Only imports from `taxonomy` and other `contract` files — never from capabilities

### Step 3 — Capability B implements the protocol

Add the new protocol to capability B's inheritance chain:

```python
# capabilities_layer_pipeline.py
from modules.shared.src.scripting.contract_layer_pipeline_protocol import LayerPipelineProtocol

class LayerPipeline(LayerClassifierProtocol, LayerAnalyzerProtocol, LayerPipelineProtocol):
    # existing @staticmethod implementations already satisfy the protocol
    ...
```

No code changes needed inside capability B — just add the protocol to `__bases__`.

### Step 4 — Capability A imports only the protocol

```python
# capabilities_timeline_pipeline.py  ← AFTER FIX
from modules.shared.src.scripting.contract_layer_pipeline_protocol import LayerPipelineProtocol

class TimelinePipeline(TimelineBuilderProtocol, LayerPipelineProtocol):
    # No direct import of LayerPipeline anywhere
    ...
```

For methods previously called as `LayerPipeline.some_method(...)` inside capability A, replace with one of:
- Inject via function parameter (`classify_fn`, `analyze_fn`) — already common in this codebase's `plan_timeline(layers, classify_fn=...)` pattern
- Inline a one-liner lambda/sort directly if the logic is trivial

### Step 5 — Clean up orphaned imports

After removing the concrete import, run ruff to detect now-unused imports that were only needed by the borrowed calls:

```bash
ruff check modules/scripting/src/capabilities_timeline_pipeline.py --select F401
```

Remove every unused import flagged by ruff.

### Step 6 — Verify

```bash
# Confirm no capabilities_* import in the fixed file (AST-level check)
python -c "
import ast, pathlib
src = pathlib.Path('modules/.../capabilities_X.py').read_text()
imports = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)
           if n.module and 'capabilities_' in n.module]
print('VIOLATION' if imports else 'CLEAR')
"
```

---

## Real Example from `modules/scripting`

| Before | After |
|--------|-------|
| `TimelinePipeline` imported `LayerPipeline` directly | `TimelinePipeline` inherits `LayerPipelineProtocol` |
| `LayerPipeline.sort_layers_by_z_index(layers)` | `sorted(layers, key=lambda l: l.z_index.value)` (inlined) |
| ~60 duplicated helper lines inside `TimelinePipeline` | Deleted; single implementation lives in `LayerPipeline` |

New file created: `modules/shared/src/scripting/contract_layer_pipeline_protocol.py`

---

## AES305 Bonus — Duplicate Code

This fix automatically resolves AES305 (duplicate code) that typically accompanies AES201 cross-imports. When a capability copied helper methods from another capability to avoid importing it, those copies are deleted as part of this fix. The canonical implementation remains only in the capability that owns the logic (capability B), exposed through the shared protocol.
