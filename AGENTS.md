---
trigger: always
description: "PSD Timelapse operational guide."
---

# AGENTS — PSD Timelapse

## Agent Overview

PSD Timelapse converts PSD layer trees into MP4 renders: a human author's Photoshop document is read, animated through controller orchestration, rasterized by the compositor, encoded by the renderer, and written to MP4 output. PRD.md wins on ambiguity; the CLI gate matches scripts/ci.sh exactly. Run `bash scripts/ci.sh` before every push; GitHub Actions (`.github/workflows/ci.yml`) runs `lint-arwaky-cli`, `cargo test --workspace`, and `cargo clippy` on push/PR to `main`, `.github/workflows/perf-gate.yml` runs the separately scheduled, report-only `cargo bench` performance gate, `release.yml` handles tag releases, and Mergify manages PR merges.

## Runtime

| Aspect | Detail |
|--------|--------|
| Language | Rust 1.95 (edition 2024, workspace resolver 3) |
| Environment | cargo workspace at the repo root; `crates/` holds the members |
| Artifacts | `.mp4` via the default output path; never `/tmp` |
| Package Manager | cargo, with `Cargo.lock` |
| Version Probe | `cargo --version` / `rustc --version` |
| Setup | `cargo build --workspace` |
| Activation | cargo toolchain installed on PATH; no activation step needed (no venv) |

## Project Structure

```text
.
├── PRD.md                    # Product scope and source of truth
├── ROADMAP.md                # Priority phasing and dependencies
├── ARCHITECTURE.md           # Layer boundaries and allowed dependencies
├── CONTRIBUTING.md           # Setup and ship conventions
├── crates/                   # Rust members (AES 7-layer)
│   ├── shared/               # Cross-member VOs, errors, utilities, contracts
│   ├── scripting/            # PSD parsing, classification, timeline
│   ├── animator/             # Brush/drag keyframes, manifests (FRD + BACKLOG)
│   ├── compositor/           # Scene assembly, EffectCraft project generation
│   ├── job/                  # Job registry: run/list/status/cancel
│   ├── workspace/            # Workspace preparation (init)
│   └── cli/                  # `psd-timelapse` binary (job, init, debug, help)
├── scripts/                  # CI and fixture helper scripts (bash + parity harness)
├── fixtures/                 # Sample PSDs, golden MP4s, and parity floor
└── assets/                   # Reference images, icons, fonts
```

## Commands

| Category | Command | Scope | CI Gate |
|----------|---------|-------|---------|
| Test (all) | `cargo test --workspace` | All Rust crates | ci.sh: cargo test |
| Test (crate) | `cargo test -p psd-<member>` | One crate | ci.sh: cargo test |
| Lint (fmt) | `cargo fmt --all -- --check` | All | ci.sh: cargo fmt |
| Lint (clippy) | `cargo clippy --workspace --all-targets -- -D warnings` | All | ci.sh: clippy |
| Arch Scan | `lint-arwaky-cli scan .` | All | ci.sh: self-lint |
| Perf Gate | `cargo bench --workspace` | Compositor hot paths | .github: perf-gate (nightly, report-only until a baseline is agreed) |
| Parity Gate | `python3 scripts/parity_check.py check` | Fixture corpus (golden MP4s + PSNR floor) | PR 10 gate (see `scripts/parity_check.py` docstring for tolerances) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Product scope and source of truth | [PRD.md](PRD.md) |
| ROADMAP.md | How the priority progresses | [ROADMAP.md](ROADMAP.md) |
| README.md | Developer operation | [README.md](README.md) |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
| CONTRIBUTING.md | How to set up and ship a change | [CONTRIBUTING.md](CONTRIBUTING.md) |