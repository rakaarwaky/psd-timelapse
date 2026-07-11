---
name: "fix_aes403_aes404_protocol_implementation"
description: "Implement nominal interface contracts in concrete capability, infrastructure, or agent classes by inheriting from shared ABCs/Protocols."
---

# Protocol Implementation Refactoring Skill

This skill explains how to align concrete implementation classes with their abstract contracts defined in the shared module.

## Steps

1. **Locate Shared Protocols**: Identify abstract base classes (`ABC` with `@abstractmethod`) in `modules/shared/src/` (e.g. `LayerClassifierProtocol`, `TimelineBuilderProtocol`).
2. **Inherit from Protocols**: Modify the class signature of the concrete implementation class to inherit from the shared protocol(s) (e.g., `class LayerPipeline(LayerClassifierProtocol, LayerAnalyzerProtocol):`).
3. **Implement Abstract Methods**: Add the concrete method implementations in the subclass (e.g. implementing `classify(self, document: DocumentEntity) -> LayerCollectionVO` in `LayerPipeline`).
4. **Delete Concrete Contract Files**: Scan for local `contract_` files containing concrete code or helpers. Relocate their implementation logic to capability or shared taxonomy files, and delete the concrete contract file.
