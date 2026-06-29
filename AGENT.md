---
trigger: always
description: "Single source of truth for PSD Timelapse. AES architecture, core mechanics, conventions, and agent instructions. Aligned with PRD v0.2.0."
---

# PSD Timelapse -- Agentic Engineering System (AES)

{% set PRD_VERSION = "0.2.0" %}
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

## Architecture: Five Domains

```
{% for domain in domains %}
  {{ domain.name }}: {{ domain.role }}
    Question: "{{ domain.question }}"
    Path: src/{{ domain.path }}/
{% endfor %}
```

| Domain           | Role                       | Question               | Path                    |
| ---------------- | -------------------------- | ---------------------- | ----------------------- |
| agent            | Brain stem / lifecycle     | "How does it live?"    | src/agent/              |
| capabilities     | Thinking / decision-making | "How does it think?"   | src/capabilities/       |
| infrastructure   | Tools / mechanisms         | "What does it use?"    | src/infrastructure/     |
| surfaces         | Communication interfaces   | "How does it connect?" | src/surfaces/           |
| taxonomy         | Language / vocabulary      | "What does it know?"   | src/taxonomy/           |
| contracts        | Interface definitions      | "How do they agree?"   | src/contracts/          |

---

## Capability Pipeline

```
PSD --> [Scripting] --> [Animator] --> [Compositor] --> [Rendering] --> MP4
          planning       motion        assembly         encoding
```

{% set pipeline = [
  ("Scripting",   "PSD layer tree",  "Timeline + Actions", "Layer analysis, classification, sequencing"),
  ("Animator",    "Timeline",        "AnimationStates",    "Bezier paths, keyframe interpolation"),
  ("Compositor",  "AnimationStates", "FrameBuffer[]",      "Layer blending, cursor overlay, transforms"),
  ("Rendering",   "FrameBuffer[]",   ".mp4 file",          "FFmpeg encoding, codec config"),
  ("System",      "cross-cutting",   "utilities",          "I/O, events, manifest, config")
] %}

{% for cap, input, output, ops in pipeline %}
  {{ cap }}
    input:  {{ input }}
    output: {{ output }}
    ops:    {{ ops }}
{% endfor %}

---

## Core Mechanics

### World-Camera-Viewport Model

Three coordinate spaces for camera movement and multi-resolution output:

```
{% set world_x = psd_canvas_x %}
{% set camera_x = world_x - camera.position.x %}
{% set viewport_x = camera_x * zoom * (viewport_width / world_width) %}
```

| Entity    | Description                                   | Coordinates                          |
| --------- | --------------------------------------------- | ------------------------------------ |
| World     | Absolute 2D canvas, origin (0,0) top-left     | PSD canvas coordinates               |
| Camera    | Virtual eye: Pan (translate) + Zoom (scale)   | camera_x = world_x - position.x     |
| Viewport  | Fixed resolution output (e.g. 1920x1080)      | viewport_x = camera_x * zoom * ratio |

### Motion System (Cubic Bezier)

All movement uses Cubic Bezier curves:

```
B(t) = (1-t)^3 * P0 + 3*(1-t)^2 * t * P1 + 3*(1-t) * t^2 * P2 + t^3 * P3
```

| Easing      | Handle Pattern       | Use Case                        |
| ----------- | -------------------- | ------------------------------- |
| Ease-In     | P1 near P0           | Gradual acceleration            |
| Ease-Out    | P2 near P3           | Gradual deceleration            |
| Ease-In-Out | Both handles inward  | Natural human movement (default)|
| Linear      | Handles evenly spaced| Mechanical / constant speed     |

### Animation Types

```
{% set animations = {
  "brush_stroke": "Pixel-by-pixel reveal via mask sampling with simulated pressure",
  "drag":         "Layer repositioning with Bezier-smoothed paths",
  "camera":       "Pan and zoom with agent-controlled motion paths"
} %}

{% for type, desc in animations.items() %}
  {{ type }}: {{ desc }}
{% endfor %}
```

### Compositing Pipeline

```
Background
  --> Layer Stack (blend + opacity)
    --> Blend Engine
      --> Cursor Overlay
        --> UI Overlay
          --> FrameBuffer (RGBA)
```

### Blend Modes Supported

```
{% set blend_categories = {
  "Normal":    ["Normal", "Dissolve"],
  "Darken":    ["Darken", "Multiply", "Color Burn", "Linear Burn"],
  "Lighten":   ["Lighten", "Screen", "Color Dodge", "Linear Dodge"],
  "Contrast":  ["Overlay", "Soft Light", "Hard Light", "Vivid Light"],
  "Inversion": ["Difference", "Exclusion", "Subtract", "Divide"],
  "Component": ["Hue", "Saturation", "Color", "Luminosity"]
} %}

{% for category, modes in blend_categories.items() %}
  {{ category }}: {{ modes | join(", ") }}
{% endfor %}
```

### Output Specifications

```
{% set output_spec = {
  "resolution":   "1920 x 1080",
  "frame_rate":   "30 FPS",
  "codec":        "H.264",
  "quality":      "CRF 18",
  "pixel_format": "yuv420p"
} %}
```

---

## Taxonomy Structure

Taxonomy is the strategic truth layer. No runtime logic allowed.

```
src/taxonomy/
  _01_value_objects/   Immutable value objects
  _02_entities/        Core domain entities
  _03_events/          Domain events
  _04_errors/          Domain error types
```

### Taxonomy Lean Rule (ENFORCED)

```
IF file_location starts_with "src/taxonomy/" THEN:
  ALLOWED:
    - __post_init__, @property, dunder methods
    - to_dict / from_dict (lightweight serialization)
    - validate / validate_invariant (invariant guards)
    - Protocol / ABC signatures (body = pass | ... | raise NotImplementedError)

  FORBIDDEN:
    - free functions (def / async def outside class)
    - runtime methods (pathing, interpolation, decision, orchestration, IO)

  ENFORCEMENT:
    scripts/validate_taxonomy_class_only.py --mode lean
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

## Capability Structure

Each capability follows the Agentic Dual-System pattern:

```
_02_animator/
  animator_protocol.py      Taxonomy Facade: imports all types this role needs
  animator_agent.py         The Orchestrator: coordinates sub-modules, implements workflow
  _01_core/                 Workers
  _02_motion/
  _03_generators/
  _04_logic/
  _05_strategies/
  _06_services/
```

### Dependency Flow

```
Taxonomy (Entities, Value Objects)
  |
  v
Protocol (*_protocol.py)
  imports and exposes taxonomy types
  |
  v
Agent (*_agent.py)
  orchestrates workers + domain logic
  |
  v
Bootstrap (Composition Root)
  wires everything together
```

### The Five Capabilities

| Capability         | Purpose                                              |
| ------------------ | ---------------------------------------------------- |
| _01_scripting      | PSD analysis, manifest generation, layer sequencing  |
| _02_animator       | Animation, motion paths, timeline calculation        |
| _03_compositor     | Layer compositing, blend modes, frame composition    |
| _04_rendering      | Video encoding, render loops, FFmpeg pipeline        |
| _05_system         | I/O, config, validation, events, orchestration       |

---

## API Surface

### HTTP Endpoints

```
{% set endpoints = [
  ("POST",   "/api/v1/jobs",               "Submit PSD file for processing"),
  ("GET",    "/api/v1/jobs",               "List all jobs"),
  ("GET",    "/api/v1/jobs/{id}",          "Get job status"),
  ("GET",    "/api/v1/jobs/{id}/download", "Download completed video"),
  ("DELETE", "/api/v1/jobs/{id}",          "Cancel job"),
  ("GET",    "/api/v1/health",             "Health check")
] %}

{% for method, path, desc in endpoints %}
  {{ method }} {{ path }}  -->  {{ desc }}
{% endfor %}
```

### WebSocket Protocol

```
ENDPOINT: ws://host:port/ws/progress/{job_id}
EVENTS:   job_started, progress, phase_change, job_completed, job_failed
```

---

## Infrastructure Structure

```
src/infrastructure/
  _00_internal/       Internal cross-cutting concerns
  _01_platform/       Config, observability, integrity
  _02_persistence/    Database (PostgreSQL / SQLAlchemy)
  _03_external/       External integrations (PsdToolsAdapter, FFmpegAdapter)
  _04_messaging/      Messaging (Redis / RQ)
  _05_filesystem/     File system operations
  _06_scheduling/     Job scheduling (APScheduler)
  _08_adapters/       Adapter implementations
```

### Adapter Pattern

Every external system is wrapped in an adapter implementing a Port interface.
No capability imports infrastructure directly. All via Port contracts.

---

## Design Principles

```
{% set principles = [
  ("Agent-Centric",         "System modeled as autonomous agent, not passive tool"),
  ("Flat Over Nested",      "All Python files at one level within each domain"),
  ("Taxonomy First",        "Ubiquitous language defined first. Code speaks domain language"),
  ("Ports Over Dependencies","Zero external imports in capabilities. All via Port interfaces"),
  ("Narrative Over Mechanical","Agent tells a story, not just shows layers"),
  ("Vertical Slicing",      "Everything a capability needs in one cohesive directory"),
  ("Functional Value Stream","Code only has value if it transforms Input to Output. No zombie code")
] %}

{% for name, desc in principles %}
  {{ loop.index }}. {{ name }}
     {{ desc }}
{% endfor %}
```

---

## Naming Conventions

### Rules

```
RULE 1: No Abbreviations     --> authentication, not auth
RULE 2: Flat Structure       --> All .py at one level, no nested subdirectories
RULE 3: Numeric Prefixes     --> XX_name for execution priority ordering
RULE 4: No Lonely File       --> Never create a folder for one file
RULE 5: Semantic Grouping    --> Group by business purpose, not technical type
```

### File Naming Pattern: [Role]_[DomainContext]_[EntityName].py

```
{% set naming_examples = [
  ("UI Screen",          "main_screen.py",       "View_Main.py"),
  ("Validation",         "validator.py",         "Guard_LayerClassification.py"),
  ("Background task",    "worker.py",            "Job_RenderQueue.py"),
  ("Data shape",         "user_schema.py",       "Type_UserConfig.py"),
  ("Connection adapter", "redis_client.py",      "Connector_Cache_Redis.py")
] %}

{% for content, traditional, aes_name in naming_examples %}
  {{ content }}:  {{ traditional }}  -->  {{ aes_name }}
{% endfor %}
```

---

## Development Conventions

### TMS Header (Mandatory for All Code Files)

Every code file MUST have a TMS header (Tujuan, Masalah, Solusi):

```python
# Tujuan:  [what this file achieves]
# Masalah: [what problem it solves]
# Solusi:  [how it solves it]
```

Minimal 1 line per section. Placed at top of file (after shebang if present).

### Code Style

```
formatting:    black
imports:       isort
type_checking: mypy
spelling:      cspell
```

---

## Execution

### Entry Point

```bash
python src/bootstrap/_01_development/PsdTimelapse_DevEntry.py
```

### Tests

```bash
pytest                          # Full suite
pytest tests/_01_unit/          # Unit tests
pytest tests/_02_scenario/      # Scenario tests
pytest tests/_03_integration/   # Integration tests
```

### Frontend

```bash
cd src/surfaces/_01_dashboard_engine
npm install && npm run dev
```

### Docker (MinIO)

```bash
docker-compose up -d
# Console: http://localhost:9001
# API:     http://localhost:9000
```

### Linting

```bash
ruff check src/ && mypy src/
```

---

## Testing Strategy

```
{% set test_layers = [
  ("Taxonomy",       "Unit -- type validation, invariants",    "pytest",         "100%"),
  ("Capabilities",   "Unit -- individual agents",              "pytest",         "100%"),
  ("Capabilities",   "Integration -- pipeline stages",         "pytest",         "100%"),
  ("Infrastructure", "Unit -- adapter implementations",        "pytest",         "80%+"),
  ("Surface",        "API contract tests",                     "pytest + httpx", "100%"),
  ("End-to-End",     "Full pipeline: PSD to MP4",              "pytest",         "Core scenarios"),
  ("Static Analysis","Type checking, linting",                 "mypy, ruff",     "Zero errors")
] %}

{% for layer, type, tool, target in test_layers %}
  {{ layer }}: {{ type }} [{{ tool }}] target={{ target }}
{% endfor %}
```

---

## AI Workspace Artifact Placement

```
IF artifact_type == "python_script (non-runtime)" THEN path = scripts/
IF artifact_type == "runtime_code"               THEN path = src/{domain}/
IF artifact_type == "plan_document"              THEN path = .agent/docs/plan/
IF artifact_type == "task_backlog"               THEN path = .agent/tasks/
IF artifact_type == "execution_report"           THEN path = .agent/docs/report/
IF artifact_type == "gate_evidence"              THEN path = .agent/docs/evidence/
IF artifact_type == "audit_document"             THEN path = .agent/docs/audits/
IF artifact_type == "public_documentation"       THEN path = docs/ (Quarto .qmd only)
```

Naming convention: `YYYYMMDD_HHMMSS_<ticket>_<judul>.<ext>`

---

## Important Paths

```
{% set paths = {
  "Agent Workspace":    ".agent/",
  "Agent Task Backlog": ".agent/tasks/",
  "Source Code":        "src/",
  "Agent Domain":       "src/agent/",
  "Capabilities":       "src/capabilities/",
  "Infrastructure":     "src/infrastructure/",
  "Surfaces":           "src/surfaces/",
  "Taxonomy":           "src/taxonomy/",
  "Contracts":          "src/contracts/",
  "Bootstrap":          "src/bootstrap/",
  "Tests":              "tests/",
  "Documentation":      "docs/",
  "Agent Documents":    ".agent/docs/",
  "Scripts":            "scripts/",
  "Logs":               "logs/",
  "Uploads":            "uploads/"
} %}

{% for purpose, path in paths.items() %}
  {{ purpose }}: {{ path }}
{% endfor %}
```

---

## Environment Variables

```
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://localhost:6379
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=<secret>
LOG_LEVEL=INFO
```

---

## Technology Stack

```
{% set stack = {
  "Language":       "Python >= 3.9",
  "PSD Parsing":    "psd-tools 1.9.34",
  "Numerics":       "numpy",
  "Video":          "ffmpeg-python + FFmpeg",
  "Web API":        "FastAPI + Uvicorn",
  "Database":       "SQLAlchemy + Alembic",
  "Validation":     "Pydantic",
  "CLI":            "Rich + Click",
  "Scheduling":     "APScheduler + Redis/RQ",
  "Observability":  "OpenTelemetry + Loguru",
  "Docker":         "Docker Compose"
} %}

{% for category, tech in stack.items() %}
  {{ category }}: {{ tech }}
{% endfor %}
```

---

## Architecture Philosophy

### Four Crises AES Solves

```
{% set crises = [
  ("Economic",  "Zombie code accumulates as dead inventory",
               "Functional Orphan Detection -- code not touching a Surface is Dead Stock"),
  ("Cognitive", "Layered architecture explodes context windows",
               "Vertical Slicing + Flat Structure -- everything in one place"),
  ("Structural","Architecture diagrams lie as implementation drifts",
               "Executable Architecture -- Taxonomy is enforced code, build system enforces design"),
  ("Authority", "AI generates code faster than humans can review",
               "Surface-Based Governance -- verify behaviors at Input/Output, HAG enforces policies")
] %}

{% for crisis, problem, solution in crises %}
  {{ crisis }} Crisis
    problem:  {{ problem }}
    solution: {{ solution }}
{% endfor %}
```

### Economic Model

```
Code State              Economic Role             Analogy
---------------------   ---------------------     -----------
Static in src/          Inventory (Cost Center)   Unsold stock
Running in production   Service (Profit Center)   Revenue stream
Orchestration           Marketplace               Supply-demand matching
```

Axiom: "Code is inventory. Running code is service. Orchestration is marketplace."

### Why Flat Structure

```
{% set flat_comparison = [
  ("Navigation",   "Multiple clicks deep",       "One level, all visible"),
  ("AI Context",   "Partial window, misses files","Full domain in one context"),
  ("Human Memory", "Must remember hierarchy",     "ls shows everything"),
  ("Refactoring",  "Move folders, break imports", "Rename files, safe"),
  ("Onboarding",   "Days to learn structure",     "Minutes to scan")
] %}

{% for aspect, nested, flat in flat_comparison %}
  {{ aspect }}: nested={{ nested }} | flat={{ flat }}
{% endfor %}
```

---

## Upload and Forget Pipeline

```
User
  --> Surface (API)
    --> Agent
      --> Scripting
        --> Animator
          --> Compositor
            --> Rendering
              --> Surface
                --> User
```

---

## Feature Matrix

```
{% set features = [
  "PSD Layer Analysis",
  "Timeline Generation",
  "Camera Pan and Zoom",
  "Layer Blending (all modes)",
  "REST API",
  "Batch Processing",
  "Custom Themes",
  "Brush Stroke Simulation",
  "Drag Animation",
  "Cursor Simulation",
  "MP4 Encoding (H.264/H.265)",
  "WebSocket Progress",
  "AI Narrative Planning",
  "Cloud Deployment"
] %}

{% for f in features %}
  [ ] {{ f }}
{% endfor %}
```

---

## Authority Model

```
Actor                  Role                      Power
---------------------  ------------------------  ---------------------------
Architect (Human)      Vision and Strategy       Defines what and why
Agent (AES)            Execution and Orchestration  Implements and validates
Surface (API/UI)       Verification              Exposes behavior for review
```

---

*AGENT.md -- Aligned with PRD {{ PRD_VERSION }} -- Single source of truth for agent operations.*
*Architect: Raka Arwaky -- Vision, Architecture, Authority.*
