# BACKLOG — Animator

Real condition of `modules/animator`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — motion stage of the sequential pipeline.

Last verified: `develop @ dba2b35`, 2026-09-15 — `pytest modules/animator -q` →
**28 passed in 0.64s**. The benchmark suites no longer ride along: `bench_*.py` left the
root `python_files` (`WS-07` in [../../BACKLOG.md](../../BACKLOG.md)).

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| Drag keyframe generation, brush reveal data, manifest forward | ✅ Done | 28 tests pass; `tests/acceptance_fr001_drag_path.py`, `acceptance_fr002_brush_path.py`, `acceptance_fr003_write_manifest.py`, `contract_animator.py`, `e2e_animator.py`, `integration_animator.py`, `smoke_animator.py`, `unit_animator_paths.py` |
| Benchmarks | ✅ Present | 7 tests across 3 files in `benches/`; not collected by the gate since `WS-07`. Run with `pytest modules/animator/benches -o "python_files=bench_*.py"` |

## Open

No open items.

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 3 scenarios. All 3 were self-checked by the
author at write time; the module suite is green. Animator is not covered by the CI mypy
scope, which is a workspace-level gap, not an Animator one (see `WS-03` in
[../../BACKLOG.md](../../BACKLOG.md)).
