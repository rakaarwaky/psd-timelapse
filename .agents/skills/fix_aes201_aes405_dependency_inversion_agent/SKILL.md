---
name: "fix_aes201_aes405_dependency_inversion_agent"
description: "Enforce dependency inversion on agent orchestrators by ensuring they coordinate subsystems via constructor dependency injection instead of direct imports."
---
# Dependency Inversion - Agent Layer Skill

This skill outlines how to refactor agent orchestrator classes to ensure they coordinate multiple subsystems without importing concrete classes directly (AES201 and AES405 compliance).

## Workflow

### 1. Analysis

- **Check Imports**: Inspect the agent file for imports referencing concrete adapter classes (e.g. `infrastructure_psdtools_adapter.py`) or capability classes directly.
- **Check State Assignment**: Ensure execution states are stateless or only assigned during initialization (`__init__`).

### 2. Refactoring

1. **Declare aggregate contract**: Ensure the agent class implements a method from aggregate class defined in the shared module (e.g. `contract_scripting_aggregate.py`).
2. **Constructor Injection**:
   - Refactor the agent's constructor (`__init__`) or a `wire` method to accept abstract Ports/Protocols as arguments instead of importing the concrete implementations directly.
   - Store these ports/protocols in private fields (e.g., `self._psd_input_port = psd_input_port`).
3. **Use Containers**: In the DI container (`root_*_container.py`), instantiate the concrete adapters/pipelines and inject them into the agent during bootstrap.
