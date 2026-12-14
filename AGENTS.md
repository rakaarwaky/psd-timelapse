---
trigger: always
description: "PSD Timelapse operational guide."
---

# AGENTS — PSD Timelapse

## Agent Overview

PSD Timelapse converts PSD layer trees into MP4 renders: a human author's Photoshop document is read, animated through controller orchestration, rasterized by the compositor, encoded by the renderer, and written to MP4 output. PRD.md wins on ambiguity; the CLI gate matches scripts/ci.sh exactly. Run `bash scripts/ci.sh` before every push; GitHub Actions (`.github/workflows/ci.yml`) runs `lint-arwaky-cli` and `pytest` on push/PR to `main`, `.github/workflows/perf-gate.yml` runs the separately scheduled, report-only performance gate defined in `scripts/perf_gate.py`, `release.yml` handles tag releases, and Mergify manages PR merges.

## Runtime

| Aspect | Detail |
|--------|--------|
| Language | Rust >= 1.95 (edition 2024, workspace resolver 3); Python >= 3.14 retained for `modules/` during migration |
| Environment | Isolated XDG venv at `$HOME/.local/share/psd-timelapse/venv` (uv); in-tree `.venv` is a symlink, never create another in-tree venv |
| Artifacts | `.mp4` via the default output path; never `/tmp` |
| Package Manager | uv, with `uv.lock` (Python); cargo, with `Cargo.lock` (Rust workspace in `crates/`) |
| Version Probe | `cargo --version` / `rustc --version`; `python --version` for the retained Python harness |
| Setup | `uv sync` (Python) and `cargo build --workspace` (Rust) |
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
│   ├── debug/                    # Visual-debug frames: mockup, cursor, UI, inspect
│   ├── renderer/                 # Rasterization and video encoding
│   ├── scripting/                # PSD parsing, classification, timeline
│   ├── shared/                   # Cross-member VOs, errors, utilities, contracts
│   └── system/                   # Controller, config, pipeline, workspace
├── packages/                 # TypeScript web members
│   ├── auth/                     # Login surface and auth exports
│   ├── client/                   # Typed HTTP and SSE client capabilities
│   ├── footer/                   # Shared footer surface
│   ├── gallery/                  # Render gallery surface
│   ├── header/                   # Shared header and hero surface
│   ├── home/                     # Public landing surface
│   ├── psd/                      # Client-side PSD parser and layer utilities
│   ├── queue/                    # Run queue surface
│   ├── shared/                   # Shared styles, tokens, and session utilities
│   ├── shell/                    # Shared page shell layout
│   └── studio/                   # Interactive studio surface
├── scripts/                  # CI and fixture helper scripts
├── fixtures/                 # Sample PSDs and manifests for tests
└── assets/                   # Reference images, icons, fonts
```

## Commands

| Category | Command | Scope | CI Gate |
|----------|---------|-------|---------|
| Test (all) | `uv run pytest modules/ -q` | All Python members | ci.sh: pytest |
| Test (unit) | `uv run pytest modules/<member>/tests/ -q` | One member | ci.sh: pytest |
| Test (file) | `uv run pytest modules/<member>/tests/<file>.py` | One file | ci.sh: pytest |
| Web Test | `npm test -- --run` | All packages | .github: web-ui |
| Lint | `uv run ruff check modules/` | All | ci.sh: ruff |
| Type Check | `uv run mypy --explicit-package-bases --ignore-missing-imports modules/scripting/src modules/shared/src` | All | ci.sh: mypy |
| Security | `uv run bandit -r modules -x "*/tests/*"` | All | ci.sh: bandit |
| Arch Scan | `lint-arwaky-cli scan .` | All | ci.sh: self-lint |
| Perf Gate | `uv run python scripts/perf_gate.py --runs 25 --warmup 3` | Compositor hot paths | .github: perf-gate (nightly, report-only until a baseline is agreed) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Product scope and source of truth | [PRD.md](PRD.md) |
| ROADMAP.md | How the priority progresses | [ROADMAP.md](ROADMAP.md) |
| README.md | Developer operation | [README.md](README.md) |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
| CONTRIBUTING.md | How to set up and ship a change | [CONTRIBUTING.md](CONTRIBUTING.md) |
