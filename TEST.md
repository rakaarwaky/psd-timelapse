# TEST — PSD Timelapse

## Test Strategy

- Primary runner: `cargo test --workspace` (Rust test suites under each crate)
- Crate tests: unit, contract, integration, e2e, dogfood, smoke, and
acceptance suites live in `crates/<name>/tests/`; benches live in
`crates/<name>/benches/` (report-only perf gate, see below)
- End-to-End Rendering: executed directly via CLI tool
(`psd-timelapse job run fixtures/<file>.psd`)
- P0 acceptance is end-to-end: one `.psd` in, one `.mp4` out, through the
sequential controller

## Crate Test Map


| Crate               | Focus                                                                                              |
| ------------------- | -------------------------------------------------------------------------------------------------- |
| `crates/scripting`  | PSD parsing, validation, classification, manifest order/timing                                     |
| `crates/animator`   | Motion paths, easing, brush/drag keyframes                                                         |
| `crates/compositor` | Canvas mapping, camera projection, z-order, blend, cursor/UI overlay, SceneFrame stream generation |
| `crates/job`        | Job queueing, run/status/cancel, persistence, one-active-job invariant                             |
| `crates/shared`     | Taxonomy, contracts, value objects, and handoff invariants                                         |
| `crates/workspace`  | XDG layout, gitignore handling, workspace init                                                     |


## Commands

```bash
# Run all crate test suites
cargo test --workspace

# Lint & type check (matches the ci.yml rust job)
cargo fmt --all -- --check
cargo clippy --all-targets -- -D warnings

# CLI End-to-End Render Test
cargo run -p psd-cli --bin psd-timelapse -- job run fixtures/fixture-simple.psd

# Inspect and manage render jobs
cargo run -p psd-cli --bin psd-timelapse -- job list
cargo run -p psd-cli --bin psd-timelapse -- job status <job-id>
cargo run -p psd-cli --bin psd-timelapse -- job cancel <job-id>

# Initialize workspace with XDG symlinks
cargo run -p psd-cli --bin psd-timelapse -- init
```

The pipeline stages are also exposed individually for debugging:

```bash
cargo run -p psd-cli --bin psd-timelapse -- debug scripting  fixtures/fixture-simple.psd
cargo run -p psd-cli --bin psd-timelapse -- debug animator   fixtures/fixture-simple.psd
cargo run -p psd-cli --bin psd-timelapse -- debug compositor fixtures/fixture-simple.psd
```

## Performance Gate

`cargo bench --workspace` runs the self-contained benchmark suites under
`crates/{animator,compositor,scripting,shared}/benches`.


## Fixtures

- `fixtures/fixture-simple.psd` — simple two-layer PSD for the install smoke test
- `fixtures/fixture-complex.psd` — nested group PSD for the acceptance render
- `fixtures/empty.psd` — rejects cleanly (no layers)
- `fixtures/corrupt.psd` — rejects cleanly (truncated/truncated data)
- `fixtures/README.md` — fixture provenance and layout notes
- Layer order is the PSD file's bottom-to-top layer stack order
- Base/mockup is the bottom-most layer; upper layers follow in file order

## Reference

- PRD: [PRD.md](PRD.md)
- README: [README.md](README.md)
- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Debugging: [DEBUGGING.md](DEBUGGING.md)