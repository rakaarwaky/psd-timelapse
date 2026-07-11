---
name: "fix_aes201_aes406_dependency_inversion_surfaces"
description: "Enforce dependency inversion on surface entry points by ensuring they interact with domain logic strictly via aggregate contracts or DI containers."
---

# Dependency Inversion - Surfaces Layer Skill

This skill outlines how to refactor smart surfaces (CLI commands, web controllers, pages) to prevent them from importing infrastructure, capabilities, or agent orchestrator classes directly (AES201 and AES406 compliance).

## Workflow

### 1. Analysis
- **Check Imports**: Smart surfaces (e.g., `surface_scripting_command.py`) must only import `taxonomy_` types and the `contract_*_aggregate` facade. They are forbidden from importing `capabilities_` or `infrastructure_` directly.

### 2. Refactoring
1. **Reference Aggregate Contracts**: Update the surface class to accept a contract aggregate interface in its constructor (e.g., constructor takes `orchestrator: ScriptingAggregate` instead of concrete `ScriptingAgent`).
2. **Container Retrieval**: In bootstrap entry points, use the bootstrap DI container (`ServiceContainerAggregate` or local root container) to resolve the implementation and pass it to the surface constructor.
