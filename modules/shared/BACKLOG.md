# BACKLOG — Shared Contracts and Taxonomy

Real condition of `modules/shared`. Specification: [FRD](FRD.md). Nothing here is a
requirement, and nothing in the FRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P0 — contract and taxonomy baseline for every module.

Last verified: `develop @ dba2b35`, 2026-09-15 — `pytest modules/shared -q` → **28 passed in
0.16s**. Those 28 were already running under the root-level `pytest modules/` before
`SHARED-01` was fixed; the fix made the per-module command reach them.

## Built

| Item | Status | Evidence |
| --- | --- | --- |
| Taxonomy, contracts, and cross-module value objects | ✅ Done | Imported by every other module; 28 tests pass via both invocations on `develop @ dba2b35` |
| Type gate | ✅ Done | CI mypy scope covers `modules/shared/src` |

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| SHARED-01 | `pytest modules/shared` collected 0 tests, so the per-module command AGENTS.md documents ran no gate at all here | ✅ Done | closed by `23539d5` (PR #65). The `[tool.pytest.ini_options]` section that commit deleted from `modules/shared/pyproject.toml` was the only module-level one in the workspace: when the module path is the pytest argument, that file becomes the config, and its `python_files = "test_*.py"` never matched this module's `unit_taxonomy_*.py`. The other seven modules have no such section and inherit the root pattern. Deleting it leaves the module with no pytest config of its own; `pytest modules/shared -q` → 28 passed in 0.16s, and `cd modules/shared && pytest` → 28 passed in 0.16s; both re-measured on `dba2b35` |

Test files that the broken pattern hid: `tests/unit_taxonomy_errors.py`,
`unit_taxonomy_logging.py`, `unit_taxonomy_scripting_constant.py`,
`unit_taxonomy_xdg_paths.py`.

## FRD scenario coverage

[FRD](FRD.md) declares no Test Scenarios section. Scenario evidence for shared contracts
lives in the consuming modules' suites.
