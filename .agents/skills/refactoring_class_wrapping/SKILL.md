---
name: "refactoring_class_wrapping"
description: "Wrap all free-standing module-level functions into wrapper classes to ensure all definitions reside within a class scope."
---

# Class Wrapping Refactoring Skill

This skill details how to enclose free-standing function definitions inside static wrapper classes to maintain standard object-oriented scoping.

## Steps

1. **Identify Free-standing Functions**: Look for any module-level `def` statements.
2. **Define Wrapper Classes**: Group related functions together into a dedicated service, capability, or utility class (e.g., `LayerPipeline`, `OutputPipeline`, `ScriptingValidation`, `PsdToolsUtility`).
3. **Annotate as Static Methods**: Apply the `@staticmethod` decorator to these functions if they do not require instance state.
4. **Resolve Self-calls**: Ensure any helper functions that call each other are updated to call `ClassName.method_name(...)`.
5. **Update Wiring & Facades**: Update dependency injection containers (`root_*_container.py`) to reference the static methods on the new classes (e.g. `self._classify_layer = LayerPipeline.classify_layer`).
