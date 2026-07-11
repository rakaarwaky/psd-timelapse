---
name: "fix_aes201_surface_import_enforcement"
description: "Prevent smart surfaces from importing concrete infrastructure, capabilities, or agent classes directly — they must use aggregate contracts via DI."
---

# Surface Import Enforcement

This skill outlines how to refactor smart surfaces (CLI commands, web controllers, pages) to prevent them from importing infrastructure, capabilities, or agent orchestrator classes directly (AES201 and AES406 compliance).

## Workflow

### 1. Analysis
- **Check Imports**: Smart surfaces (e.g., `surface_scripting_command.py`) must only import `taxonomy_` types and the `contract_*_aggregate` facade. They are forbidden from importing `capabilities_` or `infrastructure_` directly.

### 2. Refactoring
1. **Reference Aggregate Contracts**: Update the surface class to accept a contract aggregate interface in its constructor (e.g., constructor takes `orchestrator: ScriptingAggregate` instead of concrete `ScriptingAgent`).
2. **Container Retrieval**: In bootstrap entry points, use the bootstrap DI container (`ServiceContainerAggregate` or local root container) to resolve the implementation and pass it to the surface constructor.
