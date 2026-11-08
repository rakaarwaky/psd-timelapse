# TEST — PSD Timelapse

## Test Strategy

- Primary runner: `pytest`
- Module tests: run unit and contract test suites inside each `modules/*` package (`pytest modules/`)
- End-to-End Rendering: executed directly via CLI tool (`psd-timelapse render fixtures/<file>.psd`)
- Frontend: run from `packages` with `npm test` (web UI feature units; the `test:count` script asserts the 11-file / 49-test baseline so a discovery regression fails loudly)
- P0 acceptance is end-to-end: one `.psd` in, one `.mp4` out, through the sequential controller

## Module Test Map

| Module | Focus |
|---|---|
| `modules/scripting` | PSD parsing, validation, classification, manifest order/timing |
| `modules/animator` | Motion paths, easing, brush/drag keyframes |
| `modules/compositor` | Canvas mapping, camera projection, z-order, blend, cursor/UI overlay, SceneFrame stream generation |
| `modules/renderer` | Render context/backend fallback, surface cache, rasterization, H.264 encoding lifecycle |
| `modules/system` | Config, state transitions, progress, cancellation, re-entrancy, XDG workspace init |
| `modules/cli` | Command delegation, init symlinks, and error handling |
| `modules/api` | Transport delegation, active-run conflict, progress/cancel/output metadata |
| `modules/shared` | Taxonomy, contracts, value objects, and handoff invariants |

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
# Run all module test suites
pytest modules/

# CLI End-to-End Render Test
python3 modules/root_cli_main_entry.py render fixtures/sycan-front-shirt.psd

# Initialize workspace with XDG symlinks
python3 modules/root_cli_main_entry.py init

# Lint & type checking (matches the ci.yml Lint job)
ruff check modules/
mypy --explicit-package-bases --ignore-missing-imports modules/scripting/src modules/shared/src modules/animator/src
mypy --config-file mypy-system.ini modules/system/src modules/shared/src/system
mypy --config-file mypy-compositor.ini modules/compositor/src
mypy --config-file mypy-renderer.ini modules/renderer/src
mypy --config-file mypy-cli.ini modules/cli/src modules/root_cli_main_entry.py
mypy --config-file mypy-api.ini modules/api/src modules/root_api_main_entry.py
lint-arwaky-cli scan modules/
```

## Fixtures

- `fixtures/sycan-front-shirt.psd` — Front shirt PSD with mockup base and 3 design layers
- `fixtures/sycan-pants.psd` — Pants PSD with mockup base and 2 design layers
- Layer order is the PSD file's bottom-to-top layer stack order
- Base/mockup is the bottom-most layer; upper layers follow in file order
- Provenance, crops, and the corrupt/empty reject fixtures: [fixtures/README.md](fixtures/README.md)

## Reference

- PRD: [root_psd_timelapse_entry.md](root_psd_timelapse_entry.md)
- README: [README.md](README.md)
- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Debugging: [DEBUGGING.md](DEBUGGING.md)
- AES Rules: [.agents/rules/RULES_AES.md](.agents/rules/RULES_AES.md)
