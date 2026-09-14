# BACKLOG — Workspace

Cross-cutting real condition. Each feature owns a backlog sitting next to its own
specification, so a spec never has to describe what the code happens to do today.

| Feature                     | Tier | Spec                                                               | Backlog                                                                       |
| --------------------------- | ---- | ------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| `modules/scripting`         | P0   | [FRD](modules/scripting/FRD.md)                                    | [BACKLOG](modules/scripting/BACKLOG.md)                                      |
| `modules/animator`          | P0   | [FRD](modules/animator/FRD.md)                                     | [BACKLOG](modules/animator/BACKLOG.md)                                       |
| `modules/compositor`        | P0   | [FRD](modules/compositor/FRD.md)                                   | [BACKLOG](modules/compositor/BACKLOG.md)                                     |
| `modules/renderer`          | P0   | [FRD](modules/renderer/FRD.md)                                     | [BACKLOG](modules/renderer/BACKLOG.md)                                       |
| `modules/system`            | P0   | [FRD](modules/system/FRD.md)                                       | [BACKLOG](modules/system/BACKLOG.md)                                         |
| `modules/shared`            | P0   | [FRD](modules/shared/FRD.md)                                       | [BACKLOG](modules/shared/BACKLOG.md)                                         |
| `modules/cli`               | P0   | [FRD](modules/cli/FRD.md)                                          | [BACKLOG](modules/cli/BACKLOG.md)                                            |
| `modules/api`               | P1   | [FRD](modules/api/FRD.md)                                          | [BACKLOG](modules/api/BACKLOG.md)                                            |
| `packages/dashboard`        | P2   | [PRD](packages/dashboard/PRD.md)                                   | [BACKLOG](packages/dashboard/BACKLOG.md)                                     |
| `packages/client`           | P3   | [PRD](packages/client/PRD.md)                                      | [BACKLOG](packages/client/BACKLOG.md)                                        |

## Status policy

- Status is **verified, not self-reported**. A row moves to ✅ only after someone re-ran
  the evidence command and read its output. `⬜` means "not individually evidenced",
  not "broken".
- Legacy ids (`P0-CTRL`, `P1-01`, `P2-01`) keep their meaning inside the feature that
  owns them. New items use a scope prefix: `WS-*` here, `SCRIPT-*`, `ANIM-*`, `COMP-*`,
  `RENDER-*`, `SYSTEM-*`, `SHARED-*`, `CLI-*`, `API-*`, `DASH-*`, `CLIENT-*`.
- Requirement text belongs to `FRD.md`/`PRD.md` only. If a backlog row needs a
  requirement to make sense, the requirement is missing from the spec.

Last verified: `develop @ 1633e52`, 2026-09-14 — **536 module tests pass**,
`ruff check modules/` clean. `pytest modules/shared` collects nothing
([SHARED-01](modules/shared/BACKLOG.md)), so those 536 exclude the 4 shared test files.

## Definition of "deployment ready" (target v1.0)

- All P0 done. ✅
- All P1 features done + verified (API contract ✅, CLI JSON error envelope ✅). ✅
- P2 local dashboard done + verified. ⬜ — code and vitest files exist, no recorded run.
- P3 explicitly documented as deferred/optional. ✅ (`packages/client/BACKLOG.md`)
- Tests pass, lint clean, build works. ✅ backend / ⬜ dashboard, package build
- Docs complete: root [README](README.md), [ARCHITECTURE](ARCHITECTURE.md),
  [DEBUGGING](DEBUGGING.md), [TEST](TEST.md), [DEPLOYMENT](DEPLOYMENT.md), this file,
  plus one FRD/PRD and one BACKLOG per feature. 🔄

## Cross-cutting work

| ID     | Item                                                                                                                     | Status            | Evidence |
| ------ | ------------------------------------------------------------------------------------------------------------------------ | ----------------- | -------- |
| P0-CORE | PSD → Scripting → Animator → Compositor → Renderer → MP4 CLI pipeline                                                   | ✅ Done           | 536 module tests pass on `develop @ 1633e52`; E2E `test_system_pipeline_renders_fixture_psd_to_mp4` |
| P0-XDG | XDG Base Directory compliance                                                                                             | ✅ Done           | released `release/2026-09-10-xdg` → main |
| P3-01  | Fix `ruff` import-sort (2 × I001) — lint gate clean                                                                       | ✅ Done           | `ruff check modules/` → "All checks passed!" (2026-09-14) |
| P3-02  | Docs: backlog, deployment guide, testing refresh, PRD roadmap status                                                      | ✅ Done           | PR #60 → `develop @ 1633e52` |
| WS-01  | Decentralize the backlog: per-feature `BACKLOG.md`, FRDs reduced to specification, `docs/` dissolved to repo root         | 🔨 This branch    | branch `docs/decentralize-backlog` |
| WS-02  | README advertises a license the repo does not have                                                                        | ⬜ Open           | `README.md:22` and `README.md:299` link `LICENSE`; no `LICENSE` file is tracked |
| WS-03  | Docs tell agents to run `mypy modules/`; CI type-checks only `modules/scripting/src` and `modules/shared/src`             | ⬜ Open           | `.github/workflows/ci.yml:99`; `AGENTS.md` Quick Facts/Definition of Done, `TEST.md`, `MIGRATION_PYTHON.md` |
| WS-04  | `mypy-cli.ini`, `mypy-compositor.ini`, `mypy-renderer.ini`, `mypy-system.ini` are read by no gate                           | ⬜ Open           | CI runs one scoped mypy command; nothing references these files |
| WS-05  | `pyrightconfig.json` is dead config — CI uses ruff + mypy                                                                   | ⬜ Open           | `.github/workflows/ci.yml` lint job |

## Worktrees in use

- `docs/decentralize-backlog` → WS-01 (this branch).
- `docs/workspace-consistency-v0.2.0` → P3-02, merged; directory still on disk, remove
  once the PR is confirmed closed on the remote.
- `t_ef8b4cc1` → untracked scratch worktree with no branch of record; candidate for removal.

## Risk register

- **Risk:** the dashboard is the only large surface with no verified test run, and v1.0
  is gated on it. **Mitigation:** run `npm test` in `packages/dashboard` and record the
  output as `DASH-01` evidence before any P2 sign-off.
- **Risk:** shared contract regressions are invisible because `modules/shared` tests never
  collect. **Mitigation:** fix the pytest file pattern (`SHARED-01`) before adding more
  taxonomy contracts.
- **Risk:** docs push agents toward `mypy modules/`, which fails on untyped modules, so
  agents report false breakage or skip the gate. **Mitigation:** scope the doc command to
  what CI runs (`WS-03`).
