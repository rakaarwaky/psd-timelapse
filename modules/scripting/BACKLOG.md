# BACKLOG — Scripting

FRD: [FRD](FRD.md)
Tier: P0
State: ⬜ Open
Next action: Add a malformed-PSD fixture so the FRD's invalid-input scenarios run against a real file (SCRIPT-01).
Last verified: `develop @ 62d1bf0`, 2026-09-15 — `pytest modules/scripting -q` → 81 passed

Real condition of `modules/scripting`. Nothing here is a requirement, and nothing in
the FRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P0 — planning stage of the sequential pipeline.

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| — | FR-001..FR-004 | PSD validation, layer mapping, classification, timing, manifest write | P0 | ✅ Done | 81 tests pass; `tests/acceptance_fr001_validate_psd.py`, `acceptance_fr002_classify_layers.py`, `acceptance_fr003_sequential_timing.py`, `acceptance_fr004_write_manifest.py`, `contract_scripting.py`, `e2e_scripting.py`, `integration_scripting.py`, `smoke_scripting.py` + 9 unit files | — |
| — | — | Type gate | P0 | ✅ Done | CI runs mypy on `modules/scripting/src` (one of only two modules it covers, see `WS-03`) | — |
| — | — | Benchmarks | P0 | ✅ Done | 14 tests across 4 files in `benches/` with pytest-benchmark; out of the pass/fail gate since `7950553` (`WS-07`), collected only via `-o "python_files=bench_*.py"` | — |
| SCRIPT-01 | — | No corrupt or zero-layer PSD fixture, so the FRD's invalid-input scenarios are asserted through in-test fakes instead of real malformed files | P0 | ⬜ Open | `fixtures/` holds `sycan-pants.psd`, `sycan-front-shirt.psd`, `fixture-manifest.json`, `README.md`. Needs a committed malformed fixture to be reproducible in CI | — |

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 8 scenarios. All 8 were self-checked by the
author at write time; the module suite is green. Individual scenario-to-test mapping has
not been re-audited, so treat the 8 as author-asserted, not orchestrator-verified.
