# BACKLOG — Shared Contracts and Taxonomy

Real condition of `modules/shared`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — contract and taxonomy baseline for every module.

Last verified: `develop @ 1633e52`, 2026-09-15 — `pytest modules/shared -q` →
**no tests ran**. The same files run from the repo root: `pytest modules/ -q` collects
**28** here.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| Taxonomy, contracts, and cross-module value objects | ✅ Done | Imported by every other module; CI passes on `develop @ 1633e52` |
| Type gate | ✅ Done | CI mypy scope covers `modules/shared/src` |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| SHARED-01 | `pytest modules/shared` collects 0 tests, so the per-module command AGENTS.md documents runs no gate at all here | 🔴 Blocking | `modules/shared/pyproject.toml:15-17` is the only module-level `[tool.pytest.ini_options]` in the workspace. When the module path is the pytest argument, that file becomes the config and its `python_files = "test_*.py"` never matches this module's `unit_taxonomy_*.py`. The other seven modules have no such section and inherit the root pattern. CI is not exposed: its root-level `pytest modules/` collects and passes all 28. Fix by deleting the section, then confirm `pytest modules/shared -q` reports 28 passed |

Test files the per-module command does not reach: `tests/unit_taxonomy_errors.py`,
`unit_taxonomy_logging.py`, `unit_taxonomy_scripting_constant.py`,
`unit_taxonomy_xdg_paths.py`.

## FRD scenario coverage

[FRD](FRD.md) declares no Test Scenarios section. Scenario evidence for shared contracts
lives in the consuming modules' suites until SHARED-01 is fixed.
