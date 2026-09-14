# BACKLOG — Scripting

Real condition of `modules/scripting`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — planning stage of the sequential pipeline.

Last verified: `develop @ 1633e52`, 2026-09-14 — `pytest modules/scripting -q` → **95 passed**.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| PSD validation, layer mapping, classification, timing, manifest write | ✅ Done | 95 tests pass; `tests/acceptance_fr001_validate_psd.py`, `acceptance_fr002_classify_layers.py`, `acceptance_fr003_sequential_timing.py`, `acceptance_fr004_write_manifest.py`, `contract_scripting.py`, `e2e_scripting.py`, `integration_scripting.py`, `smoke_scripting.py` + 9 unit files |
| Type gate | ✅ Done | CI runs mypy on `modules/scripting/src` (one of only two modules it covers) |
| Benchmarks | ✅ Present | `benches/` exists with pytest-benchmark suites |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| SCRIPT-01 | No corrupt or zero-layer PSD fixture, so the FRD's invalid-input scenarios are asserted through in-test fakes instead of real malformed files | ⬜ Open | `fixtures/` holds `sycan-pants.psd`, `sycan-front-shirt.psd`, `fixture-manifest.json`, `README.md`. Needs a committed malformed fixture to be reproducible in CI |

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 8 scenarios. All 8 were self-checked by the
author at write time; the module suite is green. Individual scenario-to-test mapping has
not been re-audited, so treat the 8 as author-asserted, not orchestrator-verified.
