---
name: "refactoring_dependency_inversion"
description: "Enforce strict dependency inversion by extracting Ports/Protocols interfaces to the contract layer and injecting concrete classes."
---

# Dependency Inversion Refactoring Skill

This skill outlines how to decouple orchestrator/surface classes from concrete infrastructure or capability implementations using abstract contracts and dependency injection.

## Steps

1. **Identify Direct Imports**: Find imports of concrete adapter (`infrastructure_*_adapter.py`) or capability classes from within agent orchestrators or surface commands.
2. **Define/Ensure Contract Port/Protocol**:
   - Outbound dependencies (infrastructure, database, local disk) must be defined as abstract Port classes (inheriting from `ABC` with `@abstractmethod`) in `modules/shared/src/<domain>/contract_*_port.py`.
   - Inbound dependencies (capabilities, business pipelines) must be defined as abstract Protocol classes in `modules/shared/src/<domain>/contract_*_protocol.py`.
3. **Implement Interfaces**: Ensure concrete classes inherit from their respective ports/protocols.
4. **Implement Dependency Injection**:
   - Refactor consumers (agents/surfaces) to accept the port/protocol types in their constructor (`__init__`) and store them as private fields.
   - Update the DI container (`root_*_container.py`) to instantiate the concrete infrastructure/capability classes and inject them into the consumer classes.
