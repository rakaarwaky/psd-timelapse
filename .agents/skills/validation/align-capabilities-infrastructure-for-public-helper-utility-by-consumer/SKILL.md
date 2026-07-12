---
name: align-capabilities-infrastructure-for-public-helper-utility-by-consumer
description: "Reorganize and classify methods in capabilities and infrastructure modules as Public, Helper, or Utility based on whether they SHOULD be called by the agent orchestrator."
---

# Aligning Capabilities & Infrastructure for Public/Helper/Utility by Consumer

This skill guides the classification and refactoring of methods within capabilities (`capabilities_*.py`) and infrastructure (`infrastructure_*.py`) modules. Both are peer layers in AES architecture.

---

## CRITICAL: Public vs Helper vs Utility Determination

**The question is NOT "is this method currently called by the agent?"**
**The question IS "should this method be called by the agent?"**

You MUST reason about whether each method SHOULD be part of the agent's workflow, not just whether it currently IS.

### Classification Rules

- **[Public]**: Method that SHOULD be called by the agent orchestrator as part of its core workflow.
- **[Helper]**: Method that supports a Public method (called indirectly through a Public method).
- **[Utility]**: Stateless, domain-agnostic mathematical or formatting tool.

### Reasoning Process

For each method, ask:

1. **What does this method do?** (Understand its purpose)
2. **Is it part of the agent's core workflow?** (Parse → Classify → Analyze → Plan → Timeline → Manifest)
3. **Should the agent call this directly?** (Not "does it currently", but "should it")
4. **If not directly, does it support a method that should be called?** (Helper)

### 3 Possibilities When Method Not Currently Called by Agent

1. **Should be wired**: Method SHOULD be part of agent workflow but hasn't been injected yet. → **Wire it to the agent.**
2. **Actually a Helper**: Method supports another Public method. → **Classify as [Helper].**
3. **Truly unused**: Method doesn't support any Public method and isn't needed. → **Remove it.**

---

## Naming Convention: Redundancy Check

**CRITICAL**: When renaming files, check for **semantic redundancy** in the name.

- `capabilities_validation_validator.py` = REDUNDANT ("validation" + "validator")
- `capabilities_psd_validator.py` = CORRECT (no redundancy)

Rule: The concept (middle name) and suffix must NOT have overlapping meaning.

---

## Workflow Steps

### 1. Audit and Understand Each Method
When analyzing a capability or infrastructure file:
1. List all methods in the file.
2. For each method, explain what it does (purpose, input, output).
3. Reason about whether it SHOULD be called by the agent.

### 2. Classify Based on Reasoning
- **[Public]**: Method SHOULD be called by agent (core workflow).
- **[Helper]**: Method supports a Public method.
- **[Utility]**: Stateless, domain-agnostic tool.

### 3. Check for Redundancy Based on Concerns

**CRITICAL**: After classifying all methods, check if multiple [Public] methods in the same file have the **same concern**.

**Rule**: If multiple [Public] methods solve the same problem (same concern), **consolidate them into one**. If they solve different problems (different concerns), **keep them separate**.

#### How to Determine Concern

Ask for each method: **"What problem does this method solve?"**

- Same concern = same problem being solved
- Different concern = different problem being solved

#### Consolidation Example

```python
# BEFORE: 3 methods with SAME concern (classification)
def classify_layer(layer) -> ClassificationResult: ...      # single
def classify_all_layers(layers) -> dict: ...                 # batch
def classify(document) -> LayerCollectionVO: ...             # batch with document

# AFTER: 1 method (batch can be done by caller)
def classify_layer(layer) -> ClassificationResult: ...       # keep this one
```

#### Keep Separate Example

```python
# DIFFERENT concerns - keep both
def classify_layer(layer) -> ClassificationResult: ...    # concern: classification
def analyze_layer(layer, w, h) -> LayerAnalysis: ...      # concern: analysis
```

#### Redundancy Check Questions

For each pair of [Public] methods in the same file:
1. Do they solve the same problem?
2. Does one do what the other does, just with different input/output?
3. Can the batch version be replaced by caller looping the single version?

If YES to any → consolidate (keep the most useful one, remove others).

---

## Consolidation Pattern: Single + Batch in One Method

**Rule**: When you have single and batch versions of the same operation, consolidate them into ONE method that handles both.

### How to Implement

Use type checking to detect single vs batch input:

```python
@staticmethod
def process_item(item_or_items):
    # Single item
    if isinstance(item_or_items, SomeType):
        return process_single(item_or_items)

    # Batch items
    elif isinstance(item_or_items, list):
        return [process_single(item) for item in item_or_items]
```

### Example

```python
# BEFORE: 2 methods
def classify_layer(layer) -> ClassificationResult: ...     # single
def classify_all_layers(layers) -> list[ClassificationResult]: ...  # batch

# AFTER: 1 method handles both
@staticmethod
def classify_layer(layer_or_layers):
    # Single layer
    if isinstance(layer_or_layers, VisualLayer):
        return ClassificationResult(...)

    # Batch layers
    elif isinstance(layer_or_layers, list):
        return [LayerPipeline.classify_layer(layer) for layer in layer_or_layers]
```

### Usage

```python
# Single
result = LayerPipeline.classify_layer(layer)

# Batch
results = LayerPipeline.classify_layer([layer1, layer2, layer3])
```

### 3. Wire Public Methods to Agent
If a method is determined to be Public but not yet wired:
1. Add the method as a parameter in the agent's `wire()` method.
2. Store it as an instance variable in the agent's `__init__()`.
3. Call it in the appropriate agent method.
4. Update the container to pass the method to the agent.

### 4. Order Methods Correctly

**CRITICAL ORDERING RULE**: All `[Helper]` and `[Utility]` methods **MUST** be physically ordered **below** the `[Public]` methods within the class. This is non-negotiable. Any `[Helper]` or `[Utility]` method placed above a `[Public]` method is a violation.

**CRITICAL COMMENT RULE**: Classification comment **MUST** be placed directly above `@staticmethod` decorator (if present), or directly above `def` if no decorator.

Correct order:
```python
class MyCapability:
    # [Public] Called by agent
    @staticmethod
    def public_method_a() -> Result:
        ...

    # [Public] Called by agent
    @staticmethod
    def public_method_b() -> Result:
        ...

    # [Helper] Supports public methods
    @staticmethod
    def helper_method() -> Data:
        ...

    # [Utility] Stateless tool
    @staticmethod
    def utility_method() -> str:
        ...
```

**WRONG** (violation):
```python
class MyCapability:
    # [Helper] WRONG - helper above public!
    @staticmethod
    def helper_method() -> Data:
        ...

    # [Public] Comes after helper - VIOLATION
    @staticmethod
    def public_method_a() -> Result:
        ...
```

### 5. Add Classification Comments
Every method must have a classification comment directly above the `@staticmethod` decorator (if present), or directly above `def` if no decorator:

With `@staticmethod`:
```python
# [Public] Description of what this method does
@staticmethod
def public_method() -> Result:
    ...
```

Without decorator:
```python
# [Public] Description of what this method does
def public_method(self) -> Result:
    ...
```

### 6. Verify
1. Compile the modified Python files using `python -m py_compile`.
2. Run the test suite (`pytest`) to confirm no regression.

---

## Example

```python
class LayerPipeline:
    # --- Public (core workflow) ---

    # [Public] Classifies a VisualLayer into categories
    @staticmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult:
        # ... classification logic
        ...

    # [Public] Analyzes physical properties of a layer
    @staticmethod
    def analyze_layer(layer: LayerEntity, width: int, height: int) -> LayerAnalysis:
        orientation = LayerPipeline.get_orientation(layer)
        duration = LayerPipeline.calculate_duration(layer, width, height)
        # ...
        ...

    # --- Helpers (support Public methods) ---

    # [Helper] Determines physical orientation from bounds
    @staticmethod
    def get_orientation(layer: LayerEntity) -> Orientation:
        ...

    # [Helper] Calculates animation duration based on size
    @staticmethod
    def calculate_duration(layer: LayerEntity, width: int, height: int) -> float:
        ...
```

**Key points:**
- `classify_layer` and `analyze_layer` are [Public] because agent SHOULD call them.
- `get_orientation` and `calculate_duration` are [Helper] because they support `analyze_layer`.
- [Public] methods are above [Helper] methods.
