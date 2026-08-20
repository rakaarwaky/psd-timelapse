# TEST — PSD Timelapse

## Test Strategy

- Primary runner: `pytest`
- Module tests: run inside each `modules/*` package
- Integration tests: `tests/integration`
- Frontend: run from `packages/client-web` with `npm test` when the dashboard frontend exists
- P0 acceptance is end-to-end: one `.psd` in, one `.mp4` out, through the sequential controller

## Module Test Map

| Module | Focus |
|---|---|
| `modules/scripting` | PSD parsing, validation, classification, manifest order/timing |
| `modules/animator` | Motion paths, easing, brush/drag keyframes |
| `modules/compositor` | Canvas mapping, camera projection, z-order, blend, cursor/UI overlay, frame assembly, H.264 encoding |
| `modules/system` | Config, state transitions, progress, cancellation, re-entrancy |
| `modules/cli` | Command delegation and error handling |
| `modules/api` | Transport delegation, active-run conflict, progress/cancel/output metadata |
| `modules/shared` | Taxonomy, contracts, value objects, and handoff invariants |

## P0 Acceptance Criteria

- [ ] One PSD render produces one valid H.264 1080×1920 30fps MP4
- [ ] Only one render job is active at a time; a second start is rejected
- [ ] Progress is monotonic and observable from dashboard/CLI
- [ ] Cancellation stops active work, cleans partial output, and exposes `CANCELLED`
- [ ] Failure exposes actionable error context and permits retry
- [ ] Layer order follows PSD bottom-to-top manifest order
- [ ] Input is `.psd` only; unsupported extensions are rejected clearly

## Commands

```bash
pytest modules/ tests/ -q
ruff check modules/
mypy --explicit-package-bases --ignore-missing-imports modules/scripting/src modules/shared/src
bandit -q -r modules
lint-arwaky-cli scan .
uv lock --check
uv build
```

## Fixtures

- `tests/fixtures/psd-sycan/sycan-front-shirt.psd`
- Layer order is the PSD file's bottom-to-top layer stack order
- Base/mockup is the bottom-most layer; upper layers follow in file order

## Reference

- PRD: [../PRD.md](../PRD.md)
- README: [../README.md](../README.md)
- Architecture: [../ARCHITECTURE.md](../ARCHITECTURE.md)
