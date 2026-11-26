---
trigger: always
description: "PSD Timelapse operational guide."
---

# AGENTS — PSD Timelapse

## Agent Overview

PSD Timelapse converts PSD layer trees into MP4 renders: a human author's Photoshop document is read, animated through controller orchestration, rasterized by the compositor, encoded by the renderer, and written to MP4 output. PRD.md wins on ambiguity; the CLI gate matches scripts/ci_local.sh exactly. CI is fully local: never create or modify GitHub Actions workflow files (ci.yml, labeler.yml, nightly.yml); run bash scripts/ci_local.sh before every push. GitHub hosts the repository and releases (release.yml on tag push) and Mergify manages PR merges; it runs no CI.

## Runtime

| Aspect | Detail |
|--------|--------|
| Language | Python >= 3.14 |
| Environment | Isolated XDG venv at `$HOME/.local/share/psd-timelapse/venv` (uv); in-tree `.venv` is a symlink, never create another in-tree venv |
| Artifacts | `.mp4` via the default output path; never `/tmp` |
| Package Manager | uv, with `uv.lock` |
| Version Probe | `python --version` |
| Setup | `uv sync` |
| Activation | `export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv"` |

## Project Structure

```text
.
├── PRD.md                    # Product scope and source of truth
├── ROADMAP.md                # Priority phasing and dependencies
├── ARCHITECTURE.md           # Layer boundaries and allowed dependencies
├── CONTRIBUTING.md           # Setup and ship conventions
├── modules/                  # Python members (AES 7-layer)
│   ├── root_cli_main_entry.py    # CLI entrypoint + dispatch
│   ├── root_api_main_entry.py    # FastAPI entrypoint
│   ├── animator/                 # PSD layer → animator manifest (FRD + BACKLOG)
│   ├── api/                      # Local HTTP transport over System + Scripting
│   ├── cli/                      # Command-line and interactive studio surface
│   ├── compositor/               # Scene assembly and frame composition
│   ├── renderer/                 # Rasterization and video encoding
│   ├── scripting/                # PSD parsing, classification, timeline
│   ├── shared/                   # Cross-member VOs, errors, utilities, contracts
│   └── system/                   # Controller, config, pipeline, workspace
├── packages/                 # TypeScript web members
│   ├── shared/                   # Shared styles and tokens
│   ├── gallery/                  # Render gallery surface
│   ├── home/                     # Public landing surface
│   ├── queue/                    # Run queue surface
│   └── studio/                   # Interactive studio surface
├── scripts/                  # CI and fixture helper scripts
├── fixtures/                 # Sample PSDs and manifests for tests
└── assets/                   # Reference images, icons, fonts
```

## Commands

| Category | Command | Scope | CI Gate |
|----------|---------|-------|---------|
| Test (all) | `npm test -- --run` | All | ci_local.sh: web-ui |
| Test (unit) | `uv run pytest modules/` | One unit | ci_local.sh: pytest |
| Test (file) | `uv run pytest modules/<member>/tests/<file>.py` | One file | ci_local.sh: pytest |
| Lint | `uv run ruff check modules/` | All | ci_local.sh: ruff |
| Lint | `uv run ruff format --check modules/` | All | ci_local.sh: ruff |
| Type Check | `uv run mypy` | All | ci_local.sh: mypy |
| Arch Scan | `lint-arwaky-cli scan .` | All | ci_local.sh: self-lint |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Product scope and source of truth | [PRD.md](PRD.md) |
| ROADMAP.md | How the priority progresses | [ROADMAP.md](ROADMAP.md) |
| README.md | Developer operation | [README.md](README.md) |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
| CONTRIBUTING.md | How to set up and ship a change | [CONTRIBUTING.md](CONTRIBUTING.md) |
