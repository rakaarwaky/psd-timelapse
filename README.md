# README — PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4, orchestrated by the System Controller. Output is H.264, 1080x1920, 30fps, CRF 18. The pipeline is fully Rust; the Python harness and its toolchain (`pyproject.toml`, `uv.lock`, `modules/`) were removed in the PR 10 cleanup.

## Prerequisites

- Rust 1.95+ (`rustc --version`)
- Node 24+ and npm (Web UI)
- Python 3 + `ffmpeg`/`ffprobe` (only for the `scripts/parity_check.py` parity harness)

## Quick Start

| Step | Action                  | Command                                                                                          |
|------|-------------------------|--------------------------------------------------------------------------------------------------|
| 1    | Build                   | `cargo build --workspace`                                                                          |
| 2    | Run tests               | `cargo test --workspace` and `npm test -- --run` (Web UI)                                        |
| 3    | Lint                    | `cargo clippy --workspace --all-targets -- -D warnings` and `lint-arwaky-cli scan .`              |
| 4    | Local CI gate           | `bash scripts/ci.sh`                                                                              |

## Reference

| Artifact        | Purpose                                  | Link                            |
|-----------------|------------------------------------------|---------------------------------|
| PRD.md          | Product scope and source of truth        | [PRD.md](PRD.md)                |
| ROADMAP.md      | How the priority progresses              | [ROADMAP.md](ROADMAP.md)        |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies| [ARCHITECTURE.md](ARCHITECTURE.md) |
| TEST.md         | Test suite guidelines and verification   | [TEST.md](TEST.md)              |

PRD.md wins on ambiguity.
