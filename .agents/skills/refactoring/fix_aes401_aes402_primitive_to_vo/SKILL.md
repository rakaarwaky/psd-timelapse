---
name: "fix-aes401-aes402-primitive-to-vo"
description: "Replace primitive types (str, int, float, bool) in entity fields, contract signatures, or business protocols with domain-specific Value Objects (VOs)."
---

# Primitive to VO Refactoring Skill

This skill guides the process of replacing direct primitive type declarations with rich, validated taxonomy Value Objects (VOs) to satisfy AES401 and AES402 constraints.

## Steps

1. **Audit Primitives**: Scan entity (`_entity.py`), error (`_error.py`), event (`_event.py`), contract (`contract_*.py`), and **surface** (`surface_*.py`) signatures for raw primitive type annotations (`str`, `int`, `float`, `bool`).
2. **Find or Declare VO**:
   - Check if a domain-appropriate Value Object already exists in `modules/shared/src/<domain>/taxonomy_*_vo.py`.
   - If not, declare a new frozen `@dataclass` Value Object to wrap the primitive value and apply any domain validation logic (e.g. constraints in `__post_init__`).
3. **Refactor Signatures**: Update type annotations from the primitive type to the new Value Object class type.
4. **Update Call Sites**: Walk through the codebase and wrap any raw values with the new VO at the point of instantiation or parameter passage (e.g., changing `"subject"` to `LayerCategoryVO("subject")`).

---

## Surface Boundary — Special AES402 Case

Surface files (`surface_*.py`) are the outermost entry points where raw strings from CLI/HTTP arrive. The rule is:

> **The surface is responsible for wrapping primitives into VOs. Methods inside the surface must accept VOs, not raw strings.**

### Before (violation)
```python
# surface_scripting_command.py
def run_parse(self, file_path: str) -> Dict[str, object]:
    plan = self._orchestrator.parse_psd(PsdFilePathVO(file_path))  # wrapping happens inside
```

### After (correct)
```python
# surface_scripting_command.py
def run_parse(self, file_path: PsdFilePathVO) -> Dict[str, object]:
    plan = self._orchestrator.parse_psd(file_path)  # VO passed through directly
```

The CLI entry point (e.g. `root_*_container.py` or typer/click commands) is the place where `str → PsdFilePathVO(raw_str)` conversion happens — not inside the surface method itself.

### Checklist for surface files
- `file_path: str` → `file_path: PsdFilePathVO`
- `project_key: str` → `project_key: ProjectKeyVO` (or auto-wrap with fallback if coming from kwargs)
- Remove internal `SomeVO(raw_param)` wrapping inside the method body
- Any `str` remaining in method signatures should only be for genuinely untyped data (e.g. `**kwargs`)

---

## Real Example from `modules/scripting`

File: `surface_scripting_command.py`

| Method | Old param | New param |
|--------|-----------|-----------|
| `run_parse` | `file_path: str` | `file_path: PsdFilePathVO` |
| `run_classify` | `file_path: str` | `file_path: PsdFilePathVO` |
| `run_validate` | `file_path: str` | `file_path: PsdFilePathVO` |
| `run_pipeline` | `file_path: str` | `file_path: PsdFilePathVO` |

`PsdFilePathVO` already existed in `taxonomy_scripting_psd_vo.py` — no new VO needed.
