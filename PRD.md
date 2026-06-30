# Agentic Engineering System (AES) — PRD

> **PSD Timelapse Engine** v2.0.0 — Transform static Photoshop files into cinematic process videos. Automatically. Autonomously. At scale.
>
> **Python** >= 3.9 · **Architecture**: Agent-Centric / Domain-Driven · **Input**: `.psd` · **Output**: MP4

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

### Capability Pipeline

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

### Output Specifications

| Parameter | Default |
|-----------|---------|
| Resolution | 1920 x 1080 |
| Frame Rate | 30 FPS |
| Codec | H.264 |
| Quality | CRF 18 |
| Pixel Format | yuv420p |

---

## 4. Feature Matrix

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

## 5. API Surface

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

## 6. The Architect

> **"I do not know how to lay the bricks. I only know where the wall must stand, and why it must be unbreakable."**

**Raka Arwaky** — Vision, Architecture, Authority.

### Authority Model

| Actor | Role | Power |
|-------|------|-------|
| **Architect** (Human) | Vision & Strategy | Defines what and why |
| **Agent** (AES) | Execution & Orchestration | Implements and validates |
| **Surface** (API/UI) | Verification | Exposes behavior for review |

---

## See Also

These four documents form the project's single source of truth. Read them in priority order when context is needed.

| Priority | Document | Role |
|----------|----------|------|
| 1 | [RULES_AES.md](RULES_AES.md) | Enforcement rules — 24 AES rules across 5 groups (Naming, Import, Quality, Role, Orphan) |
| 2 | [AGENTS.md](AGENTS.md) | Operational contract — execution commands, paths, conventions |
| 3 | [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture spec — 7-layer hierarchy, DI wiring, naming philosophy, concrete examples |
| 4 | [SKILL.md](SKILL.md) | Lint-arwaky skill catalog and CLI reference |

---

*PRD v2.0.0 · 2026-06-30 · Strategic contract · PSD Timelapse Engine · Agentic Engineering System (AES)*
