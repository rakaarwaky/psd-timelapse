# README — PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The pipeline runs PSD → Scripting → Animator → Compositor → Renderer → MP4. Output is H.264, 1080x1920, 30fps, CRF 18.

Compositing and rendering are delegated to [EffectCraft](https://github.com/storytold/effectcraft). The Compositor crate shells out to `effectcraft-cli` to build an EffectCraft `.ecproj` composition (PSD import, timeline shifts, keyframes, 3D camera) and then runs `effectcraft-cli render` to produce the frames that the Renderer encodes to MP4.

## Prerequisites

- Rust 1.95+ (`rustc --version`)

 

- [EffectCraft](https://github.com/storytold/effectcraft) CLI (`effectcraft-cli`) on PATH (compositing and frame rendering)

## Quick Start


| Step | Action         | Command                                                                              |
| ---- | -------------- | ------------------------------------------------------------------------------------ |
| 1    | Build          | `cargo build --workspace`                                                            |
| 2    | Run tests      | `cargo test --workspace`                                                             |
| 3    | Lint           | `cargo clippy --workspace --all-targets -- -D warnings` and `lint-arwaky-cli scan .` |
| 4    | Local CI gate  | `bash scripts/ci.sh`                                                                 |
| 5    | Install binary | `./scripts/install.sh` (builds via cargo, links into `~/.local/bin`)                 |


## Reference


| Artifact        | Purpose                                   | Link                               |
| --------------- | ----------------------------------------- | ---------------------------------- |
| PRD.md          | Product scope and source of truth         | [PRD.md](PRD.md)                   |
| ROADMAP.md      | How the priority progresses               | [ROADMAP.md](ROADMAP.md)           |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
| TEST.md         | Test suite guidelines and verification    | [TEST.md](TEST.md)                 |
