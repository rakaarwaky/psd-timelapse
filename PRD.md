# Agentic Engineering System (AES) — PRD

**PSD Timelapse Engine** v2.0.0 — Transform static Photoshop files into cinematic process videos. Automatically. Autonomously. At scale.

**Python** >= 3.9 ·
**Architecture**: Agent-Centric / Domain-Driven ·
**Input**: `.psd`
**Output**: MP4

## 1. Product Vision

### Problem

Creative professionals need to showcase their process but current solutions (screen recording, manual editing, built-in timelapse, post-production VFX) are expensive, slow, fragile, and don't scale.

### Vision

**"Upload a PSD. Get a cinematic timelapse. No recording, no editing, no compromise."**

### Target Users


| Persona            | Goal                  | Key Requirement                   |
| -------------------- | ----------------------- | ----------------------------------- |
| Freelance Designer | Impress clients       | Quick turnaround, professional    |
| Art Director       | Showcase team process | Batch processing, consistency     |
| Digital Artist     | Build social media    | Cinematic quality, camera effects |
| Design Educator    | Create tutorials      | Accurate ordering, annotations    |
| Studio Manager     | Automate pipeline     | API integration, job queuing      |

### Key Differentiators

1. **Camera Direction** — Automated camera with zoom, pan, frame composition
2. **Brush Simulation** — Pixel-by-pixel revelation, not simple opacity fades

---

## 2. System Architecture

### Capability Pipeline

```
PSD → [Scripting] → [Animator] → [Compositor] → [Rendering] → MP4
       planning      motion       assembly        encoding
```


| Capability     | Input             | Output             | Key Operations                             |
| ---------------- | ------------------- | -------------------- | -------------------------------------------- |
| **Scripting**  | PSD layer tree    | Timeline + Actions | Layer analysis, classification, sequencing |
| **Animator**   | Timeline          | AnimationStates    | Bezier paths, keyframe interpolation       |
| **Compositor** | AnimationStates   | FrameBuffer[]      | Layer blending, cursor overlay, transforms |
| **Rendering**  | FrameBuffer[]     | .mp4 file          | FFmpeg encoding, codec config              |
| **System**     | *(cross-cutting)* | *(utilities)*      | I/O, events, manifest, config              |

### Upload & Forget Pipeline

```
User → Surface (API) → Agent → Scripting → Animator → Compositor → Rendering → Surface → User
```

---

## 3. Core Mechanics

### Output Specifications


| Parameter    | Default     |
| -------------- | ------------- |
| Resolution   | 1080 x 1920 |
| Frame Rate   | 30 FPS      |
| Codec        | H.264       |
| Quality      | CRF 18      |
| Pixel Format | yuv420p     |

---

## 4. Feature Matrix


| Feature                    |
| ---------------------------- |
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

---

## 5. System Interfaces & API Surface

The system exposes three primary interfaces to accommodate developers, end-users, and agentic workflows:

### 1. Web Surface (HTTP API & Client Web)

Provides a web-based dashboard and standard RESTful endpoints for remote processing, state management, and user interaction.

### 2. Command Line Interface (CLI)

Provides local terminal execution for batch processing, scripting, and pipeline integration without external network dependencies.

### 3. Model Context Protocol (MCP)

Enables integration with LLM agents (e.g., Claude Desktop, Cursor) to autonomously analyze layer structures, command execution, and manage rendering.

## See Also


| Document                           | Role                                                                                                    |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 7-layer hierarchy, capability pipeline, World-Camera-Viewport model, blend modes, output specifications |
| [AGENTS.md](AGENTS.md)             | Execution commands, test commands, module paths, Python/TypeScript toolchain                            |
| [RULES_AES.md](RULES_AES.md)       | Naming conventions, import boundaries, 24 AES rules, orphan detection                                   |
| [SKILL.md](SKILL.md)               | lint-arwaky CLI — enforces RULES_AES.md across the codebase                                            |

---

*PRD v2.0.0 · 2026-06-30 · Strategic contract · PSD Timelapse Engine · Agentic Engineering System (AES)*
