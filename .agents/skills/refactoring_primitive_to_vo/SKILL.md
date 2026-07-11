---
name: "refactoring_primitive_to_vo"
description: "Replace primitive types (str, int, float, bool) in entity fields, contract signatures, or business protocols with domain-specific Value Objects (VOs)."
---

# Primitive to VO Refactoring Skill

This skill guides the process of replacing direct primitive type declarations with rich, validated taxonomy Value Objects (VOs) to satisfy AES401 and AES402 constraints.

## Steps

1. **Audit Primitives**: Scan entity (`_entity.py`), error (`_error.py`), event (`_event.py`), and contract (`contract_*.py`) signatures for raw primitive type annotations (`str`, `int`, `float`, `bool`).
2. **Find or Declare VO**:
   - Check if a domain-appropriate Value Object already exists in `modules/shared/src/<domain>/taxonomy_*_vo.py`.
   - If not, declare a new frozen `@dataclass` Value Object to wrap the primitive value and apply any domain validation logic (e.g. constraints in `__post_init__`).
3. **Refactor Signatures**: Update type annotations from the primitive type to the new Value Object class type.
4. **Update Call Sites**: Walk through the codebase and wrap any raw values with the new VO at the point of instantiation or parameter passage (e.g., changing `"subject"` to `LayerCategoryVO("subject")`).
