# Agentic Engineering System (AES) — PRD

> **PSD Timelapse Engine** v2.0.0 — Transform static Photoshop files into cinematic process videos. Automatically. Autonomously. At scale.
>
> **Python** >= 3.9 · **Architecture**: Agent-Centric / Domain-Driven · **Input**: `.psd` · **Output**: MP4

---

## 1. Product Vision

### Problem

Creative professionals need to showcase their process but current solutions (screen recording, manual editing, built-in timelapse, post-production VFX) are expensive, slow, fragile, and don't scale.

### Core Insight

> Every PSD file already contains the **complete history** of a design in its layer structure. **We don't need to record the process — we can reconstruct it.**

### Vision

**"Upload a PSD. Get a cinematic timelapse. No recording, no editing, no compromise."**

### Target Users

| Persona | Goal | Key Requirement |
|---------|------|-----------------|
| Freelance Designer | Impress clients | Quick turnaround, professional |
| Art Director | Showcase team process | Batch processing, consistency |
| Digital Artist | Build social media | Cinematic quality, camera effects |
| Design Educator | Create tutorials | Accurate ordering, annotations |
| Studio Manager | Automate pipeline | API integration, job queuing |

### Key Differentiators

1. **Narrative Intelligence** — Uses `DesignNarrative` model with narrative decisions, not just layer replay
2. **Temperament System** — `AlgorithmicTemperament` profiles add human-like variation in speed, hesitation
3. **Camera Direction** — Automated camera with zoom, pan, frame composition
4. **Brush Simulation** — Pixel-by-pixel revelation, not simple opacity fades

---

## 2. System Architecture

### Workspace Structure

```
psd-timelapse/
├── modules/                  ← Python feature crates (AES 7-layer)
│   ├── shared/               ← Shared types across all features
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
└── archive/                  ← Legacy Python code (reference only)
```

### The Seven Layers

| Layer | Prefix | Role | Analogy |
|-------|--------|------|---------|
| **root** | `root_` | DI wiring, entry points | Heartbeat |
| **surface** | `surface_` | CLI commands, API routes | Senses & speech |
| **agent** | `agent_` | Orchestrators, pipelines | Brain stem |
| **capabilities** | `capabilities_` | Business logic | Cognitive organs |
| **infrastructure** | `infrastructure_` | Adapters, tool wrappers | Body & utilities |
| **contract** | `contract_` | Port/Protocol/Aggregate | Constitution |
| **taxonomy** | `taxonomy_` | VOs, entities, errors | DNA |

Import direction: `surface` → `agent` → `capabilities` / `infrastructure` → `contract` → `taxonomy`.

### The Capability Pipeline

```
PSD → [Scripting] → [Animator] → [Compositor] → [Rendering] → MP4
       planning      motion       assembly        encoding
```

| Capability | Input | Output | Key Operations |
|------------|-------|--------|----------------|
| **Scripting** | PSD layer tree | Timeline + Actions | Layer analysis, classification, sequencing |
| **Animator** | Timeline | AnimationStates | Bezier paths, keyframe interpolation |
| **Compositor** | AnimationStates | FrameBuffer[] | Layer blending, cursor overlay, transforms |
| **Rendering** | FrameBuffer[] | .mp4 file | FFmpeg encoding, codec config |
| **System** | *(cross-cutting)* | *(utilities)* | I/O, events, manifest, config |

### Upload & Forget Pipeline

```
User → Surface (API) → Agent → Scripting → Animator → Compositor → Rendering → Surface → User
```

---

## 3. Core Mechanics

### World-Camera-Viewport Model

Three distinct coordinate spaces for complex camera movement and multi-resolution output:

| Entity | Description | Coordinates |
|--------|-------------|-------------|
| **World** | Absolute 2D canvas, origin (0,0) top-left | PSD canvas coordinates |
| **Camera** | Virtual eye — Pan (translate) + Zoom (scale) via Bezier | `camera_x = world_x - camera.position.x` |
| **Viewport** | Fixed resolution output frame (e.g. 1920x1080) | `viewport_x = camera_x * zoom * (vw/ww)` |

### Motion System

All movement uses **Cubic Bezier curves**: `B(t) = (1-t)^3*P0 + 3*(1-t)^2*t*P1 + 3*(1-t)*t^2*P2 + t^3*P3`

| Easing | Handle Pattern | Use Case |
|--------|---------------|----------|
| Ease-In | P1 near P0 | Gradual acceleration |
| Ease-Out | P2 near P3 | Gradual deceleration |
| Ease-In-Out | Both handles inward | Natural human movement (default) |
| Linear | Handles evenly spaced | Mechanical/constant speed |

### Animation Types

- **Brush Stroke**: Pixel-by-pixel reveal via mask sampling with simulated pressure
- **Drag**: Layer repositioning with Bezier-smoothed paths
- **Camera**: Pan and zoom with agent-controlled motion paths

### Compositing Pipeline

```
Background → Layer Stack (blend + opacity) → Blend Engine → Cursor Overlay → UI Overlay → FrameBuffer (RGBA)
```

### Blend Modes Supported

| Category | Modes |
|----------|-------|
| Normal | Normal, Dissolve |
| Darken | Darken, Multiply, Color Burn, Linear Burn |
| Lighten | Lighten, Screen, Color Dodge, Linear Dodge |
| Contrast | Overlay, Soft Light, Hard Light, Vivid Light |
| Inversion | Difference, Exclusion, Subtract, Divide |
| Component | Hue, Saturation, Color, Luminosity |

### Output Specifications

| Parameter | Default |
|-----------|---------|
| Resolution | 1920 x 1080 |
| Frame Rate | 30 FPS |
| Codec | H.264 |
| Quality | CRF 18 |
| Pixel Format | yuv420p |

---

## 4. Technology Stack

| Category | Technology | Purpose |
|----------|-----------|---------|
| **Language** | Python >= 3.9 | Core runtime |
| **PSD Parsing** | `psd-tools` | Adobe PSD file reading |
| **Numerics** | `numpy` | Array math, image buffers |
| **Video** | `ffmpeg-python` + FFmpeg | Video encoding |
| **Web API** | FastAPI + Uvicorn | REST API and WebSocket |
| **Database** | SQLAlchemy | Database ORM |
| **CLI** | Rich + Click | Terminal UI |
| **Frontend** | Vue 3 + TypeScript | Web dashboard |
| **Build** | pyproject.toml | Per-module builds |
| **Linting** | lint-arwaky-cli | AES compliance |

---

## 5. Design Principles

| # | Principle | Description |
|---|-----------|-------------|
| 1 | **Agent-Centric** | System modeled as autonomous agent, not passive tool |
| 2 | **Flat Over Nested** | All Python files at one level within each module |
| 3 | **Taxonomy First** | Ubiquitous language defined first. Code speaks domain language |
| 4 | **Ports Over Dependencies** | Zero external imports in capabilities. All via Port interfaces |
| 5 | **Narrative Over Mechanical** | Agent tells a story, not just shows layers |
| 6 | **Vertical Slicing** | Everything a capability needs in one cohesive module |
| 7 | **Functional Value Stream** | Code only has value if it transforms Input to Output |

---

## 6. Governance & Standards

### Naming Rules

1. **No Abbreviations** — `authentication` not `auth`
2. **Flat Structure** — All `.py` files at one level within module
3. **AES Prefix** — File must start with layer prefix (`taxonomy_`, `contract_`, etc.)
4. **Semantic Grouping** — Group by business purpose, not technical type

### File Naming Pattern: `[layer]_[concept]_[suffix].py`

| Layer | Pattern | Example |
|-------|---------|---------|
| taxonomy | `taxonomy_[concept]_vo` | `taxonomy_layer_vo.py` |
| contract | `contract_[concept]_port` | `contract_psd_port.py` |
| capabilities | `capabilities_[concept]_checker` | `capabilities_layer_classifier.py` |
| infrastructure | `infrastructure_[concept]_adapter` | `infrastructure_ffmpeg_adapter.py` |
| agent | `agent_[concept]_orchestrator` | `agent_scripting_orchestrator.py` |
| surface | `surface_[concept]_command` | `surface_cli_command.py` |
| root | `root_[concept]_entry` | `root_cli_entry.py` |

### Taxonomy vs. Capability

- **Taxonomy = Constitution** (what exists, what is true). Boolean, Propositional, Modal, Bitwise logic only
- **Capability = Workforce** (what does the work). All logic types permitted
- **Menu vs. Kitchen**: Taxonomy defines the menu. Capability is the kitchen.

---

## 7. Architecture Philosophy

### 4 Crises AES Solves

| Crisis | Problem | Solution |
|--------|---------|----------|
| **Economic** | Zombie code accumulates as dead inventory | Functional Orphan Detection — code not touching a Surface is "Dead Stock" |
| **Cognitive** | Layered architecture explodes context windows | Vertical Slicing + Flat Structure — everything in one place |
| **Structural** | Architecture diagrams lie as implementation drifts | Executable Architecture — Taxonomy is enforced code |
| **Authority** | AI generates code faster than humans can review | Surface-Based Governance — verify behaviors at Input/Output |

### Economic Metaphor

> "Code is inventory. Running code is service. Orchestration is marketplace."

| Code State | Economic Role | Analogy |
|------------|--------------|---------|
| Static in `modules/` | **Inventory** (Cost Center) | Unsold stock |
| Running in production | **Service** (Profit Center) | Revenue stream |
| Orchestration | **Marketplace** | Supply-demand matching |

---

## 8. Feature Matrix

### Core Features

| Feature |
|---------|
| PSD Layer Analysis |
| Timeline Generation |
| Camera Pan & Zoom |
| Layer Blending (all modes) |
| REST API |
| Batch Processing |
| Custom Themes |
| Brush Stroke Simulation |
| Drag Animation |
| Cursor Simulation |
| MP4 Encoding (H.264/H.265) |
| WebSocket Progress |
| AI Narrative Planning |
| Cloud Deployment |

---

## 9. API Surface

### HTTP API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/jobs` | Submit PSD file for processing |
| `GET` | `/api/v1/jobs` | List all jobs |
| `GET` | `/api/v1/jobs/{id}` | Get job status |
| `GET` | `/api/v1/jobs/{id}/download` | Download completed video |
| `DELETE` | `/api/v1/jobs/{id}` | Cancel job |
| `GET` | `/api/v1/health` | Health check |

### WebSocket Protocol

- **Endpoint**: `ws://host:port/ws/progress/{job_id}`
- **Messages**: Real-time progress updates during generation
- **Events**: `job_started`, `progress`, `phase_change`, `job_completed`, `job_failed`

---

## 10. Testing Strategy

| Layer | Type | Tool | Coverage Target |
|-------|------|------|-----------------|
| **Taxonomy** | Unit — type validation, invariants | pytest | 100% |
| **Capabilities** | Unit — individual agents | pytest | 100% |
| **Capabilities** | Integration — pipeline stages | pytest | 100% |
| **Infrastructure** | Unit — adapter implementations | pytest | 80%+ |
| **Surface** | API contract tests | pytest + httpx | 100% |
| **End-to-End** | Full pipeline: PSD → MP4 | pytest | Core scenarios |
| **Static Analysis** | Type checking, linting | mypy, ruff, lint-arwaky | Zero errors |

---

## 11. Environment & Deployment

### Development Setup

```bash
# 1. Install a module
cd modules/scripting
pip install -e ".[dev]"

# 2. Run tests
pytest

# 3. Lint
lint-arwaky-cli check modules/

# 4. Start API
cd modules/api
uvicorn src.main:app --reload
```

### Production Deployment

- **Docker Compose**: `docker-compose.production.yml`
- **Frontend**: Vue 3 SPA served by Nginx
- **Backend**: FastAPI + Uvicorn
- **Database**: SQLite (default) or PostgreSQL
- **Observability**: Structured logging

---

## 12. The Architect

> **"I do not know how to lay the bricks. I only know where the wall must stand, and why it must be unbreakable."**

**Raka Arwaky** — Vision, Architecture, Authority.

### Authority Model

| Actor | Role | Power |
|-------|------|-------|
| **Architect** (Human) | Vision & Strategy | Defines what and why |
| **Agent** (AES) | Execution & Orchestration | Implements and validates |
| **Surface** (API/UI) | Verification | Exposes behavior for review |

---

*PRD v2.0.0 · 2026-06-30 · Single consolidated reference · PSD Timelapse Engine · Agentic Engineering System (AES)*
