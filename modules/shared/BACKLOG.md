# BACKLOG — Shared Contracts and Taxonomy

FRD: [FRD](FRD.md)
Tier: P0
State: ✅ Done
Next action: No open Shared work; add scenario evidence for shared contracts in the consuming modules' suites as their mapping tasks (COMP-01, RENDER-01, SYSTEM-01) proceed.
Last verified: `develop @ 62d1bf0`, 2026-09-15 — `pytest modules/shared -q` → 28 passed

Real condition of `modules/shared`. Nothing here is a requirement, and nothing in
the FRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P0 — contract and taxonomy baseline for every module.

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | Taxonomy, contracts, and cross-module value objects | P0 | ✅ Done | Imported by every other module; `pytest modules/shared -q` → 28 passed at `62d1bf0` (`tests/unit_taxonomy_errors.py`, `unit_taxonomy_logging.py`, `unit_taxonomy_scripting_constant.py`, `unit_taxonomy_xdg_paths.py`) | — |
| — | — | Type gate | P0 | ✅ Done | CI mypy scope covers `modules/shared/src` (`WS-03`) | — |
| SHARED-01 | — | `pytest modules/shared` collected 0 tests, so the per-module command AGENTS.md documents ran no gate at all here | P0 | ✅ Done | Fixed by `23539d5` (PR #65): the module-level `[tool.pytest.ini_options]` in `modules/shared/pyproject.toml` is gone and the per-module command inherits the root pattern; `pytest modules/shared -q` → 28 passed at `62d1bf0` | — |

## FRD scenario coverage

[FRD](FRD.md) declares no Test Scenarios section. Scenario evidence for shared
contracts lives in the consuming modules' suites.
