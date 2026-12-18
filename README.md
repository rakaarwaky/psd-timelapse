# README — PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4. Output is H.264, 1080x1920, 30fps, CRF 18. The pipeline is fully Rust; the Python harness (`modules/`, `uv.lock`, `uv`) and the TypeScript `packages/` tree were removed in the migration cleanup, so `crates/` plus the shared `Cargo.lock` are the only build inputs.

## Prerequisites

- Rust 1.95+ (`rustc --version`)
- `ffmpeg`/`ffprobe` on PATH (MP4 encoding)

## Quick Start

| Step | Action                  | Command                                                                                          |
|------|-------------------------|--------------------------------------------------------------------------------------------------|
| 1    | Build                   | `cargo build --workspace`                                                                          |
| 2    | Run tests               | `cargo test --workspace`                                                                          |
| 3    | Lint                    | `cargo clippy --workspace --all-targets -- -D warnings` and `lint-arwaky-cli scan .`              |
| 4    | Local CI gate           | `bash scripts/ci.sh`                                                                              |
| 5    | Install binary          | `./scripts/install.sh` (builds via cargo, links into `~/.local/bin`)                              |

## Reference

| Artifact        | Purpose                                  | Link                            |
|-----------------|------------------------------------------|---------------------------------|
| PRD.md          | Product scope and source of truth        | [PRD.md](PRD.md)                |
| ROADMAP.md      | How the priority progresses              | [ROADMAP.md](ROADMAP.md)        |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies| [ARCHITECTURE.md](ARCHITECTURE.md) |
| TEST.md         | Test suite guidelines and verification   | [TEST.md](TEST.md)              |
