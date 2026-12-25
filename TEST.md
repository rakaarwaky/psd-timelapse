# TEST — PSD Timelapse

## Test Strategy

- Primary runner: `cargo test --workspace` (Rust test suites under each crate)
- Crate tests: unit, contract, integration, e2e, dogfood, smoke, and
acceptance suites live in `crates/<name>/tests/`; benches live in
`crates/<name>/benches/` (report-only perf gate, see below)
- End-to-end rendering is not yet implemented or verified; `job run` only records a queued job.
- P0 acceptance is end-to-end: one `.psd` in, one `.mp4` out, through the
sequential controller

## Crate Test Map


| Crate               | Focus                                                                                              |
| ------------------- | -------------------------------------------------------------------------------------------------- |
| `crates/scripting`  | PSD parsing, validation, classification, manifest order/timing                                     |
| `crates/animator`   | Motion paths, easing, brush/drag keyframes                                                         |
| `crates/compositor` | EffectCraft capability adapter: project setup, PSD import, timeline, keyframes, camera; `.ecproj` handoff |
| `crates/job`        | Job queueing, run/status/cancel, persistence, one-active-job invariant                             |
| `crates/shared`     | Taxonomy, contracts, value objects, and handoff invariants                                         |
| `crates/workspace`  | XDG layout, gitignore handling, workspace init                                                     |
| `crates/tui`        | Key handling, state folding, `TestBackend` frames, dialogs, refresh merge                          |


## Commands

```bash
# Run all crate test suites
cargo test --workspace

# Lint & type check (matches the ci.yml rust job)
cargo fmt --all -- --check
cargo clippy --all-targets -- -D warnings

# Job submission only — does not render an MP4
./target/debug/psd-timelapse job run fixtures/fixture-simple.psd

# Inspect and manage render jobs
./target/debug/psd-timelapse job list
./target/debug/psd-timelapse job status <job-id>
./target/debug/psd-timelapse job cancel <job-id>

# Initialize workspace with XDG symlinks
./target/debug/psd-timelapse init

# Interactive screen over jobs, pipeline, and workspace (needs a TTY)
./target/debug/psd-timelapse tui
```

After installing with `./scripts/install.sh`, `psd-timelapse` is linked into `~/.local/bin` and can be called directly:

```bash
psd-timelapse job run fixtures/fixture-simple.psd
psd-timelapse job list
```

The pipeline stages are also exposed individually for debugging:

```bash
./target/debug/psd-timelapse debug scripting  fixtures/fixture-simple.psd
./target/debug/psd-timelapse debug animator   fixtures/fixture-simple.psd
./target/debug/psd-timelapse debug compositor fixtures/fixture-simple.psd
```

## Performance Gate

`cargo bench --workspace` runs the self-contained benchmark suites under
`crates/{animator,compositor,scripting,shared}/benches`.


## UAT Results & Sign-off

Not yet run or signed off: the P0 PSD-to-MP4 flow is not implemented. Release acceptance requires a real end-to-end render and independent verification.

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