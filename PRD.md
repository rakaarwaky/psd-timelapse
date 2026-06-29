# Agentic Engineering System (AES) — PRD

> **PSD Timelapse Engine** v0.2.0 — Transform static Photoshop files into cinematic process videos. Automatically. Autonomously. At scale.
>
> **Python** ≥ 3.9 · **Architecture**: Agent-Centric / Domain-Driven · **Input**: `.psd` · **Output**: MP4

---

## 1. Product Vision

### Problem

Creative professionals need to showcase their process but current solutions (screen recording, manual editing, built-in timelapse, post-production VFX) are expensive, slow, fragile, and don't scale.

### Core Insight

> Every PSD file already contains the **complete history** of a design in its layer structure. **We don't need to record the process — we can reconstruct it.**

### Vision

**"Upload a PSD. Get a cinematic timelapse. No recording, no editing, no compromise."**

### Target Users

| Persona            | Goal                  | Key Requirement                   |
| ------------------ | --------------------- | --------------------------------- |
| Freelance Designer | Impress clients       | Quick turnaround, professional    |
| Art Director       | Showcase team process | Batch processing, consistency     |
| Digital Artist     | Build social media    | Cinematic quality, camera effects |
| Design Educator    | Create tutorials      | Accurate ordering, annotations    |
| Studio Manager     | Automate pipeline     | API integration, job queuing      |

### Key Differentiators

1. **Narrative Intelligence** — Uses `DesignNarrative` model with narrative decisions, not just layer replay
2. **Temperament System** — `AlgorithmicTemperament` profiles add human-like variation in speed, hesitation
3. **Camera Direction** — Automated camera with zoom, pan, frame composition
4. **Brush Simulation** — Pixel-by-pixel revelation, not simple opacity fades

---

## 2. System Architecture

### Agent-Centric Design

```
src/
├── agent/              # Brain stem — lifecycle, end-to-end orchestration
├── capabilities/       # Thinking logic — how the agent reasons and decides
├── infrastructure/     # Toolbox — tools the agent uses
├── surfaces/           # Communication — how the agent interacts with the world
└── taxonomy/           # Language — vocabulary and concepts the agent understands
```

### The Five Domains

| Domain                   | Role                       | Analogy            | Question               |
| ------------------------ | -------------------------- | ------------------ | ---------------------- |
| **agent**          | Brain stem / life support  | Autonomous entity  | "How does it live?"    |
| **capabilities**   | Thinking / decision-making | Cognitive organs   | "How does it think?"   |
| **infrastructure** | Tools / mechanisms         | Body & utilities   | "What does it use?"    |
| **surfaces**       | Communication interfaces   | Senses & speech    | "How does it connect?" |
| **taxonomy**       | Language / vocabulary      | DNA & constitution | "What does it know?"   |

### The Capability Pipeline

PSD → Scripting →  Animator → Compositor →  Rendering → MP4
             (planning)     (motion)       (assembly)       (encoding)

| Capability            | Input               | Output             | Key Operations                             |
| --------------------- | ------------------- | ------------------ | ------------------------------------------ |
| **Scripting**  | PSD layer tree      | Timeline + Actions | Layer analysis, classification, sequencing |
| **Animator**   | Timeline            | AnimationStates    | Bézier paths, keyframe interpolation      |
| **Compositor**  | AnimationStates     | FrameBuffer[]      | Layer blending, cursor overlay, transforms |
| **Rendering**   | FrameBuffer[]       | .mp4 file          | FFmpeg encoding, codec config              |
| **System**     | *(cross-cutting)* | *(utilities)*    | I/O, events, manifest, config              |

### Upload & Forget Pipeline

```
User → Surface (API) → Agent → Scripting → Animator → Compositor → Rendering → Surface → User 
```

---

## 3. Core Mechanics

### World-Camera-Viewport Model

Three distinct coordinate spaces for complex camera movement and multi-resolution output:

| Entity             | Description                                               | Coordinates                                  |
| ------------------ | --------------------------------------------------------- | -------------------------------------------- |
| **World**    | Absolute 2D canvas, origin (0,0) top-left                 | PSD canvas coordinates                       |
| **Camera**   | Virtual eye — Pan (translate) + Zoom (scale) via Bézier | `camera_x = world_x - camera.position.x`   |
| **Viewport** | Fixed resolution output frame (e.g. 1920×1080)           | `viewport_x = camera_x × zoom × (vw/ww)` |

### Motion System

All movement uses **Cubic Bézier curves**: `B(t) = (1-t)³·P₀ + 3(1-t)²t·P₁ + 3(1-t)t²·P₂ + t³·P₃`

| Easing      | Handle Pattern        | Use Case                         |
| ----------- | --------------------- | -------------------------------- |
| Ease-In     | P₁ near P₀          | Gradual acceleration             |
| Ease-Out    | P₂ near P₃          | Gradual deceleration             |
| Ease-In-Out | Both handles inward   | Natural human movement (default) |
| Linear      | Handles evenly spaced | Mechanical/constant speed        |

### Animation Types

- **Brush Stroke**: Pixel-by-pixel reveal via mask sampling with simulated pressure
- **Drag**: Layer repositioning with Bézier-smoothed paths
- **Camera**: Pan and zoom with agent-controlled motion paths

### Compositing Pipeline

```
Background → Layer Stack (blend + opacity) → Blend Engine → Cursor Overlay → UI Overlay → FrameBuffer (RGBA)
```

### Blend Modes Supported

| Category  | Modes                                        |
| --------- | -------------------------------------------- |
| Normal    | Normal, Dissolve                             |
| Darken    | Darken, Multiply, Color Burn, Linear Burn    |
| Lighten   | Lighten, Screen, Color Dodge, Linear Dodge   |
| Contrast  | Overlay, Soft Light, Hard Light, Vivid Light |
| Inversion | Difference, Exclusion, Subtract, Divide      |
| Component | Hue, Saturation, Color, Luminosity           |

### Output Specifications

| Parameter    | Default      |
| ------------ | ------------ |
| Resolution   | 1920 × 1080 |
| Frame Rate   | 30 FPS       |
| Codec        | H.264        |
| Quality      | CRF 18       |
| Pixel Format | yuv420p      |

---

## 4. Technology Stack

| Category                | Technology                 | Purpose                        |
| ----------------------- | -------------------------- | ------------------------------ |
| **Language**      | Python ≥ 3.9              | Core runtime                   |
| **PSD Parsing**   | `psd-tools` 1.9.34       | Adobe PSD file reading         |
| **Numerics**      | `numpy`                  | Array math, image buffers      |
| **Video**         | `ffmpeg-python` + FFmpeg | Video encoding                 |
| **Web API**       | FastAPI + Uvicorn          | REST API and WebSocket         |
| **Database**      | SQLAlchemy + Alembic       | PostgreSQL persistence         |
| **Validation**    | Pydantic                   | Configuration validation       |
| **CLI**           | Rich + Click               | Terminal UI                    |
| **Scheduling**    | APScheduler + Redis/RQ     | Async job processing           |
| **Observability** | OpenTelemetry + Loguru     | Tracing and structured logging |
| **Docker**        | Docker Compose             | Containerized deployment       |

---

## 5. Design Principles

| # | Principle                           | Description                                                                            |
| - | ----------------------------------- | -------------------------------------------------------------------------------------- |
| 1 | **Agent-Centric**             | System modeled as autonomous agent, not passive tool                                   |
| 2 | **Flat Over Nested**          | All Python files at one level within each domain — zero cognitive navigation overhead |
| 3 | **Taxonomy First**            | Ubiquitous language defined first. Code speaks the domain's language                   |
| 4 | **Ports Over Dependencies**   | Zero external imports in capabilities. All via Port interfaces                         |
| 5 | **Narrative Over Mechanical** | Agent tells a story, not just shows layers                                             |
| 6 | **Vertical Slicing**          | Everything a capability needs in one cohesive directory                                |
| 7 | **Functional Value Stream**   | Code only has value if it transforms Input → Output. No zombie code                   |

---

## 6. Governance & Standards

### Naming Rules

1. **No Abbreviations** — `authentication` not `auth`, `utilities` not `utils`
2. **Flat Structure** — All `.py` files at one level. No nested subdirectories
3. **Numeric Prefixes** — `XX_name` for execution priority ordering
4. **No Lonely File** — Never create a folder for one file
5. **Semantic Grouping** — Group by business purpose, not technical type

### File Naming Pattern: `[Role]_[DomainContext]_[EntityName].py`

| Content            | Traditional         | **AES Name**               |
| ------------------ | ------------------- | -------------------------------- |
| UI Screen          | `main_screen.py`  | `View_Main.py`                 |
| Validation         | `validator.py`    | `Guard_LayerClassification.py` |
| Background task    | `worker.py`       | `Job_RenderQueue.py`           |
| Data shape         | `user_schema.py`  | `Type_UserConfig.py`           |
| Connection adapter | `redis_client.py` | `Connector_Cache_Redis.py`     |

### Taxonomy vs. Capability

- **Taxonomy = Constitution** (what exists, what is true). Boolean, Propositional, Modal, Bitwise logic only
- **Capability = Workforce** (what does the work). All logic types permitted
- **Menu vs. Kitchen**: Taxonomy defines the menu. Capability is the kitchen.

### Agent Pattern

Each capability has exactly two gateway files:

- `*_protocol.py` — **Taxonomy Facade**: imports all types the role needs
- `*_agent.py` — **The Orchestrator**: coordinates sub-modules, implements workflow

---

## 7. Architecture Philosophy

### 4 Crises AES Solves

| Crisis               | Problem                                            | Solution                                                                            |
| -------------------- | -------------------------------------------------- | ----------------------------------------------------------------------------------- |
| **Economic**   | Zombie code accumulates as dead inventory          | Functional Orphan Detection — code not touching a Surface is "Dead Stock"          |
| **Cognitive**  | Layered architecture explodes context windows      | Vertical Slicing + Flat Structure — everything in one place                        |
| **Structural** | Architecture diagrams lie as implementation drifts | Executable Architecture — Taxonomy is enforced code, build system enforces design  |
| **Authority**  | AI generates code faster than humans can review    | Surface-Based Governance — verify behaviors at Input/Output, HAG enforces policies |

### Economic Metaphor

> "Code is inventory. Running code is service. Orchestration is marketplace."

| Code State            | Economic Role                     | Analogy                |
| --------------------- | --------------------------------- | ---------------------- |
| Static in `src/`    | **Inventory** (Cost Center) | Unsold stock           |
| Running in production | **Service** (Profit Center) | Revenue stream         |
| Orchestration         | **Marketplace**             | Supply-demand matching |

### Why Flat Structure?

| Aspect       | Nested                       | Flat                       |
| ------------ | ---------------------------- | -------------------------- |
| Navigation   | Multiple clicks deep         | One level, all visible     |
| AI Context   | Partial window, misses files | Full domain in one context |
| Human Memory | Must remember hierarchy      | `ls` shows everything    |
| Refactoring  | Move folders, break imports  | Rename files, safe         |
| Onboarding   | Days to learn structure      | Minutes to scan            |

---

## 8. Feature Matrix

### Core Features

| Feature                    |
| -------------------------- |
| PSD Layer Analysis         |
| Timeline Generation        |
| Camera Pan & Zoom          |
| Layer Blending (all modes) |
| REST API                   |
| Batch Processing           |
| Custom Themes              |
| Brush Stroke Simulation    |
| Drag Animation             |
| Cursor Simulation          |
| MP4 Encoding (H.264/H.265) |
| WebSocket Progress         |
| AI Narrative Planning      |
| Cloud Deployment           |

## 9. API Surface

### HTTP API Endpoints

| Method     | Path                           | Description                    |
| ---------- | ------------------------------ | ------------------------------ |
| `POST`   | `/api/v1/jobs`               | Submit PSD file for processing |
| `GET`    | `/api/v1/jobs`               | List all jobs                  |
| `GET`    | `/api/v1/jobs/{id}`          | Get job status                 |
| `GET`    | `/api/v1/jobs/{id}/download` | Download completed video       |
| `DELETE` | `/api/v1/jobs/{id}`          | Cancel job                     |
| `GET`    | `/api/v1/health`             | Health check                   |

### WebSocket Protocol

- **Endpoint**: `ws://host:port/ws/progress/{job_id}`
- **Messages**: Real-time progress updates during generation
- **Events**: `job_started`, `progress`, `phase_change`, `job_completed`, `job_failed`

---

## 10. Testing Strategy

| Layer                     | Type                                | Tool           | Coverage Target |
| ------------------------- | ----------------------------------- | -------------- | --------------- |
| **Taxonomy**        | Unit — type validation, invariants | pytest         | 100%            |
| **Capabilities**    | Unit — individual agents           | pytest         | 100%            |
| **Capabilities**    | Integration — pipeline stages      | pytest         | 100%            |
| **Infrastructure**  | Unit — adapter implementations     | pytest         | 80%+            |
| **Surface**         | API contract tests                  | pytest + httpx | 100%            |
| **End-to-End**      | Full pipeline: PSD → MP4           | pytest         | Core scenarios  |
| **Static Analysis** | Type checking, linting              | mypy, ruff     | Zero errors     |

---

## 11. Environment & Deployment

### Development Setup

```bash
# 1. Install dependencies
pip install -e ".[dev]"

# 2. Run tests
pytest

# 3. Start development server
uvicorn src.surfaces.dashboard_engine.main:app --reload

# 4. Run linting
ruff check src/ && mypy src/
```

### Production Deployment

- **Docker Compose**: `docker-compose.production.yml` with PostgreSQL, Redis, FFmpeg
- **Job Queue**: Redis + RQ for async processing
- **Database**: PostgreSQL with Alembic migrations
- **Observability**: Structured logging (Loguru) + OpenTelemetry tracing

---

## 12. The Architect

> **"I do not know how to lay the bricks. I only know where the wall must stand, and why it must be unbreakable."**

**Raka Arwaky** — Vision, Architecture, Authority.

### Authority Model

| Actor                       | Role                      | Power                       |
| --------------------------- | ------------------------- | --------------------------- |
| **Architect** (Human) | Vision & Strategy         | Defines what and why        |
| **Agent** (AES)       | Execution & Orchestration | Implements and validates    |
| **Surface** (API/UI)  | Verification              | Exposes behavior for review |

---

*PRD v0.2.0 · 2026-04-08 · Single consolidated reference · PSD Timelapse Engine · Agentic Engineering System (AES)*
