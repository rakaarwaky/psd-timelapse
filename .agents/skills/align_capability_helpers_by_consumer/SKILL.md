---
name: align_capability_helpers_by_consumer
description: "Reorganize and relocate static helpers and utility functions to their closest consuming capability class to avoid architectural violations and runtime errors."
---

# Aligning Capability Helpers by Consumer

This skill guides the refactoring of static helper and utility functions within capabilities. It ensures that helper code resides in the modules that actually consume it, preventing circular imports, runtime `AttributeError` issues, and bloated capabilities.

---

## CRITICAL: Public vs Helper Determination

**The indicator of whether a function is PUBLIC is whether it is called by the agent orchestrator.**

- **Public Function**: MUST be called by the agent orchestrator. If not called by agent → not public.
- **Helper Function**: MUST support/help a public function. If not supporting any public → not helper.

### 3 Possibilities When Function Not Called by Agent

When a function exists in a capability but is NOT called by the agent orchestrator, it falls into one of 3 categories:

1. **Not Wired Yet**: Function exists and should be public, but hasn't been injected into the agent yet. → **Wire it to the agent.**
2. **Actually a Helper**: Function is not called by agent but supports another public function in the same file. → **Reclassify as [Helper].**
3. **Unused/Orphan**: Function is not called by anyone and doesn't support any public function. → **Remove it or move to a dedicated script.**

### How to Determine

```
Function not called by agent?
    ├─ Does it support another public function in same file? → Helper
    ├─ Should it be part of the agent workflow? → Wire it to agent
    └─ No consumers at all? → Remove/Orphan
```

---

## Naming Convention: Redundancy Check

**CRITICAL**: When renaming files, check for **semantic redundancy** in the name.

- `capabilities_validation_validator.py` = REDUNDANT ("validation" + "validator")
- `capabilities_psd_validator.py` = CORRECT (no redundancy)

Rule: The concept (middle name) and suffix must NOT have overlapping meaning.
- `validation` (concept) + `validator` (suffix) = redundant
- `psd` (concept) + `validator` (suffix) = correct

---

## Workflow Steps

### 1. Audit and Map Consumers
When analyzing a capability file (e.g., `capabilities_*.py`):
1. Identify all static helper methods or internal functions.
2. For each function, run a codebase search (e.g., via `grep_search`) to locate its active consumers.
3. **Check if function is called by agent orchestrator** - this determines if it's public.
4. Classify each function based on the rules above:
   - **Public**: Called by agent orchestrator.
   - **Helper**: Supports a public function (even if not called by agent directly).
   - **Unused/Orphan**: No consumers at all. Recommend deletion.

### 2. Determine the Correct Destination
Move the concrete implementation of the **Active External Helper** to the module that has the highest cohesion with it:
* **Validation Helpers**: If the helper performs input sanitization or checks on domain objects (e.g., `validate_psd_layers`), move it to the validation capability (e.g., `capabilities_psd_validator.py`) and declare it in the validation protocol contract (`PsdValidatorProtocol`).
* **Sequencing/Duration Helpers**: If the helper determines animation pacing, duration, start times, or sequencing patterns, move it to the timeline capability (e.g., `capabilities_timeline_pipeline.py`).
* **Geometry/Path Helpers**: Move to the narrative or camera capabilities.

### 3. Wire Public Functions to Agent
If a function is determined to be public but not yet wired to the agent:
1. Add the function as a parameter in the agent's `wire()` method.
2. Store it as an instance variable in the agent's `__init__()`.
3. Call it in the appropriate agent method.
4. Update the container to pass the function to the agent.

### 4. Implement in the Destination
1. Insert the static helper methods into the destination capability class.
2. Import any required domain constants and Value Objects (`VO`) to support the helper logic in its new home.

### 5. Delete and Clean Up the Source
1. Remove the helper methods from the source capability file.
2. Clean up any unused imports (e.g., constants, typings, VOs) from the header of the source file to prevent Ruff lint warnings.
3. Update the contract interfaces:
   - Remove the abstract declaration of the helper from the old contract protocol.
   - Add the abstract declaration to the new contract protocol.

---

## Documentation and Classification Standards

To ensure clear traceability and accessibility boundaries, every method must include a simple, single-line classification comment placed directly **above** the `def` statement:
* **`# [Public] <description>`**: Concretely implements a contract protocol consumed by agent orchestrators or external modules.
* **`# [Helper] <description>`**: A context-aware static or private helper function used internally.
* **`# [Utility] <description>`**: A domain-agnostic, stateless mathematical or formatting tool.

**CRITICAL ORDERING RULE**: All `[Helper]` and `[Utility]` methods **MUST** be physically ordered **below** the `[Public]` methods within the class. This is non-negotiable. Any `[Helper]` or `[Utility]` method placed above a `[Public]` method is a violation.

Correct order:
```python
class MyCapability:
    @staticmethod
    # [Public] Implements protocol contract - called by agent
    def public_method_a() -> Result:
        ...

    @staticmethod
    # [Public] Implements protocol contract - called by agent
    def public_method_b() -> Result:
        ...

    @staticmethod
    # [Helper] Internal helper used by public methods
    def helper_method() -> Data:
        ...

    @staticmethod
    # [Utility] Stateless formatting tool
    def utility_method() -> str:
        ...
```

**WRONG** (violation):
```python
class MyCapability:
    @staticmethod
    # [Helper] This is WRONG - helper above public!
    def helper_method() -> Data:
        ...

    @staticmethod
    # [Public] This comes after helper - VIOLATION
    def public_method_a() -> Result:
        ...
```

---

### 6. Verify
1. Compile the modified Python files using `python -m py_compile` to catch any immediate syntax or import errors.
2. Run the test suite (`pytest`) to confirm that all tests pass and no regression occurs.
