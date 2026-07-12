---
name: "fix-aes201-aes501-taxonomic-separation"
description: "Isolate shared value objects, constants, and entities into a central shared module and update consumer imports directly."
---
# Taxonomic Separation Refactoring Skill

This skill outlines the workflow to pull shared types out of capability layers and place them in the central domain taxonomy.

## Steps

1. **Identify Shared Types**: Find any value objects, enums, constants, or types imported by multiple distinct modules.
2. **Move to Shared Module with Strict Suffixes**:
   - **Value Objects / Enums**: Write them into a file ending with the `_vo` suffix (e.g., `taxonomy_concept_vo.py`).
   - **Constants**: Write them into a file ending with the `_constant` suffix (e.g., `taxonomy_concept_constant.py`).
   - **Grouping**: Place these files in the subdirectory of `modules/shared/src/` that corresponds directly to the domain concern or responsibility they represent (e.g., `modules/shared/src/scripting/` for scripting-related concepts, `modules/shared/src/animator/` for animation concepts, `modules/shared/src/common/` for cross-cutting helpers).
3. **Eliminate Re-Export Patterns**: Do not use module facades (like importing through a local facade in a feautures folder) for types that belong to the shared domain. High-level modules and implementation files should import directly from the `shared` module.
4. **Update Imports**: Change all source and unit test file imports to point directly to the new shared paths.
