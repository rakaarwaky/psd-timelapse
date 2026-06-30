---
trigger: always
description: "Single source of truth for PSD Timelapse. AES architecture, core mechanics, conventions, and agent instructions. Aligned with PRD v2.0.0."
---

# PSD Timelapse -- Agentic Engineering System (AES)

{% set PRD_VERSION = "2.0.0" %}
{% set SOURCE_OF_TRUTH = "PRD.md" %}
{% set ARCHITECTURE_MODEL = "Agent-Centric / Domain-Driven" %}

## CRITICAL INSTRUCTION

{% if action_required %}
  READ {{ SOURCE_OF_TRUTH }} ({{ relevant_section }})
  THEN execute within constraints defined below.
{% endif %}

Every action MUST reference this document. When ambiguity exists, PRD.md is the authority.
This document is the operational contract -- PRD.md is the strategic contract.

---

## Project Identity

```
INPUT  = *.psd (Adobe Photoshop layer tree)
OUTPUT = *.mp4 (H.264, 1920x1080, 30fps, CRF 18)
PURPOSE = Transform static PSD into cinematic process video.
```

Core Insight:
  Every PSD already contains the complete history in its layer structure.
  We do not record the process -- we reconstruct it.

---

## Workspace Structure

```
psd-timelapse/
├── modules/                  ← Python feature crates (AES 7-layer)
│   ├── shared/               ← Shared types across all features
│   │   └── src/
│   │       ├── common/       ← Types shared across ALL features
│   │       ├── scripting/    ← Shared types for scripting feature
│   │       ├── animator/     ← Shared types for animator feature
│   │       ├── compositor/   ← Shared types for compositor feature
│   │       ├── rendering/    ← Shared types for rendering feature
│   │       ├── system/       ← Shared types for system feature
│   │       ├── cli/          ← Shared types for CLI
│   │       ├── mcp/          ← Shared types for MCP
│   │       └── api/          ← Shared types for API
│   ├── scripting/            ← PSD analysis, manifest generation
│   ├── animator/             ← Animation, motion paths, timelines
│   ├── compositor/           ← Layer compositing, blend modes
│   ├── rendering/            ← Video encoding, FFmpeg pipeline
│   ├── system/               ← I/O, config, events, persistence
│   ├── cli/                  ← CLI entry point
│   ├── mcp/                  ← MCP server
│   └── api/                  ← REST API (FastAPI)
├── packages/                 ← TypeScript/Vue 3 packages
│   ├── client-web/           ← Frontend dashboard (Vue 3 + Vite)
│   └── dev-web/              ← Dev dashboard (Vue 3)
├── archive/                  ← Legacy Python code (reference only)
└── MIGRATION_RUST.md         ← AES migration guide
```

---

## Architecture: Seven Layers

| Layer | Prefix | Role | Question |
|-------|--------|------|----------|
| root | `root_` | DI wiring, entry points | "How does it start?" |
| surface | `surface_` | CLI commands, API routes | "How does it connect?" |
| agent | `agent_` | Orchestrators, pipelines | "How does it live?" |
| capabilities | `capabilities_` | Business logic | "How does it think?" |
| infrastructure | `infrastructure_` | Adapters, tool wrappers | "What does it use?" |
| contract | `contract_` | Port/Protocol/Aggregate | "How do they agree?" |
| taxonomy | `taxonomy_` | VOs, entities, errors | "What does it know?" |

Import direction: surface → agent → capabilities/infrastructure → contract → taxonomy.

---

## Capability Pipeline

```
PSD --> [Scripting] --> [Animator] --> [Compositor] --> [Rendering] --> MP4
          planning       motion        assembly         encoding
```

| Capability | Input | Output | Key Operations |
|------------|-------|--------|----------------|
| Scripting | PSD layer tree | Timeline + Actions | Layer analysis, classification, sequencing |
| Animator | Timeline | AnimationStates | Bezier paths, keyframe interpolation |
| Compositor | AnimationStates | FrameBuffer[] | Layer blending, cursor overlay, transforms |
| Rendering | FrameBuffer[] | .mp4 file | FFmpeg encoding, codec config |
| System | *(cross-cutting)* | *(utilities)* | I/O, events, manifest, config |

---

## Core Mechanics

### World-Camera-Viewport Model

Three coordinate spaces for camera movement and multi-resolution output:

| Entity | Description | Coordinates |
|--------|-------------|-------------|
| World | Absolute 2D canvas, origin (0,0) top-left | PSD canvas coordinates |
| Camera | Virtual eye: Pan (translate) + Zoom (scale) | camera_x = world_x - position.x |
| Viewport | Fixed resolution output (e.g. 1920x1080) | viewport_x = camera_x * zoom * ratio |

### Motion System (Cubic Bezier)

All movement uses Cubic Bezier curves:

```
B(t) = (1-t)^3 * P0 + 3*(1-t)^2 * t * P1 + 3*(1-t) * t^2 * P2 + t^3 * P3
```

| Easing | Handle Pattern | Use Case |
|--------|---------------|----------|
| Ease-In | P1 near P0 | Gradual acceleration |
| Ease-Out | P2 near P3 | Gradual deceleration |
| Ease-In-Out | Both handles inward | Natural human movement (default) |
| Linear | Handles evenly spaced | Mechanical / constant speed |

### Animation Types

- **brush_stroke**: Pixel-by-pixel reveal via mask sampling with simulated pressure
- **drag**: Layer repositioning with Bezier-smoothed paths
- **camera**: Pan and zoom with agent-controlled motion paths

### Compositing Pipeline

```
Background → Layer Stack (blend + opacity) → Blend Engine → Cursor Overlay → UI Overlay → FrameBuffer (RGBA)
```

### Blend Modes

| Category | Modes |
|----------|-------|
| Normal | Normal, Dissolve |
| Darken | Darken, Multiply, Color Burn, Linear Burn |
| Lighten | Lighten, Screen, Color Dodge, Linear Dodge |
| Contrast | Overlay, Soft Light, Hard Light, Vivid Light |
| Inversion | Difference, Exclusion, Subtract, Divide |
| Component | Hue, Saturation, Color, Luminosity |

### Output Specifications

```
resolution:   1920 x 1080
frame_rate:   30 FPS
codec:        H.264
quality:      CRF 18
pixel_format: yuv420p
```

---

## Module Details

### shared (`modules/shared/`)
Types shared across all feature modules. Organized by feature subfolder.

- `common/` — base VOs, entities, errors, events, contract ports
- `{feature}/` — feature-specific shared types (taxonomy/contract only)

### scripting (`modules/scripting/`)
PSD analysis, layer classification, timeline generation, narrative planning.

- Layer classifier: analyze PSD hierarchy, classify layer types
- Timeline generator: create action sequences, calculate durations
- Narrative planner: AI-driven story decisions
- Manifest generator: output action manifest for downstream

### animator (`modules/animator/`)
Motion paths, keyframe interpolation, animation types.

- Bezier engine: cubic bezier curves for all motion
- Brush stroke: pixel-by-pixel reveal with pressure simulation
- Drag animation: layer repositioning with smoothed paths
- Camera director: pan/zoom with agent-controlled paths
- Temporal orchestrator: timeline state management

### compositor (`modules/compositor/`)
Frame assembly, layer blending, cursor rendering.

- Blend engine: all Photoshop blend modes
- Layer ordering: z-index, visibility, opacity
- Cursor overlay: brush/drag cursor rendering
- Viewport framing: camera-to-viewport transforms
- Frame compositor: assemble final RGBA frame

### rendering (`modules/rendering/`)
Video encoding, render loops, FFmpeg pipeline.

- FFmpeg adapter: H.264/H.265 encoding
- GPU strategy: CUDA-based rendering (optional)
- CPU strategy: pure Python fallback
- Render orchestrator: coordinate render pipeline
- Progress emitter: real-time progress updates

### system (`modules/system/`)
Cross-cutting infrastructure concerns.

- Config management: settings, environment
- Persistence: database, file storage
- Messaging: event bus, pub/sub
- Filesystem: I/O operations
- Scheduling: job queue, workers

### cli (`modules/cli/`)
Command-line interface entry point.

- CLI commands: render, analyze, validate
- Root entry: application bootstrap

### mcp (`modules/mcp/`)
Model Context Protocol server for AI integration.

- MCP tools: PSD analysis, render control
- MCP resources: project data, templates
- MCP prompts: guided workflows

### api (`modules/api/`)
REST API and WebSocket for web dashboard.

- API routes: job management, progress
- WebSocket: real-time updates
- Auth: JWT authentication
- Storage: file upload/download

---

## Taxonomy Structure

Taxonomy is the strategic truth layer. No runtime logic allowed.

```
modules/shared/src/
  common/           ← base VOs, entities, errors, events
  {feature}/        ← feature-specific taxonomy types
```

### Taxonomy Lean Rule (ENFORCED)

```
IF file starts with "taxonomy_" THEN:
  ALLOWED:
    - __post_init__, @property, dunder methods
    - to_dict / from_dict (lightweight serialization)
    - validate / validate_invariant (invariant guards)
    - Protocol / ABC signatures (body = pass | ... | raise NotImplementedError)

  FORBIDDEN:
    - free functions (def / async def outside class)
    - runtime methods (parsing, interpolation, decision, orchestration, IO)
```

### Taxonomy vs Capability

```
Taxonomy     = Constitution  (what exists, what is true)
               Logic: Boolean, Propositional, Modal, Bitwise only

Capability   = Workforce     (what does the work)
               Logic: all types permitted

Analogy:     Taxonomy = Menu.  Capability = Kitchen.
```

---

## Naming Conventions

### File Naming Pattern

```
[layer]_[concept]_[suffix].py
```

Examples:
- `taxonomy_layer_vo.py` — Layer value object
- `contract_psd_port.py` — PSD parsing port interface
- `capabilities_layer_classifier.py` — Layer classification logic
- `infrastructure_ffmpeg_adapter.py` — FFmpeg adapter
- `agent_scripting_orchestrator.py` — Scripting orchestrator
- `surface_cli_command.py` — CLI command handler
- `root_cli_entry.py` — CLI entry point

### Rules

1. **No Abbreviations** — `authentication`, not `auth`
2. **Flat Structure** — All `.py` at one level within module
3. **AES Prefix** — File must start with layer prefix
4. **Semantic Grouping** — Group by business purpose

---

## Design Principles

1. **Agent-Centric** — System modeled as autonomous agent, not passive tool
2. **Flat Over Nested** — All Python files at one level within each domain
3. **Taxonomy First** — Ubiquitous language defined first. Code speaks domain language
4. **Ports Over Dependencies** — Zero external imports in capabilities. All via Port interfaces
5. **Narrative Over Mechanical** — Agent tells a story, not just shows layers
6. **Vertical Slicing** — Everything a capability needs in one cohesive module
7. **Functional Value Stream** — Code only has value if it transforms Input to Output

---

## Execution

### Entry Points

```bash
# CLI
python -m modules.cli

# API
uvicorn modules.api.src.main:app --reload

# MCP
python -m modules.mcp.src.mcp_server
```

### Tests

```bash
# Per module
cd modules/scripting && pytest

# All modules
pytest modules/

# Frontend
cd packages/client-web && npm test
```

### Linting

```bash
# AES compliance
lint-arwaky-cli check modules/

# Python linting
ruff check modules/ && mypy modules/
```

---

## Important Paths

| Purpose | Path |
|---------|------|
| Source Code | `modules/` |
| Shared Types | `modules/shared/src/` |
| Scripting | `modules/scripting/src/` |
| Animator | `modules/animator/src/` |
| Compositor | `modules/compositor/src/` |
| Rendering | `modules/rendering/src/` |
| System | `modules/system/src/` |
| CLI | `modules/cli/src/` |
| MCP | `modules/mcp/src/` |
| API | `modules/api/src/` |
| Frontend | `packages/client-web/` |
| Dev Dashboard | `packages/dev-web/` |
| Legacy Code | `archive/` |
| Documentation | `docs/` |
| Scripts | `scripts/` |

---

## Technology Stack

| Category | Technology | Purpose |
|----------|-----------|---------|
| Language | Python >= 3.9 | Core runtime |
| PSD Parsing | psd-tools | Adobe PSD file reading |
| Numerics | numpy | Array math, image buffers |
| Video | ffmpeg-python + FFmpeg | Video encoding |
| Web API | FastAPI + Uvicorn | REST API and WebSocket |
| Database | SQLAlchemy | Database ORM |
| CLI | Rich + Click | Terminal UI |
| Frontend | Vue 3 + TypeScript | Web dashboard |
| Build | pyproject.toml | Per-module builds |
| Linting | lint-arwaky-cli | AES compliance |

---

## Architecture Philosophy

### Four Crises AES Solves

| Crisis | Problem | Solution |
|--------|---------|----------|
| Economic | Zombie code accumulates as dead inventory | Functional Orphan Detection — code not touching a Surface is Dead Stock |
| Cognitive | Layered architecture explodes context windows | Vertical Slicing + Flat Structure — everything in one place |
| Structural | Architecture diagrams lie as implementation drifts | Executable Architecture — Taxonomy is enforced code |
| Authority | AI generates code faster than humans can review | Surface-Based Governance — verify behaviors at Input/Output |

### Economic Model

```
Code State              Economic Role             Analogy
---------------------   ---------------------     -----------
Static in modules/      Inventory (Cost Center)   Unsold stock
Running in production   Service (Profit Center)   Revenue stream
Orchestration           Marketplace               Supply-demand matching
```

---

*AGENT.md — Aligned with PRD {{ PRD_VERSION }} — Single source of truth for agent operations.*
*Architect: Raka Arwaky — Vision, Architecture, Authority.*
