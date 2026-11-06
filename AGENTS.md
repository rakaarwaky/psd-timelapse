---
trigger: always
description: "PSD Timelapse operational guide. PRD.md wins on ambiguity."
---

# PSD Timelapse

## Agent Overview

PSD Timelapse converts PSD layer trees into MP4 renders. A human author's Photoshop document is read, animated through controller orchestration, rasterized by the compositor, encoded by the renderer, and written to MP4 output.

## Reference

PRD.md wins on ambiguity. The CLI gate matches ci.yml exactly: ruff check, ruff format --check, mypy per module config, lint-arwaky-cli scan on modules/ and packages/.

## Runtime

- Python >=3.14. Use the isolated XDG virtualenv set below. In-tree `.venv` is a symlink; do not create another in-tree venv.
- Never use `/tmp` for renders, use the default output path instead.

```bash
python --version
export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv"
uv sync
```

## Language

Python >=3.14.

## Environment

XDG: `$HOME/.local/share/psd-timelapse/venv`

## Artifacts

.mp4 output via default output path; never `/tmp`.

## Package Manager

uv

## Version Probe

`python --version`

## Setup

`uv sync`

## Activation

`export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv"`

## Project Structure

`modules/` holds Python feature and shared packages; `packages/` holds TypeScript feature units; `crates/` is reserved for Rust.
