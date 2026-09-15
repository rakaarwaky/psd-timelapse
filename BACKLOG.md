# BACKLOG — Workspace

| Feature                     | Tier | Spec                                                               | Backlog                                                                       |
| --------------------------- | ---- | ------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| `modules/scripting`         | P0   | [FRD](modules/scripting/FRD.md)                                    | [BACKLOG](modules/scripting/BACKLOG.md)                                      |
| `modules/animator`          | P0   | [FRD](modules/animator/FRD.md)                                     | [BACKLOG](modules/animator/BACKLOG.md)                                       |
| `modules/compositor`        | P0   | [FRD](modules/compositor/FRD.md)                                   | [BACKLOG](modules/compositor/BACKLOG.md)                                      |
| `modules/renderer`          | P0   | [FRD](modules/renderer/FRD.md)                                     | [BACKLOG](modules/renderer/BACKLOG.md)                                       |
| `modules/system`            | P0   | [FRD](modules/system/FRD.md)                                       | [BACKLOG](modules/system/BACKLOG.md)                                          |
| `modules/shared`            | P0   | [FRD](modules/shared/FRD.md)                                       | [BACKLOG](modules/shared/BACKLOG.md)                                          |
| `modules/cli`               | P0   | [FRD](modules/cli/FRD.md)                                          | [BACKLOG](modules/cli/BACKLOG.md)                                             |
| `modules/api`               | P1   | [FRD](modules/api/FRD.md)                                          | [BACKLOG](modules/api/BACKLOG.md)                                             |
| `packages/dashboard`        | P2   | [PRD](packages/dashboard/PRD.md)                                   | [BACKLOG](packages/dashboard/BACKLOG.md)                                      |
| `packages/client`           | P3   | [PRD](packages/client/PRD.md)                                      | [BACKLOG](packages/client/BACKLOG.md)                                         |

State: In Progress
Health: At Risk
Last Updated: 2026-09-15

## Current Condition

- Done: `pytest modules/` → 558 passed and `ruff check modules/` clean at `b8a624d` (2026-09-15); mypy clean in CI scope (`modules/scripting/src`, `modules/shared/src`), AES scan 0 violations, benches green separately (34 passed); dashboard verification closed the same day (`DASH-01`: 11 files / 49 tests, build OK); PRs #61–#66 all merged, `gh pr list --state open` empty.
- In Progress: None
- Blocked: None
- Next Action: Align `AGENTS.md` and `TEST.md` with the mypy scope CI actually runs (WS-03) — it is the open workspace item that makes agents misreport green as red.

## State definitions

| State | Meaning |
|---|---|
| Idea | Captured, not yet examined; no spec exists for it. |
| Refinement | Being specced; a human or spec decision is needed before work can start. |
| Ready | Specified enough to start; nobody has started it. |
| In Progress | Someone is in it now. |
| Blocked | Cannot proceed; name the blocker in Actual Condition. |
| In Review | PR open, awaiting review/CI. |
| QA | Implemented; awaiting a verification pass against recorded evidence. |
| Done | Evidenced complete — cite the command/commit/PR. |
| Released | Done and shipped in a release. |
| Deferred | Intentionally out of current scope; reason in Actual Condition. |

Feature Health, the header field on feature backlogs:

- On Track — nothing threatens the tier's scope.
- At Risk — open gaps could compromise the tier's gate.
- Blocked — work cannot proceed; name the blocker.
- Ready for QA — no open backlog items; a verification sweep is outstanding.
- Ready for Release — all evidence for the feature is recorded.
- Released — shipped.

## Status policy

- Status is **verified, not self-reported**. A row reaches Done only after someone re-ran the evidence command and read its output; `Ready` means "specified, not started", not "broken".
- A PR that merges a fix updates every backlog row that fix invalidates, in the same PR. A recorded verification must name a commit hash.
- Legacy ids (`P0-CORE`, `P0-CTRL`, `P0-CURSOR`, `P0-48`, `P1-01`, `P1-02`, `P2-01`, `P2-02`, `P3-01`, `P3-02`, `P3-SAAS`) keep their meaning inside the feature that owns them. New items use a scope prefix: `WS-*` here, `SCRIPT-*`, `ANIM-*`, `COMP-*`, `RENDER-*`, `SYSTEM-*`, `SHARED-*`, `CLI-*`, `API-*`, `DASH-*`, `CLIENT-*`.
- Requirement text belongs to `FRD.md`/`PRD.md` only. If a backlog row needs a requirement to make sense, the requirement is missing from the spec — say so in Actual Condition.
- Feature backlogs carry file-specific content only: no policy prose, no definitions, no repeated paragraphs. State definitions live once, in this file.

## Feature roll-up

| Feature | Tier | State | Health | Next Action |
|---|---|---|---|---|
| `modules/scripting` | P0 | In Progress | On Track | SCRIPT-01 — commit a malformed-PSD fixture |
| `modules/animator` | P0 | Done | Ready for QA | None open; mypy scope closes under WS-03 |
| `modules/compositor` | P0 | In Progress | On Track | COMP-01 — scenario-evidence audit |
| `modules/renderer` | P0 | In Progress | At Risk | RENDER-01 — scenario-to-test mapping (RENDER-02/03 gaps) |
| `modules/system` | P0 | In Progress | On Track | SYSTEM-01 — scenario-evidence audit |
| `modules/shared` | P0 | Done | Ready for QA | None open; evidence accrues in consumer audits |
| `modules/cli` | P0 | In Progress | On Track | CLI-01 — spec decision on success payload |
| `modules/api` | P1 | Refinement | On Track | API-01 — PRD/FRD WebSocket decision |
| `packages/dashboard` | P2 | In Progress | On Track | P2-02 — AC-001..AC-010 walkthrough |
| `packages/client` | P3 | Idea | On Track | CLIENT-01 when P3 opens |

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| P0-CORE | PRD § 5 | PSD → Scripting → Animator → Compositor → Renderer → MP4 CLI pipeline | P0 | Done | `pytest modules/` → 558 passed at `b8a624d`; E2E `test_system_pipeline_renders_fixture_psd_to_mp4` green. | @raka | None | 2026-09-15 |
| P0-XDG | — | XDG Base Directory compliance | P0 | Done | Merged into `main` via `release/2026-09-10-xdg`; `modules/shared`'s `unit_taxonomy_xdg_paths.py` green in the 28-test run at `b8a624d`. Done rather than Released: `git ls-remote --tags origin` returned zero tags (2026-09-15), so nothing is shipped in a release. | @raka | None | 2026-09-15 |
| P3-01 | — | Fix `ruff` import-sort (2 × I001) — lint gate clean | P3 | Done | `ruff check modules/` → "All checks passed!" re-run 2026-09-15 at `b8a624d`. | @raka | None | 2026-09-15 |
| P3-02 | — | Docs: backlog, deployment guide, testing refresh, PRD roadmap status | P3 | Done | Merged as PR #60 → `1633e52` (2026-09-15): deleted-spec references cleared, FRD/PRD text aligned with code. | @raka | None | 2026-09-15 |
| WS-01 | — | Decentralize the backlog: per-feature `BACKLOG.md`, FRDs reduced to specification, `docs/` dissolved to repo root | — | Done | Merged as PR #62 → `342bb4c` on `develop` (2026-09-15). | @raka | None | 2026-09-15 |
| WS-02 | — | README advertises a license the repo does not have | — | Ready | `README.md:22` and `README.md:299` link `LICENSE`; no `LICENSE` file is tracked (re-checked 2026-09-15). | Unassigned | None | 2026-09-15 |
| WS-03 | — | Docs tell agents to run `mypy modules/`; CI type-checks only `modules/scripting/src` and `modules/shared/src` | — | Ready | Re-verified 2026-09-15 at `b8a624d`: `AGENTS.md:118` and `TEST.md:48` still say `mypy modules/`; `.github/workflows/ci.yml:121` runs mypy on the two scoped src trees only. | Unassigned | None | 2026-09-15 |
| WS-04 | — | `mypy-cli.ini`, `mypy-compositor.ini`, `mypy-renderer.ini`, `mypy-system.ini` are read by no gate | — | Ready | CI runs one scoped mypy command; nothing references these files; no spec section governs type-gate scope — the absence is part of this row. | Unassigned | WS-03 | 2026-09-15 |
| WS-05 | — | `pyrightconfig.json` is dead config — CI uses ruff + mypy | — | Ready | The lint job in `.github/workflows/ci.yml` runs ruff + mypy only; no tool reads `pyrightconfig.json`. | Unassigned | None | 2026-09-15 |
| WS-06 | — | CI Tests job runs the whole suite in one process: 3m03s wall clock, of which 105s pytest and 32s `apt-get` | — | Ready | Run `34911924390`: Tests 157s, Lint 14s, Security 13s, Self-Lint 10s, Build 15s, and `build` also `needs:` all four (~21s tail); parallelizing measured and rejected — `pytest-xdist -n 4` ran 528 tests in 138.41s vs 59.03s serial on a 12-core host, and a module matrix would make 8 runners each re-pay ~30s env set-up plus 32s `apt-get` to shard 59s; what remains is the `apt-get` step and the dependency install repeated in every job. | Unassigned | None | 2026-09-15 |
| WS-07 | — | Root `python_files` lists `bench_*.py`, so the pass/fail gate runs 34 benchmark timings as tests | — | Done | Resolved by `7950553` (PR #64, 2026-09-15): benchmark files are out of the gate; benches run separately via `-o "python_files=bench_*.py"` → 34 passed at `b8a624d`. | @raka | None | 2026-09-15 |
| WS-08 | — | No branch protection on `develop` or `main` | — | Ready | GitHub API 404 on both branches (checked 2026-09-15), so every CI result is advisory and nothing blocks a merge; enabling protection needs explicit approval. PR #62 merged while red checks were pending — the concrete cost of no protection. | Unassigned | None | 2026-09-15 |
| WS-09 | — | CI pins PSD_RASTER_BACKEND: cpu (.github/workflows/ci.yml:70), so the GPU raster regressions skip on every run and the gate never exercises the GPU path | — | Ready | measured at dba2b35: 74 passed, 3 skipped under cpu vs 77 on GPU path; skips at regression_renderer_gpu_rasterizer_thread.py:52,:78 | Unassigned | None | 2026-09-15 |
| WS-10 | — | Dependency metadata: installs could not resolve, and no lock existed | — | Done | Fixed on `feat/modules-consolidated-20260915`: `b90c40b` renames the dead `psd-timelapse-rendering` requirement, declares compositor/renderer where system imports them, moves `sqlalchemy`/`redis` to the api `hosted` extra, unifies numpy at `>=2.0,<3`, returns every pyproject to 0.2.0, and deletes the per-module `[tool.setuptools.packages.find]` blocks in favour of the root `include = ["modules*"]`; `73337a7` puts the runtime set in the root project with a dev group and re-locks 46 packages (`uv sync --locked` verified into a throwaway env). `modules/system/tests/unit_system_packaging_metadata.py` holds versions and layout in line. | @raka | None | 2026-09-15 |

## Blockers

None.

## Dependencies

- `packages/client` `P3-SAAS` ← modules/api `API-04` (hosted profile unbuilt); `WS-04` follows whatever scope decision `WS-03` lands.
- `API-01` and `CLI-01` wait on spec decisions by @raka before their work can start; `P2-02` depends on nothing open — the API local profile it walks against is Done.
- Shared contracts have no scenario section of their own; their evidence accrues through `COMP-01`, `RENDER-01` and `SYSTEM-01`.

## Release Readiness

Definition of "deployment ready" (target v1.0):

| Area | Status | Notes |
|---|---|---|
| All P0 done | Done | Pipeline built and green (`P0-CORE`); scenario-evidence audits remain open in the feature backlogs (`SCRIPT-01`, `COMP-01`, `RENDER-01`..`03`, `SYSTEM-01`). |
| All P1 done + verified | Done | API contract merged (PR #51, `61072a3`); CLI JSON error envelope green (`FR-004`/`P1-02`); 43 + 79 tests at `b8a624d`. |
| P2 dashboard done + verified | In Progress | Automated half recorded (`DASH-01`: 49 tests, build OK, 2026-09-15); the manual AC-001..AC-010 walkthrough is `P2-02`. |
| P3 documented as deferred | Done | `packages/client/BACKLOG.md` records the PRD-only state as the intended v1.0 outcome. |
| Tests pass, lint clean, build works | Done | Backend 558 + benches 34 + dashboard 49 green; `ruff check modules/` clean; `npm run build` OK — all at `b8a624d` (2026-09-15). |
| Docs complete | Refinement | Root [README](README.md), [ARCHITECTURE](ARCHITECTURE.md), [DEBUGGING](DEBUGGING.md), [TEST](TEST.md), [DEPLOYMENT](DEPLOYMENT.md), this file and one FRD/PRD + one BACKLOG per feature exist; open defects are `WS-02` (README links a `LICENSE` the repo lacks) and `WS-03`..`WS-05` (type-gate docs vs CI reality). |

## Deferred

- **Version bump automation** (DEVOPS CI-05: `setuptools-scm` or `bump-my-version`, plus an
  aggregated changelog): deferred by the consolidated plan of 2026-09-15. Each `pyproject.toml`
  carries a literal `0.2.0` and
  `modules/system/tests/unit_system_packaging_metadata.py` fails the gate when one drifts from
  the root. Recorded so it is not re-litigated per release.

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-09-14 | P1-01 API contract merged (PR #51, `61072a3`) | @raka |
| 2026-09-15 | WS-01 backlog decentralization merged (PR #62, `342bb4c`) | @raka |
| 2026-09-15 | WS-07 benches removed from the test gate (PR #64, `7950553`) | @raka |
| 2026-09-15 | SHARED-01 per-module collection fixed (PR #65, `23539d5`) | @raka |
| 2026-09-15 | WS-06 recorded as a decision: xdist and a module matrix rejected on measured numbers | @raka |
| 2026-09-15 | DASH-01 executed: 11 files / 49 tests + build OK at `b8a624d` | @raka |
| 2026-09-15 | Backlog v3 applied to all 11 files; state definitions centralized here | @raka |
| 2026-09-15 | WS-10 dependency metadata: module pyprojects unified, root runtime set locked (`b90c40b`, `73337a7`), config discovery and `schema_version` agreed (`a282a44`) | @raka |

## Branches in flight

No open PRs as of 2026-09-15: PRs #61–#66 are all merged into `develop` and `gh pr list --state open` returns empty. The local worktree directories below hold merged or exhausted branches and are pending removal — removal needs explicit approval (`AGENTS.md` security rule) and has not been done here.

| Branch | Backlog IDs | State |
| --- | --- | --- |
| `docs/backlog-accuracy` | WS-01 follow-up, SHARED-01 scope | merged; worktree pending removal |
| `chore/ci-test-gate` | WS-07, WS-06 hygiene | merged as PR #64 (`7950553`); worktree pending removal |
| `fix/shared-pytest-collection` | SHARED-01 | merged as PR #65 (`23539d5`); worktree pending removal |
| `docs/decentralize-backlog` | WS-01 | merged as PR #62 (`342bb4c`); worktree pending removal |
| `docs/workspace-consistency-v0.2.0` | P3-02 | merged; worktree pending removal |
| `t_ef8b4cc1` | — | untracked scratch worktree, no branch of record; removal candidate |
| `.qwen/tmp/review-pr-53` | — | review worktree for merged PR #53; removal candidate |

## Risk register

- **Risk:** the dashboard now has a recorded vitest run (49 tests, `DASH-01` closed 2026-09-15), but none of PRD AC-001..AC-010 has an observed walkthrough against a live local API, and v1.0 is gated on P2. **Mitigation:** run the walkthrough and record per-AC evidence (`P2-02`) before any P2 sign-off.
- **Risk (closed 2026-09-15):** an agent following `AGENTS.md` ran `pytest modules/shared`, collected zero tests, and read that as a green module when the command in fact executed nothing. **Resolved by** `23539d5` (PR #65): `pytest modules/shared -q` → 28 passed; see `SHARED-01`.
- **Risk:** docs push agents toward `mypy modules/`, which fails on untyped modules, so agents report false breakage or skip the gate. **Mitigation:** scope the doc command to what CI runs (`WS-03`).
- **Risk:** `mypy-cli.ini`, `mypy-compositor.ini`, `mypy-renderer.ini` and `mypy-system.ini` imply type gates that do not run (root `WS-04`), and `WS-08` leaves every CI result advisory because no branch protection blocks a merge. **Mitigation:** fold `WS-04` into the `WS-03` scope decision and enable protection once approved.
