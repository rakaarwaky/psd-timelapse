---
name: "fix_aes405_agent_magic_constant"
description: "Fix AES405 agent role violations caused by magic literal constants (hardcoded int/str like fps=24 or project_key='PSDTL') inside agent orchestrators. Replace with named taxonomy constants from the shared constant file."
---

# Fix AES405 — Agent Magic Constants → Taxonomy Constants

## When Does This Trigger?

AES405 is violated when an `agent_*_orchestrator.py` file embeds:
- Magic number literals: `fps=24`, `duration=60`, `width=1920`
- Magic string literals: `project_key="PSDTL"`, `mode="sequential"`, `format="mp4"`

These represent domain business rules that must live in the taxonomy layer, not scattered inside agent logic.

---

## Root Cause

The developer hardcoded a known business value directly in the call site without creating a named constant. This makes the value:
- **Invisible** — other agents/capabilities don't know it exists
- **Inconsistent** — the same value may be repeated differently in different files (AES305 risk)
- **Untestable** — no single source of truth to override in tests

---

## Fix Strategy

> **Rule**: Any literal value that encodes a domain decision (frame rate, project code, resolution, duration threshold) must be declared as a `pub const` / `PY_CONSTANT` in `modules/shared/src/<domain>/taxonomy_<domain>_constant.py`.

---

## Step-by-Step Workflow

### Step 1 — Detect magic literals in the agent

Scan all usages of primitive literals in method calls and default arguments:

```python
# agent_scripting_orchestrator.py  ← VIOLATION
self._plan_narrative_fn(layers, fps=24, project_key="PSDTL")
```

Patterns to look for:
- `fps=<int>` or `fps=<float>`
- String identifiers passed as keys: `"PSDTL"`, `"mp4"`, `"sequential"`
- Hardcoded canvas sizes: `1920`, `1080`
- Hardcoded durations: `24`, `60`, `0.5`

### Step 2 — Check if the constant already exists

Before creating a new constant, always check `taxonomy_*_constant.py`:

```python
# Already existed:
FPS = 24.0
DEFAULT_FPS = 24.0
PROJECT_KEY_PATTERN = r"^[A-Z]{4,8}$"

# Missing → needed to add:
DEFAULT_PROJECT_KEY = "PSDTL"
```

Search with grep:
```bash
grep -n "24\|PSDTL\|1920\|1080" modules/shared/src/<domain>/taxonomy_*_constant.py
```

### Step 3 — Add missing constants to taxonomy

Open the correct `taxonomy_<domain>_constant.py` file in `modules/shared/src/<domain>/`:

```python
# taxonomy_scripting_constant.py — ADD
DEFAULT_PROJECT_KEY = "PSDTL"   # Default project identifier for scripting pipeline

# Also add to __all__:
__all__ = [
    ...
    "DEFAULT_PROJECT_KEY",
]
```

**Naming convention:**
- Format: `SCREAMING_SNAKE_CASE`
- Prefix with `DEFAULT_` for fallback values
- Prefix with `MAX_`, `MIN_` for threshold values
- Prefix with `CANVAS_` / `VIDEO_` for resolution values

### Step 4 — Import and replace in the agent

```python
# agent_scripting_orchestrator.py — BEFORE
self._plan_narrative_fn(layers, fps=24, project_key="PSDTL")

# agent_scripting_orchestrator.py — AFTER
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_FPS,
    DEFAULT_PROJECT_KEY,
)

self._plan_narrative_fn(layers, fps=int(DEFAULT_FPS), project_key=DEFAULT_PROJECT_KEY)
```

**Note on type coercion:** If the constant is `float` (e.g. `DEFAULT_FPS = 24.0`) and the call site expects `int`, cast explicitly: `fps=int(DEFAULT_FPS)`. Do not change the constant's type — it may be used as float elsewhere.

### Step 5 — Fix default argument literals

Default arguments in method signatures also need fixing:

```python
# BEFORE
def plan_narrative(self, _layers, _project_key: ProjectKeyVO = ProjectKeyVO(value="PSDTL")):

# AFTER
def plan_narrative(self, _layers, _project_key: ProjectKeyVO = ProjectKeyVO(value=DEFAULT_PROJECT_KEY)):
```

Note: Python evaluates default arguments at class definition time, so `DEFAULT_PROJECT_KEY` must be imported at module level (not inside the method).

### Step 6 — Verify

```bash
python -c "
import pathlib
src = pathlib.Path('modules/scripting/src/agent_scripting_orchestrator.py').read_text()
# Check for common magic values — extend this list per domain
magic = ['fps=24', 'fps=30', '\"PSDTL\"', '1920', '1080']
for m in magic:
    if m in src:
        print(f'MAGIC LITERAL STILL PRESENT: {m!r}')
    else:
        print(f'CLEAR: {m!r}')
"
```

---

## Real Example from `modules/scripting`

| Location | Before | After |
|----------|--------|-------|
| `agent_scripting_orchestrator.py` L56 | `fps=24` | `fps=int(DEFAULT_FPS)` |
| `agent_scripting_orchestrator.py` L83 | `fps=24` | `fps=int(DEFAULT_FPS)` |
| `agent_scripting_orchestrator.py` L83 | `ProjectKeyVO(value="PSDTL")` | `ProjectKeyVO(value=DEFAULT_PROJECT_KEY)` |
| `taxonomy_scripting_constant.py` | _(missing)_ | `DEFAULT_PROJECT_KEY = "PSDTL"` added + exported in `__all__` |

---

## Scope of Scan

When fixing an agent file, also scan:
- All `capabilities_*` files in the same module (may have `fps=24` inline)
- `capabilities_narrative_pipeline.py` — commonly embeds `fps` hardcoded
- `root_*_container.py` — check for hardcoded config values at wire-up time

Run a project-wide grep before closing the task:
```bash
grep -rn "fps=24\|fps=30\|\"PSDTL\"\|1920\|1080" modules/ --include="*.py" | grep -v "taxonomy_.*_constant"
```

Any hit outside a `taxonomy_*_constant.py` file is a candidate for extraction.
