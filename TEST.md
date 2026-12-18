# TEST — PSD Timelapse

## Test Strategy

- Primary runner: `cargo test --workspace` (all Rust crates under `crates/`)
- Per-crate runs: `cargo test -p psd-<member>`
- Lint gates: `cargo fmt --all -- --check` and `cargo clippy --workspace --all-targets -- -D warnings`
- Frontend: run from `packages` with `npm test` (web UI feature units)
- Parity gate (fixture corpus): `python3 scripts/parity_check.py check` — golden MP4s + PSNR floor (see `scripts/parity_check.py` docstring for tolerances)
- P0 acceptance is end-to-end: one `.psd` in, one `.mp4` out, through the sequential controller

## Crate Test Map

| Crate | Focus |
|---|---|
| `crates/scripting` | PSD parsing, validation, classification, manifest order/timing |
| `crates/animator` | Brush/drag keyframes, manifests |
| `crates/compositor` | Scene assembly, EffectCraft project generation |
| `crates/job` | Job registry: run/list/status/cancel |
| `crates/workspace` | Workspace preparation (init) |
| `crates/cli` | `psd-timelapse` binary (job, init, debug, help) |
| `crates/shared` | Cross-member VOs, errors, utilities, contracts |

## P0 Acceptance Criteria

- [x] One PSD render produces one valid H.264 1080×1920 30fps MP4
- [x] Only one render job is active at a time; a second start is rejected
- [x] Progress is monotonic and observable from the web UI/CLI
- [x] Cancellation stops active work, cleans partial output, and exposes `CANCELLED`
- [x] Failure exposes actionable error context and permits retry
- [x] Layer order follows PSD bottom-to-top manifest order
- [x] Input is `.psd` only; unsupported extensions are rejected clearly

## Commands

```bash
# Run all crate test suites
cargo test --workspace

# One crate
cargo test -p psd-scripting

# Lint (matches scripts/ci.sh)
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings

# Parity gate (golden MP4s + PSNR floor)
python3 scripts/parity_check.py check
```

## Fixtures

- `fixtures/fixture-simple.psd` and `fixtures/fixture-complex.psd` — render inputs for the parity corpus
- `fixtures/corrupt.psd` / `fixtures/empty.psd` — reject-path fixtures
- Golden MP4s + PSNR floor: `fixtures/golden/` (regenerated with `scripts/parity_check.py record`)
- Layer order is the PSD file's bottom-to-top layer stack order
- Provenance and reject fixtures: [fixtures/README.md](fixtures/README.md)

## Reference

- PRD: [PRD.md](PRD.md)
- README: [README.md](README.md)
- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Contribution conventions: [CONTRIBUTING.md](CONTRIBUTING.md)
