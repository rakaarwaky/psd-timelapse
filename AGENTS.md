---
trigger: always
description: "PSD Timelapse operational guide."
---

# AGENTS — PSD Timelapse

## Agent Overview

PSD Timelapse converts PSD layer trees into MP4 renders: a Photoshop document is read by the scripting crate, animated by the animator crate, assembled and rasterized by the compositor crate, and encoded to MP4 output. PRD.md wins on ambiguity; the local gate `bash scripts/ci.sh` matches the CI workflow exactly. GitHub Actions (`.github/workflows/ci.yml`) runs `lint-arwaky-cli` and the Rust gate on push/PR to `main`, `.github/workflows/perf-gate.yml` runs the separately scheduled, report-only cargo-bench performance gate, and `release.yml` handles tag releases. Mergify manages PR merges.

## Runtime

| Aspect | Detail |
|--------|--------|
| Language | Rust, edition 2024, MSRV 1.95 |
| Environment | Local development, CI (GitHub Actions) |
| Artifacts | MP4 renders, JSON manifests, debug frames |
| Package Manager | Cargo, with `Cargo.lock` |
| Version Probe | `cargo --version` |
| Setup | `rustup default stable` (MSRV >= 1.95) |
| Activation | `bash scripts/install.sh` (strict XDG, cargo-built) |

## Project Structure

```text
.
├── PRD.md                    # Product scope and source of truth
├── ROADMAP.md                # Priority phasing and dependencies
├── ARCHITECTURE.md           # Layer boundaries and allowed dependencies
├── CONTRIBUTING.md           # Setup and ship conventions
├── Cargo.toml                # Workspace manifest ([workspace.package] v0.1.0)
├── crates/                   # Rust crates (AES 7-layer)
│   ├── shared/               # Cross-crate VOs, errors, constants
│   ├── scripting/            # PSD parsing, classification, timeline
│   ├── animator/             # PSD layer → animator manifest
│   ├── compositor/           # Scene assembly, frame composition, rasterization
│   ├── job/                  # Job queue: run, cancel, status, list
│   ├── workspace/            # Workspace layout, PSD input, gitignore
│   ├── cli/                  # psd-timelapse CLI surface
│   ├── tui/                  # psd-timelapse TUI surface (interactive screen)
│   └── root_cli_main_entry.rs
├── scripts/                  # ci.sh, install.sh, bump.sh, changelog.sh
├── fixtures/                 # Sample PSDs for tests
├── docs/                     # Rust migration plan and notes
└── artifacts/                # Rendered outputs
```

## Commands

| Category      | Command                                     | Scope           | CI Gate             |
| ------------- | ------------------------------------------- | --------------- | ------------------- |
| Test (all)    | `cargo test --workspace`                    | All Rust crates | ci.sh: cargo test   |
| Test (crate)  | `cargo test -p psd-<crate>`                 | One crate       | ci.sh: cargo test   |
| Lint (fmt)    | `cargo fmt --all -- --check`                | All             | ci.sh: cargo fmt    |
| Lint (clippy) | `cargo clippy --all-targets -- -D warnings` | All             | ci.sh: cargo clippy |
| Arch Scan     | `lint-arwaky-cli scan .`                    | All             | ci.sh: self-lint    |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Product scope and source of truth | [PRD.md](PRD.md) |
| ROADMAP.md | How the priority progresses | [ROADMAP.md](ROADMAP.md) |
| README.md | Developer operation | [README.md](README.md) |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
| CONTRIBUTING.md | How to set up and ship a change | [CONTRIBUTING.md](CONTRIBUTING.md) |
