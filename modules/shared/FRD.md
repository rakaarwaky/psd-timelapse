# Shared Module — Feature Requirements Document

**Status:** Ready for Implementation
**Architecture:** Agentic Engineering System (AES)

---

## 1. Overview

### 1.1 Context
The Shared module contains cross-cutting domain types used by all feature modules. It defines the ubiquitous language for the entire system.

### 1.2 Responsibilities
*   Define base Value Objects (Layer, Bounds, Document)
*   Define base Entities (World, Camera)
*   Define cross-cutting Contracts (Ports, Protocols)
*   Define shared Events and Errors
*   Define feature-specific shared types

### 1.3 Ownership Boundaries

| Action | Owner |
| :--- | :--- |
| **Domain types** | **shared** |
| Business logic | feature modules |
| Infrastructure | feature modules |

---

## 2. Domain Model

### 2.1 Common Structures (All Modules)

| Structure | Attributes | Used By |
| :--- | :--- | :--- |
| **Layer** | `id`, `name`, `bounds`, `opacity`, `visibility`, `z_index` | all |
| **Bounds** | `x`, `y`, `width`, `height` | all |
| **Document** | `canvas_width`, `canvas_height`, `layers` | all |
| **World** | `id`, `width`, `height`, `scene` | animator, compositor |
| **Camera** | `position`, `zoom`, `focus` | animator, compositor |

### 2.2 Feature-Specific Shared Types

**Scripting:**
- Narrative, Temperament, Timeline structures

**Animator:**
- Motion Path, Keyframe, Animation State structures

**Compositor:**
- Blend Mode, Cursor State, Viewport structures

**Rendering:**
- Render Config, Progress Event structures

**System:**
- Config, Event, Job structures

### 2.3 Constants

**Common:** `DEFAULT_FPS`, `DEFAULT_WIDTH`, `DEFAULT_HEIGHT`

---

## 3. Contracts

### 3.1 Common Ports (Outbound)
*   **Filesystem Port:** Read/write files
*   **Database Port:** CRUD operations
*   **Message Port:** Pub/sub events
*   **Image Processing Port:** Pixel operations
*   **Video Port:** Frame encoding
*   **Telemetry Port:** Metrics logging

### 3.2 Feature-Specific Protocols (Inbound)

**Scripting:** Layer Classifier, Layer Analyzer, Narrative Resolver, Timeline Builder

**Animator:** Motion Generator, Keyframe Interpolator, Camera Director

**Compositor:** Layer Compositor, Cursor Renderer, Viewport Transform

**Rendering:** Frame Provider, Progress Reporter

### 3.3 Aggregates

Each feature module defines its own aggregate in its local contract layer.

---

## 4. Functional Requirements

### 4.1 Type Definitions
*   FR 1.1: All VOs are immutable (frozen dataclasses)
*   FR 1.2: All Entities have unique IDs
*   FR 1.3: All Events are immutable snapshots
*   FR 1.4: All Errors carry error codes

### 4.2 Contract Definitions
*   FR 2.1: Ports define outbound interfaces
*   FR 2.2: Protocols define inbound interfaces
*   FR 2.3: No implementation logic in contracts

### 4.3 Feature-Specific Types
*   FR 3.1: Each feature has its own shared types subfolder
*   FR 3.2: Feature types only import from common types

---

## 5. Output Flow

```
Shared Module → provides types → All Feature Modules
```

---

## 6. AES Compliance

### 6.1 Naming (AES101/AES102)
*   Pattern: `[layer]_[concept]_[suffix]`
*   Taxonomy: `_vo`, `_entity`, `_error`, `_event`, `_constant`
*   Contract: `_port`, `_protocol`, `_aggregate`

### 6.2 Imports (AES201)
```
taxonomy_*     → taxonomy_* only
contract_*     → taxonomy_*, contract_*
```

### 6.3 Location
```
modules/shared/src/common/      → Cross-cutting types
modules/shared/src/{feature}/   → Feature-specific shared types
```

---

## 7. Non-Functional Requirements

| ID | Requirement |
| :--- | :--- |
| NFR-1 | Zero runtime dependencies |
| NFR-2 | Zero side effects |
| NFR-3 | Pure data definitions only |

---

## 8. Error Handling

| Scenario | Handling |
| :--- | :--- |
| Circular import | Restructure to break cycle |
| Missing type | Add to appropriate taxonomy file |

---

## 9. Acceptance Criteria

*   AC-1: Zero business logic in shared module
*   AC-2: All VOs are immutable
*   AC-3: All contracts have no implementation
*   AC-4: Feature types don't import from other features
*   AC-5: Common types are used by 2+ modules

## See Also

| Document | Role |
|----------|------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, shared types organization, dependency direction |
| [RULES_AES.md](RULES_AES.md) | Naming conventions (AES101/AES102), import boundaries (AES201), role rules (AES401/AES402) |
