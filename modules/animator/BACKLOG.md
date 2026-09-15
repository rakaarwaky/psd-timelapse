# BACKLOG — Animator

Real condition of `modules/animator`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — motion stage of the sequential pipeline.

Last verified: `develop @ 1633e52`, 2026-09-15 — `pytest modules/animator -q` →
**35 passed** (28 functional + 7 benchmark; the root pytest config also collects
`bench_*.py` — see `WS-07` in [../../BACKLOG.md](../../BACKLOG.md)).

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| Drag keyframe generation, brush reveal data, manifest forward | ✅ Done | 28 tests pass; `tests/acceptance_fr001_drag_path.py`, `acceptance_fr002_brush_path.py`, `acceptance_fr003_write_manifest.py`, `contract_animator.py`, `e2e_animator.py`, `integration_animator.py`, `smoke_animator.py`, `unit_animator_paths.py` |
| Benchmarks | ✅ Present | 7 tests across 3 files in `benches/`, counted inside the 35 above |

## Open

No open items.

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 3 scenarios. All 3 were self-checked by the
author at write time; the module suite is green. Animator is not covered by the CI mypy
scope, which is a workspace-level gap, not an Animator one (see `WS-03` in
[../../BACKLOG.md](../../BACKLOG.md)).
