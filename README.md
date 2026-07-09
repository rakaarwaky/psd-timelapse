# PSD Timelapse (AES)

Implementation of the Agentic Engineering System (AES) architecture for PSD to Video rendering.

**Status**: IN DEVELOPMENT
**Version**: 2.0.0
**Last Updated**: 2026-06-30

## Workspace Structure

```
psd-timelapse/
├── modules/                  ← Python feature crates (AES 7-layer)
│   ├── shared/               ← Shared types across all features
│   │   └── src/
│   │       ├── common/       ← Types shared across ALL features
│   │       ├── scripting/    ← Shared types for scripting
│   │       ├── animator/     ← Shared types for animator
│   │       ├── compositor/   ← Shared types for compositor
│   │       ├── rendering/    ← Shared types for rendering
│   │       ├── system/       ← Shared types for system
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

## Architecture

This project strictly follows the AES 7-layer architecture:

| Layer                    | Prefix              | Description                             |
| ------------------------ | ------------------- | --------------------------------------- |
| **root**           | `root_`           | DI wiring, entry points                 |
| **surface**        | `surface_`        | CLI commands, API routes, MCP tools     |
| **agent**          | `agent_`          | Orchestrators, pipeline coordination    |
| **capabilities**   | `capabilities_`   | Business logic, use-case implementation |
| **infrastructure** | `infrastructure_` | Adapters, external tool wrappers        |
| **contract**       | `contract_`       | Port/Protocol/Aggregate interfaces      |
| **taxonomy**       | `taxonomy_`       | Value objects, entities, errors, events |

Import rule: `surface` → `agent` → `capabilities` / `infrastructure` → `contract` → `taxonomy`.

## Module Structure

Each module is a Python package with `pyproject.toml`:

| Module               | Purpose             | Key Components                                     |
| -------------------- | ------------------- | -------------------------------------------------- |
| **shared**     | Cross-feature types | `taxonomy_*_vo.py`, `contract_*_port.py`       |
| **scripting**  | PSD analysis        | Layer classifier, narrative planner, timeline      |
| **animator**   | Motion & animation  | Bezier paths, keyframe interpolation, brush stroke |
| **compositor** | Frame assembly      | Blend modes, layer ordering, cursor overlay        |
| **rendering**  | Video encoding      | FFmpeg pipeline, GPU/CPU strategies                |
| **system**     | Infrastructure      | Config, persistence, messaging, filesystem         |
| **cli**        | CLI interface       | Command-line entry point                           |
| **mcp**        | MCP server          | Model Context Protocol tools                       |
| **api**        | REST API            | FastAPI routes, WebSocket                          |

## Pipeline

```
PSD → [Scripting] → [Animator] → [Compositor] → [Rendering] → MP4
       planning      motion       assembly        encoding
```

## Development

### Install a module

```bash
cd modules/scripting
pip install -e ".[dev]"
```

### Run tests

```bash
cd modules/scripting
pytest

# From root — all modules
pytest modules/
```

### Lint (AES compliance)

```bash
lint-arwaky-cli scan modules/
```

### Run API server

```bash
cd modules/api
uvicorn src.main:app --reload
```

### Run MCP server

```bash
cd modules/mcp
python -m src.mcp_server
```

### Frontend (Vue 3)

```bash
cd packages/client-web
npm install && npm run dev

cd packages/dev-web
npm install && npm run dev
```

### Docker

```bash
docker compose up --build
```

Endpoints:

- Frontend: `http://localhost:8080`
- Backend API: `http://localhost:8000`
- API Documentation: `http://localhost:8000/docs`

## Production Deployment

```bash
cp .env.production .env
docker compose -f docker-compose.production.yml up -d
curl https://your-domain.com/api/system/health
```

| Service     | Description           |
| ----------- | --------------------- |
| Frontend    | Vue 3 Dashboard       |
| Backend API | FastAPI Backend       |
| API Docs    | Swagger Documentation |

## Validation

### AES Lint

```bash
lint-arwaky-cli check modules/
```

### Taxonomy Headers

```bash
python3 scripts/validate_taxonomy_headers.py
```

### Critical Validation

```bash
bash scripts/run_critical_validation.sh
```

## Migration Note

Architecture migrated from monolithic `src/` to workspace-based `modules/` + `packages/` following AES naming conventions. Legacy code preserved in `archive/` for reference.

---

*PSD Timelapse v2.0.0 — Agentic Engineering System (AES)*
*Raka Arwaky — Vision, Architecture, Authority.*

## See Also

| Document                                          | Role                                                                                       |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| [PRD.md](PRD.md)                                   | Strategic context — product vision, capability pipeline, feature matrix, technology stack |
| [ARCHITECTURE.md](ARCHITECTURE.md)                 | 7-layer hierarchy, workspace structure, dependency direction, naming philosophy            |
| [AGENTS.md](AGENTS.md)                             | Execution commands, test commands, module paths                                            |
| [MIGRATION_PYTHON.md](MIGRATION_PYTHON.md)         | Python module migration guide — structure, naming, import rules                           |
| [MIGRATION_TYPESCRIPT.md](MIGRATION_TYPESCRIPT.md) | TypeScript package migration guide — structure, naming, import rules                      |
| [SKILL.md](SKILL.md)                               | lint-arwaky CLI — AES compliance checking                                                 |
 
