# BACKLOG — Shared Contracts and Taxonomy

Real condition of `modules/shared`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — contract and taxonomy baseline for every module.

Last verified: `develop @ 1633e52`, 2026-09-14 — `pytest modules/shared -q` →
**no tests ran**; `pytest modules/shared --collect-only -q` → **0 tests collected**.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| Taxonomy, contracts, and cross-module value objects | ✅ Done | Imported by every other module; CI passes on `develop @ 1633e52` |
| Type gate | ✅ Done | CI mypy scope covers `modules/shared/src` |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| SHARED-01 | The 4 test files in this module never run — `pytest modules/shared` collects 0 tests | 🔴 Blocking | `modules/shared/pyproject.toml` sets `python_files = "test_*.py"` and `testpaths = ["tests"]`, but the files are named `unit_taxonomy_*.py`, so pytest finds nothing. Every other module relies on the root `[tool.pytest.ini_options]` pattern and collects normally. Fix by dropping the local override or matching the root pattern, then confirm the collected count is above zero |

Existing test files that currently do not execute: `tests/unit_taxonomy_errors.py`,
`unit_taxonomy_logging.py`, `unit_taxonomy_scripting_constant.py`,
`unit_taxonomy_xdg_paths.py`.

## FRD scenario coverage

[FRD](FRD.md) declares no Test Scenarios section. Scenario evidence for shared contracts
lives in the consuming modules' suites until SHARED-01 is fixed.
