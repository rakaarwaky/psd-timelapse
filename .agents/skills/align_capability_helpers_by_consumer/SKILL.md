---
name: align_capability_helpers_by_consumer
description: "Reorganize and relocate static helpers and utility functions to their closest consuming capability class to avoid architectural violations and runtime errors."
---

# Aligning Capability Helpers by Consumer

This skill guides the refactoring of static helper and utility functions within capabilities. It ensures that helper code resides in the modules that actually consume it, preventing circular imports, runtime `AttributeError` issues, and bloated capabilities.

## Workflow Steps

### 1. Audit and Map Consumers
When analyzing a capability file (e.g., `capabilities_*.py`):
1. Identify all static helper methods or internal functions.
2. For each function, run a codebase search (e.g., via `grep_search`) to locate its active consumers.
3. Classify each helper into one of three categories:
   - **Internal Helper**: Only used by public methods in the *same* file. Keep it in the file.
   - **Active External Helper**: Only consumed by a *different* capability or adapter. Mark it for relocation.
   - **Unused/Orphan Helper**: Consumed by no active code. Recommend deletion or move to a dedicated script if necessary.

### 2. Determine the Correct Destination
Move the concrete implementation of the **Active External Helper** to the module that has the highest cohesion with it:
* **Validation Helpers**: If the helper performs input sanitization or checks on domain objects (e.g., `validate_psd_layers`), move it to the validation capability (e.g., `capabilities_validation.py`) and declare it in the validation protocol contract (`PsdValidatorProtocol`).
* **Sequencing/Duration Helpers**: If the helper determines animation pacing, duration, start times, or sequencing patterns, move it to the timeline capability (e.g., `capabilities_timeline_pipeline.py`).
* **Geometry/Path Helpers**: Move to the narrative or camera capabilities.

### 3. Implement in the Destination
1. Insert the static helper methods into the destination capability class.
2. Import any required domain constants and Value Objects (`VO`) to support the helper logic in its new home.

### 4. Delete and Clean Up the Source
1. Remove the helper methods from the source capability file.
2. Clean up any unused imports (e.g., constants, typings, VOs) from the header of the source file to prevent Ruff lint warnings.
3. Update the contract interfaces:
   - Remove the abstract declaration of the helper from the old contract protocol.
   - Add the abstract declaration to the new contract protocol.

## Documentation and Classification Standards

To ensure clear traceability and accessibility boundaries, every method must include a simple, single-line classification comment placed directly **above** the `def` statement:
* **`# [Public] <description>`**: Concretely implements a contract protocol consumed by agent orchestrators or external modules.
* **`# [Helper] <description>`**: A context-aware static or private helper function used internally.
* **`# [Utility] <description>`**: A domain-agnostic, stateless mathematical or formatting tool.

Additionally, to maintain a clean reading flow, all `[Helper]` and `[Utility]` methods should be physically ordered **below** the `[Public]` methods within the class.

Example:
```python
    @staticmethod
    # [Helper] Determines physical orientation of a layer from its width/height bounds.
    def get_orientation(layer: LayerEntity) -> Orientation:
        ...
```

### 5. Verify
1. Compile the modified Python files using `python -m py_compile` to catch any immediate syntax or import errors.
2. Run the test suite (`pytest`) to confirm that all tests pass and no regression occurs.
