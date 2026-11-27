# README — PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4, orchestrated by the System Controller. Output is H.264, 1080x1920, 30fps, CRF 18.

## Prerequisites

- Python >= 3.14 (`python --version`)
- uv
- Node 24+ and npm

## Quick Start

| Step | Action                  | Command                                                                                          |
|------|-------------------------|--------------------------------------------------------------------------------------------------|
| 1    | Install dependencies    | `export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv" && uv sync`                |
| 2    | Run tests               | `uv run pytest modules/` (Python) and `npm test -- --run` (Web UI)                                |
| 3    | Lint                    | `uv run ruff check modules/` and `lint-arwaky-cli scan packages/ modules/`                        |

## Reference

| Artifact        | Purpose                                  | Link                            |
|-----------------|------------------------------------------|---------------------------------|
| PRD.md          | Product scope and source of truth        | [PRD.md](PRD.md)                |
| ROADMAP.md      | How the priority progresses              | [ROADMAP.md](ROADMAP.md)        |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies| [ARCHITECTURE.md](ARCHITECTURE.md) |
| TEST.md         | Test suite guidelines and verification   | [TEST.md](TEST.md)              |

PRD.md wins on ambiguity.
# webhook trigger test
