---
trigger: always
description: "PSD Timelapse operational guide. PRD.md wins on ambiguity."
---

# AGENTS — PSD Timelapse

## Agent Overview

PSD Timelapse converts PSD layer trees into MP4 renders: a human author's Photoshop document is read, animated through controller orchestration, rasterized by the compositor, encoded by the renderer, and written to MP4 output. PRD.md wins on ambiguity; the CLI gate matches ci.yml exactly.

## Runtime


| Aspect          | Detail                                                                                                                             |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Language        | Python &gt;= 3.14                                                                                                                  |
| Environment     | Isolated XDG venv at `$HOME/.local/share/psd-timelapse/venv` (uv); in-tree `.venv` is a symlink, never create another in-tree venv |
| Artifacts       | `.mp4` via the default output path; never `/tmp`                                                                                   |
| Package Manager | uv, with `uv.lock`                                                                                                                 |
| Version Probe   | `python --version`                                                                                                                 |
| Setup           | `uv sync`                                                                                                                          |
| Activation      | `export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv"`                                                            |


## Project Structure

```text
.
├── modules/                          # Python feature and shared packages
│   ├── cli/                          # CLI surface (PSD → MP4 pipeline entry point)
│   ├── scripting/                    # PSD read, layer classification, timing, manifest
│   ├── animator/                     # cinematic motion generation
│   ├── compositor/                   # scene graph frames, Canvas Mapping
│   ├── renderer/                     # H.264 encoding
│   ├── system/                       # System Controller, job orchestration
│   ├── api/                          # hosted API surface (spec, P3)
│   └── shared/                       # shared kernel: domain contracts + VOs
├── packages/                         # TypeScript Web UI feature units (Vite + React)
└── fixtures/                         # PSD test fixtures
```

## Commands


| Category    | Command                                                                | Scope    | CI Gate              |
| ----------- | ---------------------------------------------------------------------- | -------- | -------------------- |
| Test (all)  | `npm test -- --run`                                                    | All      | ci.yml: web-ui       |
| Test (unit) | `uv run pytest modules/`                                               | One unit | ci.yml: python-tests |
| Test (file) | `uv run pytest modules/<member>/tests/<file>.py`                       | One file | ci.yml: python-tests |
| Lint        | `uv run ruff check modules/` and `uv run ruff format --check modules/` | All      | ci.yml: lint         |
| Type Check  | `uv run mypy`                                                          | All      | ci.yml: lint         |
| Arch Scan   | `lint-arwaky-cli scan .`                                               | All      | ci.yml: self-lint    |


## Reference


| Artifact        | Purpose                                   | Link                               |
| --------------- | ----------------------------------------- | ---------------------------------- |
| PRD.md          | Product scope and source of truth         | [root_psd_timelapse_entry.md](root_psd_timelapse_entry.md)                   |
| ROADMAP.md      | How the priority progresses               | [root_psd_timelapse_container.md](root_psd_timelapse_container.md)           |
| README.md       | Developer operation                       | [README.md](README.md)             |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
| CONTRIBUTING.md | How to set up and ship a change           | [CONTRIBUTING.md](CONTRIBUTING.md) |
