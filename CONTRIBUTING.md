# Contributing to PSD Timelapse

Welcome. This document covers the contribution paths below. Only the paths this project actually supports are present.

---

## Contribution Overview

PSD Timelapse converts PSD layer trees into MP4 renders. Contributions follow the layered architecture in `ARCHITECTURE.md` and the product scope in `PRD.md`. Every change must clear the CI gates before landing.

---

## Contribution Guidelines

Before making changes, observe these non-negotiable rules. Each rule states the constraint, not the tool that enforces it:

1. **Layer boundaries**: Every file must follow the AES layer model in `ARCHITECTURE.md`. Layers depend only on allowed layers; never import across forbidden boundaries.
2. **XDG Base Directory compliance**: Persistent data and caches belong under `$HOME/.local/share/psd-timelapse/`; never write to `/tmp` for artifacts.
3. **Single source of truth**: `PRD.md` wins on ambiguity; `AGENTS.md` owns operational guardrails; `ARCHITECTURE.md` owns boundary rules.

---

## Workflow

| Step | Action | Detail |
|------|--------|--------|
| 1 | Identify contribution path | Choose feature module, bug fix, dependency, tooling, or docs-only update |
| 2 | Clone and provision | `git clone <repo-url>`, `export UV_PROJECT_ENVIRONMENT="$HOME/.local/share/psd-timelapse/venv"`, `uv sync`. Rust toolchain for `crates/`: install via `rustup` (https://rustup.rs); `bash scripts/ci.sh` and the GitHub `rust` job run `cargo fmt`/`cargo clippy`/`cargo test -p psd-animator`. |
| 3 | Verify | Run `uv run pytest modules/`, `npm test -- --run`, `uv run ruff check modules/`, `uv run ruff format --check modules/`, `uv run mypy`, `lint-arwaky-cli scan .` |
| 4 | Commit | Use conventional-commit prefixes; prefix `docs:` for documentation changes |

---

## Commit Convention

| Type      | Usage                                      | Example                      |
|-----------|--------------------------------------------|------------------------------|
| `feat:`   | New feature or capability                  | `feat: add gallery surface`  |
| `fix:`    | Bug fix                                    | `fix: resolve unused import` |
| `chore:`  | Maintenance, dependency bump, cleanup      | `chore: bump uv.lock`        |
| `docs:`   | Documentation changes                      | `docs: update AGENTS.md`     |
| `refactor:` | Refactoring without behavioral change   | `refactor: simplify studio landing` |

---

## Reference

| Artifact        | Purpose                                   | Link                      |
|-----------------|-------------------------------------------|---------------------------|
| PRD.md          | Product scope and source of truth         | [PRD.md](PRD.md)          |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
