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
4. **EffectCraft transport**: `McpStdio` (persistent headless JSON-RPC 2.0 over stdio) is the default transport. Override via `--effectcraft-transport <subprocess|mcp-stdio|bridge-tcp|fake>` or `EFFECTCRAFT_TRANSPORT` (`Subprocess` is explicit selection or automatic fallback on connect/spawn failure; the `effectcraft_mcp` Cargo feature flag has been removed). Tests use the in-memory `Fake` transport (`with_fake_transport()`) and pass without `effectcraft-cli` on `PATH`.

---

## Workflow

| Step | Action | Detail |
|------|--------|--------|
| 1 | Identify contribution path | Choose feature module, bug fix, dependency, tooling, or docs-only update |
| 2 | Clone and provision | `git clone <repo-url>`. Rust toolchain for `crates/`: install via `rustup` (https://rustup.rs); `bash scripts/ci.sh` and the GitHub `rust` job run `cargo fmt`/`cargo clippy`/`cargo test -p psd-animator`. |
| 3 | Verify | Run `cargo test --workspace`, `cargo fmt --all -- --check`, `cargo clippy --all-targets -- -D warnings`, `lint-arwaky-cli scan .` |
| 4 | Commit | Use conventional-commit prefixes; prefix `docs:` for documentation changes |

---

## Commit Convention

| Type      | Usage                                      | Example                      |
|-----------|--------------------------------------------|------------------------------|
| `feat:`   | New feature or capability                  | `feat: add gallery surface`  |
| `fix:`    | Bug fix                                    | `fix: resolve unused import` |
| `chore:`  | Maintenance, dependency bump, cleanup      | `chore: bump Cargo.lock`     |
| `docs:`   | Documentation changes                      | `docs: update AGENTS.md`     |
| `refactor:` | Refactoring without behavioral change   | `refactor: simplify studio landing` |

---

## Reference

| Artifact        | Purpose                                   | Link                      |
|-----------------|-------------------------------------------|---------------------------|
| PRD.md          | Product scope and source of truth         | [PRD.md](PRD.md)          |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
