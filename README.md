<p align="center">
  <img src="docs/assets/logo.svg" alt="PSD Timelapse Engine" width="200" />
</p>

<h1 align="center">PSD Timelapse Engine</h1>

<p align="center">
  <b>Deterministic PSD-to-MP4 cinematic timelapse pipeline</b><br />
  <sub>Local-first core · AI-agent operable · SaaS-ready</sub>
</p>

<p align="center">
  <a href="https://github.com/your-org/psd-timelapse-engine/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/your-org/psd-timelapse-engine/ci.yml?branch=main&label=CI&logo=github&style=flat-square" alt="CI Status" />
  </a>
  <a href="https://github.com/your-org/psd-timelapse-engine/actions/workflows/e2e.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/your-org/psd-timelapse-engine/e2e.yml?branch=main&label=E2E&logo=github&style=flat-square" alt="E2E Status" />
  </a>
  <a href="https://codecov.io/gh/your-org/psd-timelapse-engine">
    <img src="https://img.shields.io/codecov/c/github/your-org/psd-timelapse-engine?logo=codecov&style=flat-square&label=Coverage" alt="Code Coverage" />
  </a>
  <a href="https://pypi.org/project/psd-timelapse/">
    <img src="https://img.shields.io/pypi/v/psd-timelapse?logo=pypi&style=flat-square&label=PyPI" alt="PyPI Version" />
  </a>
  <a href="https://www.npmjs.com/package/@psd-timelapse/dashboard">
    <img src="https://img.shields.io/npm/v/@psd-timelapse/dashboard?logo=npm&style=flat-square&label=Dashboard" alt="Dashboard NPM" />
  </a>
  <a href="https://www.npmjs.com/package/@psd-timelapse/client">
    <img src="https://img.shields.io/npm/v/@psd-timelapse/client?logo=npm&style=flat-square&label=Client" alt="Client NPM" />
  </a>
  <a href="https://www.python.org/">
    <img src="https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&style=flat-square" alt="Python" />
  </a>
  <a href="https://www.typescriptlang.org/">
    <img src="https://img.shields.io/badge/TypeScript-5.0%2B-blue?logo=typescript&style=flat-square" alt="TypeScript" />
  </a>
  <a href="https://github.com/your-org/psd-timelapse-engine/blob/main/LICENSE">
    <img src="https://img.shields.io/github/license/your-org/psd-timelapse-engine?style=flat-square" alt="License" />
  </a>
  <a href="https://github.com/your-org/psd-timelapse-engine/releases">
    <img src="https://img.shields.io/github/v/release/your-org/psd-timelapse-engine?style=flat-square&label=Release" alt="Release" />
  </a>
</p>

---

## 🎬 Overview

**PSD Timelapse Engine** is a deterministic pipeline that converts a single `.psd` file into a cinematic 9:16 timelapse `.mp4`. It reads the layer structure, sequences animations based on layer order, generates cinematic motion, and composes the final scene — all without manual screen recording.

```text
PSD → Scripting → Animator → Compositor → MP4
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
- **Local-first** — no cloud, no accounts, no queue required for P0
- **Automated & headless** — Web API, CLI automation, machine-readable contracts
- **SaaS-ready** — hosted dashboard, multi-tenant, queued rendering in P3

---

## 🗂 Project Structure

```text
psd-timelapse-engine/
├── modules/
│   ├── scripting/        # PSD parse, classify, timeline, manifest
│   ├── animator/         # Motion keyframes, brush reveal, manifest forward
│   ├── compositor/       # Canvas mapping, UI, design, camera → SceneFrame stream
│   ├── renderer/         # Render context, surface cache, rasterization, FFmpeg encode
│   ├── system/           # Sequential controller, config, logs, progress, cancel
│   └── api/              # Web API transport (local + hosted profiles)
├── packages/
│   ├── dashboard/        # P2 local admin dashboard (TypeScript)
│   └── client/           # P3 hosted SaaS web client (TypeScript)
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── fixtures/             # PSD test fixtures
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   └── TEST.md
├── README.md
├── pyproject.toml
└── package.json
```

---

## 🚀 Roadmap

| Tier         | Audience                       | Surface             | Status                    |
| ------------ | ------------------------------ | ------------------- | ------------------------- |
| **P0** | Developer / power user         | Local CLI           | ✅ Core pipeline complete |
| **P1** | Integration engineer / backend | Web API (REST/WS)   | 🔧 In progress            |
| **P2** | Product owner / admin          | Local web dashboard | 📋 Planned                |
| **P3** | End-user / customer            | Hosted SaaS web app | 🗓 Future                 |

See [PRD.md](docs/PRD.md) for full tier contracts and acceptance criteria.

---

## 🛠 Installation

### Prerequisites

- Python 3.11+
- Node.js 18+ (for Dashboard/Client)
- FFmpeg installed and available on `$PATH`
- GPU with ModernGL support (recommended)

### CLI (P0)

```bash
pip install psd-timelapse
```

### Development

```bash
git clone https://github.com/your-org/psd-timelapse-engine.git
cd psd-timelapse-engine

# Python backend
uv sync
uv run pytest

# TypeScript frontends
npm install
npm run build --workspace=@psd-timelapse/dashboard
npm run build --workspace=@psd-timelapse/client
```

---

## 📖 Usage

### CLI

The local CLI is available through the installed `psd-timelapse` entrypoint or directly through `python modules/root_cli_main_entry.py`.

```bash
psd-timelapse system run input.psd --output output.mp4
```

### Diagnostic commands

```bash
psd-timelapse scripting parse input.psd
psd-timelapse scripting classify input.psd
psd-timelapse scripting validate input.psd
psd-timelapse scripting run-pipeline input.psd
psd-timelapse animator input.psd
psd-timelapse system status
psd-timelapse system progress
psd-timelapse system result
```

### Python API

```python
from psd_timelapse import render

result = render(
    input_path="input.psd",
    output_path="output.mp4",
    resolution=(1080, 1920),
    fps=30,
)

print(result.state)  # COMPLETED
print(result.output_path)
```

---

## 🧩 Modules

| Module         | Responsibility                                        | Docs                            |
| -------------- | ----------------------------------------------------- | ------------------------------- |
| `scripting`  | PSD parsing, classification, timeline, manifest       | [FRD](modules/scripting/FRD.md)  |
| `animator`   | Motion keyframes, brush reveal, manifest forward      | [FRD](modules/animator/FRD.md)   |
| `compositor` | Canvas mapping, UI planes, design mockup, camera → scene stream | [FRD](modules/compositor/FRD.md) |
| `renderer`   | Render context, surface cache, rasterization, H.264 encode | [FRD](modules/renderer/FRD.md)    |
| `system`     | Sequential controller, config, logs, progress, cancel | [FRD](modules/system/FRD.md)     |
| `api`        | Web API transport for dashboard & client              | [FRD](modules/api/FRD.md)        |
| `dashboard`  | Local admin dashboard                                 | [FRD](packages/dashboard/FRD.md) |
| `client`     | Hosted SaaS web client                               | [FRD](packages/client/FRD.md)    |

---

## 🌐 Web API Surface (P1)

PSD Timelapse Engine exposes a typed HTTP / WebSocket API for frontend and headless service integrations.

```bash
# Start Web API server
psd-api --port 8000
```

---

## 🧪 Testing

```bash
# Unit tests
uv run pytest tests/unit

# Integration tests (P0 pipeline)
uv run pytest tests/integration/test_p0_psd_to_mp4.py

# E2E tests
uv run pytest tests/e2e

# TypeScript frontend tests
npm test --workspace=@psd-timelapse/dashboard
npm test --workspace=@psd-timelapse/client
```

See [TEST.md](docs/TEST.md) for full testing strategy and golden-frame baselines.

---

## 📐 Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│                        Surface Layer                         │
│   CLI  ·  Web API  ·  Dashboard (TS)  ·  SaaS Client (TS)   │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────┐
│                      System Controller                       │
│   Config · Logs · State · Progress · Cancel · Cleanup       │
└────────────────────────────┬────────────────────────────────┘
                             │
┌────────────┬───────────────┼───────────────┬──────────────┐
│            │               │               │              │
▼            ▼               ▼               ▼              ▼
Scripting   Animator    Compositor        API          Surface
  │            │        Canvas Map       (Local +      Consumers
  │            │        Interaction UI    Hosted)
  │            │        Photoshop UI
  │            │        Design Mockup
  │            │        Camera Projection
  │            │        Technical Render
  ▼            ▼        FFmpeg Encode
Manifest   Keyframes       │
                           ▼
                         MP4
```

---

## 📜 Documentation

- [PRD](docs/PRD.md) — Product requirements and tiered roadmap
- [ARCHITECTURE](docs/ARCHITECTURE.md) — System architecture and module boundaries
- [TEST](docs/TEST.md) — Testing strategy and golden frames
- [AGENT](docs/AGENT.md) — AI agent integration guide
- [CHANGELOG](CHANGELOG.md) — Version history

---

## 🤝 Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting PRs.

All changes must preserve:

- **Determinism** — identical input → identical output
- **Single active job** — no parallel render jobs in P0/P1/P2
- **Module ownership** — capabilities stay in their owning module
- **Coordinate contract** — Canvas Mapping is the shared coordinate source

---

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---
