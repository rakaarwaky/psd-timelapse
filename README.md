# README — PSD Timelapse

## Project Overview

PSD Timelapse converts Adobe Photoshop `.psd` layer trees into `.mp4` video renders. The target pipeline is PSD → Scripting → Animator → Compositor → EffectCraft render queue → MP4 (H.264, 1080x1920, 30fps, CRF 18). This end-to-end flow is not yet implemented.

Compositing and rendering are delegated to [EffectCraft](https://github.com/storytold/effectcraft). The Compositor crate drives `effectcraft-cli` over the configured transport to build an EffectCraft `.ecproj` composition (PSD import, timeline shifts, keyframes, 3D camera). Transport selection is `mcp-stdio` (persistent headless JSON-RPC 2.0, default) or `fake` (in-memory, tests only), set via `--effectcraft-transport <mcp-stdio|fake>` or `EFFECTCRAFT_TRANSPORT`; an unrecognized value warns and falls back to `mcp-stdio`. The intended encoder is EffectCraft's render queue, but invoking it and configuring its MP4 settings are not yet implemented. `job render` invokes `effectcraft-cli render` on the `.ecproj` produced by preparation; `job run` queues the job record that `job render` consumes.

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
