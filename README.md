# PSD Timelapse

<p align="center">
  <img src="assets/ui_icons/header/Ps_logo.png" alt="PSD Timelapse Engine" width="120" />
</p>

<h1 align="center">PSD Timelapse Engine</h1>

<p align="center">
  <b>Deterministic PSD-to-MP4 cinematic timelapse pipeline</b><br />
  <sub>Local-first core · AI-agent operable · SaaS-ready</sub>
</p>

<p align="center">
  <a href="https://github.com/rakaarwaky/psd-timelapse/actions">
    <img src="https://img.shields.io/badge/CI-passing-brightgreen?style=flat-square" alt="CI Status" />
  </a>
  <a href="https://www.python.org/">
    <img src="https://img.shields.io/badge/Python-3.14%2B-blue?logo=python&style=flat-square" alt="Python" />
  </a>
  <a href="https://www.typescriptlang.org/">
    <img src="https://img.shields.io/badge/TypeScript-5.0%2B-blue?logo=typescript&style=flat-square" alt="TypeScript" />
  </a>
  <a href="https://github.com/rakaarwaky/psd-timelapse/blob/develop/LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="License" />
  </a>
</p>

---

## 🎬 Overview

**PSD Timelapse Engine** is a deterministic pipeline that converts a single `.psd` file into a cinematic 9:16 timelapse `.mp4`. It reads the layer structure, sequences animations based on layer order, generates cinematic motion, composes the scene, and rasterizes/encodes the final video — all without manual screen recording.

```text
PSD → Scripting → Animator → Compositor → Renderer → MP4
```

The pipeline is designed to run deterministically on a local machine, be operable by AI agents, and scale into a hosted SaaS platform.

---

## ✨ Features

- **Deterministic output** — identical input produces identical MP4 bytes
- **Layer-driven sequencing** — PSD layer order defines animation sequence
- **Cinematic motion** — drag, brush reveal, camera projection, clipping wipe
- **Photoshop UI shell** — adaptive header, sidebar, Layers panel
- **Cursor & brush overlay** — shows the design process, not just the result
- **H.264 MP4 output** — 1080×1920, 30 FPS, yuv420p by default
- **Compute agnostic** — GPU (EGL/PyOpenGL) with automatic CPU software fallback
- **Local-first** — no cloud, no accounts, no queue required for P0
- **Automated & headless** — Web API, CLI automation, machine-readable contracts
- **SaaS-ready** — hosted web UI, multi-tenant, queued rendering in P3

---

## 🗂 Project Structure

```text
psd-timelapse/
├── modules/
│   ├── scripting/        # PSD parse, classify, timeline, manifest
│   ├── animator/         # Motion keyframes, brush reveal, manifest forward
│   ├── compositor/       # Canvas mapping, UI, design, camera → SceneFrame stream
│   ├── renderer/         # Render context, surface cache, rasterization, FFmpeg encode
│   ├── system/           # Sequential controller, config, logs, progress, cancel
│   ├── cli/              # Local CLI commands & interactive terminal studio
│   ├── api/              # Web API transport (local + hosted profiles)
│   └── shared/           # Pure ABC contracts, protocols, taxonomy, domain value objects
├── packages/                       # P2 web UI: one app as feature units (TypeScript)
│   ├── shared/ shell/ input/ config/ run/ progress/ errors/ output/   # built units
│   ├── auth/ tenant/ upload/ jobs/                                    # P3 spec-only units
│   └── root_web_main_entry.ts
├── fixtures/             # PSD test fixtures
├── PRD.md                # Product requirements and tiered roadmap
├── ARCHITECTURE.md       # AES 7-layer architecture definition
├── AGENTS.md             # Operational guide & skills
├── DEBUGGING.md          # Visual debugging & safe area guide
├── TEST.md               # Testing guide & acceptance matrix
└── pyproject.toml
```

---

## 🚀 Roadmap

| Tier         | Audience                       | Surface             | Status                    |
| ------------ | ------------------------------ | ------------------- | ------------------------- |
| **P0** | Developer / power user         | Local CLI           | ✅ Core pipeline complete |
| **P1** | Integration engineer / backend | Web API (REST/WS)   | 🔧 In progress            |
| **P2** | Product owner / admin          | Web UI feature units | 📋 Planned                |
| **P3** | End-user / customer            | Hosted SaaS web app | 🗓 Future                 |

See [PRD.md](PRD.md) for full tier contracts and acceptance criteria.

---

## 🛠 Installation (Strict XDG)

PSD Timelapse strictly adheres to the Linux **XDG Base Directory Specification**. No virtual environments, caches, or state files pollute the project directory.

| Resource | Path / Variable | Default Location |
| :--- | :--- | :--- |
| **Virtualenv & Data** | `$XDG_DATA_HOME/psd-timelapse/venv` | `~/.local/share/psd-timelapse/venv` |
| **CLI Binaries** | `$XDG_BIN_HOME` | `~/.local/bin` |
| **Configuration** | `$XDG_CONFIG_HOME/psd-timelapse` | `~/.config/psd-timelapse` |
| **Cache** | `$XDG_CACHE_HOME/psd-timelapse` | `~/.cache/psd-timelapse` |
| **State & Logs** | `$XDG_STATE_HOME/psd-timelapse` | `~/.local/state/psd-timelapse` (app log: `psd-timelapse.log`, rotate 5 MB × 3; disable with `PSD_TL_LOG_FILE=0`) |
| **Video Outputs** | `$XDG_DATA_HOME/psd-timelapse/<psd-stem>-<timestamp>/` | `~/.local/share/psd-timelapse/<psd-stem>-<timestamp>/` |

Rendered MP4s land in a per-PSD run folder under the XDG data directory:
`<stem>-<timestamp>/<stem>.mp4` plus `manifest/` and `log/<run-id>.jsonl`.
`$XDG_VIDEOS_DIR` is *not* an XDG Base Directory variable and is never read;
`-o/--output` always overrides the default location.

### Automated Setup

```bash
# Clone the repository
git clone https://github.com/rakaarwaky/psd-timelapse.git
cd psd-timelapse

# Prerequisite: uv (https://docs.astral.sh/uv/). It reads pyproject.toml + uv.lock,
# so the install is exactly what CI builds — no requirements.txt, no pip fallback.

# Run automated XDG installer (syncs the locked environment into
# ~/.local/share/psd-timelapse/venv and links ~/.local/bin)
./scripts/install.sh

# Add the developer lint/security tools (ruff, mypy, bandit) alongside it:
./scripts/install.sh --dev
```

### Running Tests

```bash
# Test all modules via XDG environment
~/.local/share/psd-timelapse/venv/bin/pytest modules/

# Frontend (web UI feature units)
cd packages && npm test
```

---

## 📖 Usage

### CLI

The local CLI is available through the installed `psd-timelapse` entrypoint, the `psd` alias, or directly through `python modules/root_cli_main_entry.py`.

```bash
# Full pipeline render (PSD -> MP4)
psd-timelapse render input.psd -o output.mp4
```

### Diagnostic & Inspection Commands

```bash
# Inspect PSD structure, layers, classification, and geometry
psd-timelapse inspect input.psd -l -c -g

# Generate Scripting and Animator manifests
psd-timelapse manifest input.psd

# Render visual debug frames with safe-area grid
psd-timelapse debug mockup input.psd --frame 50 --output-dir /tmp/debug-mockup

# Render isolated transparent Photoshop UI shell
psd-timelapse debug ui input.psd --frame 50 -o /tmp/ui-frame.png

# Render isolated cursor and brush overlay
psd-timelapse debug cursor input.psd --frame 50 --output-dir /tmp/debug-cursor

# Controller status and progress
psd-timelapse job status
psd-timelapse job progress
psd-timelapse job result

# Launch Interactive Terminal Studio
psd-timelapse studio
```

### Python API

```python
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.system.taxonomy_system_vo import RenderRequestVO
from modules.system.src.root_system_container import SystemContainer

container = SystemContainer()
controller = container.orchestrator
handle = controller.start_render(
    RenderRequestVO(input_path=PsdFilePathVO(value="fixtures/sycan-front-shirt.psd"))
)
result = controller.wait_for_completion(handle.run_id)
```

---

## 🧩 Modules

| Module         | Responsibility                                                  | Docs                             | Status                                       |
| -------------- | --------------------------------------------------------------- | -------------------------------- | -------------------------------------------- |
| `scripting`    | PSD parsing, classification, timeline, manifest                 | [FRD](modules/scripting/FRD.md)  | [BACKLOG](modules/scripting/BACKLOG.md)      |
| `animator`     | Motion keyframes, brush reveal, manifest forward                | [FRD](modules/animator/FRD.md)   | [BACKLOG](modules/animator/BACKLOG.md)       |
| `compositor`   | Canvas mapping, UI planes, design mockup, camera → scene stream | [FRD](modules/compositor/FRD.md) | [BACKLOG](modules/compositor/BACKLOG.md)     |
| `renderer`     | Render context, surface cache, rasterization, H.264 encode      | [FRD](modules/renderer/FRD.md)   | [BACKLOG](modules/renderer/BACKLOG.md)       |
| `system`       | Sequential controller, config, logs, progress, cancel           | [FRD](modules/system/FRD.md)     | [BACKLOG](modules/system/BACKLOG.md)         |
| `cli`          | Smart CLI surfaces and interactive terminal studio              | [FRD](modules/cli/FRD.md)        | [BACKLOG](modules/cli/BACKLOG.md)            |
| `api`          | Web API transport for the web UI (local + hosted)               | [FRD](modules/api/FRD.md)        | [BACKLOG](modules/api/BACKLOG.md)            |
| `shared`       | Pure ABC contracts, protocols, taxonomy, domain value objects   | [FRD](modules/shared/FRD.md)     | [BACKLOG](modules/shared/BACKLOG.md)         |
| `packages/*`   | Web UI feature units: built `shared shell input config run progress errors output`, spec-only `auth tenant upload jobs` | [README](packages/README.md) | [BACKLOG](packages/BACKLOG.md) |

---

## 🌐 Web API Surface (P1)

PSD Timelapse Engine exposes a typed HTTP API with server-sent progress events for frontend and headless service integrations.

```bash
# Start Web API server
psd-api --port 8000
```

---

## 🧪 Testing

```bash
# Run all module test suites
pytest modules/

# Run single module tests
cd modules/scripting && pytest
cd modules/compositor && pytest
cd modules/renderer && pytest

# CLI End-to-End Render Test
python3 modules/root_cli_main_entry.py render fixtures/sycan-front-shirt.psd
```

See [TEST.md](TEST.md) for full testing strategy and acceptance criteria.

---

## 📐 Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│                        Surface Layer                        │
│   CLI  ·  Web API  ·  Web UI feature units (TS)  ·  Hosted SaaS mode  │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                      System Controller                      │
│   Config · Logs · State · Progress · Cancel · Cleanup       │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────┬───────────────┼───────────────┬────────────────┐
│            │               │               │                │
▼            ▼               ▼               ▼                ▼
Scripting   Animator    Compositor       Renderer           API
  │            │        Canvas Map       Render Context   (Local +
  │            │        Interaction UI   Surface Cache     Hosted)
  │            │        Photoshop UI     Rasterizer           │
  │            │        Design Mockup    FFmpeg Encode        │
  │            │        Camera Project         │              │
  ▼            ▼             │                 │              │
Manifest   Keyframes   SceneFrame Stream ──────┘              │
                             │                                │
                             ▼                                ▼
                            MP4                           Surfaces
```

---

## 📜 Documentation

- [PRD](PRD.md) — Product requirements and tiered roadmap
- [BACKLOG](BACKLOG.md) — Cross-cutting status plus links to one backlog per feature
- [ARCHITECTURE](ARCHITECTURE.md) — System architecture and module boundaries
- [AGENTS](AGENTS.md) — AI agent operational guide and skill directory
- [DEBUGGING](DEBUGGING.md) — Diagnostic commands, safe-area and geometry debug
- [TEST](TEST.md) — Testing strategy and acceptance criteria
- [DEPLOYMENT](DEPLOYMENT.md) — Install, smoke test, API service, release flow
- [CLI FRD](modules/cli/FRD.md) — CLI commands, JSON error envelope, exit-code behavior
- [RULES_AES](.agents/rules/RULES_AES.md) — 24 AES architecture rules
- [SKILL](SKILL.md) — lint-arwaky CLI reference behind the self-lint gate
- [MIGRATION_PYTHON](MIGRATION_PYTHON.md) — skill-driven migration of a Python project onto AES
- [MIGRATION_TYPESCRIPT](MIGRATION_TYPESCRIPT.md) — the same migration flow for TypeScript packages
- Quality rules: [RULES_RUFF](.agents/rules/RULES_RUFF.md) · [RULES_MYPY](.agents/rules/RULES_MYPY.md) · [RULES_BANDIT](.agents/rules/RULES_BANDIT.md) · [RULES_RADON](.agents/rules/RULES_RADON.md) · [RULES_TSC](.agents/rules/RULES_TSC.md) · [RULES_ESLINT](.agents/rules/RULES_ESLINT.md) · [RULES_CLIPPY](.agents/rules/RULES_CLIPPY.md) · [RULES_RUSTFMT](.agents/rules/RULES_RUSTFMT.md) · [RULES_CARGO_AUDIT](.agents/rules/RULES_CARGO_AUDIT.md)
- [Skills index](.agents/skills/README.md) — guided workflows for creating or auditing each AES layer

---

## 🤝 Contributing

All changes must preserve:

- **Determinism** — identical input → identical output
- **Single active job** — no parallel render jobs in P0/P1/P2
- **Module ownership** — capabilities stay in their owning module
- **Coordinate contract** — Canvas Mapping is the shared coordinate source

---

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

## Prerequisites

{...}

## Quick Start

{...}

## Available Scripts/Commands

{...}

## Configuration

{...}
