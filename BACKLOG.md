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

Last verified: `develop @ 1633e52`, 2026-09-15 — `pytest modules/` → **562 passed,
2 skipped** (564 collected: 530 functional tests + 34 benchmark tests). `ruff check
modules/` clean. Per-module runs (`pytest modules/<m>`, the command `AGENTS.md` documents)
sum to 536 instead: `modules/shared` collects 0 that way
([SHARED-01](modules/shared/BACKLOG.md)) even though the root invocation runs its 28, and
the 536 already includes the 34 benchmark tests.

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
| P0-CORE | PSD → Scripting → Animator → Compositor → Renderer → MP4 CLI pipeline                                                   | ✅ Done           | `pytest modules/` → 562 passed, 2 skipped on `develop @ 1633e52`; E2E `test_system_pipeline_renders_fixture_psd_to_mp4` |
| P0-XDG | XDG Base Directory compliance                                                                                             | ✅ Done           | released `release/2026-09-10-xdg` → main |
| P3-01  | Fix `ruff` import-sort (2 × I001) — lint gate clean                                                                       | ✅ Done           | `ruff check modules/` → "All checks passed!" (2026-09-14) |
| P3-02  | Docs: backlog, deployment guide, testing refresh, PRD roadmap status                                                      | ✅ Done           | PR #60 → `develop @ 1633e52` |
| WS-01  | Decentralize the backlog: per-feature `BACKLOG.md`, FRDs reduced to specification, `docs/` dissolved to repo root         | ✅ Merged         | PR #62 → `342bb4c` on `develop`; this branch corrects the counts it recorded |
| WS-02  | README advertises a license the repo does not have                                                                        | ⬜ Open           | `README.md:22` and `README.md:299` link `LICENSE`; no `LICENSE` file is tracked |
| WS-03  | Docs tell agents to run `mypy modules/`; CI type-checks only `modules/scripting/src` and `modules/shared/src`             | ⬜ Open           | `.github/workflows/ci.yml:99`; `AGENTS.md` Quick Facts/Definition of Done, `TEST.md`, `MIGRATION_PYTHON.md` |
| WS-04  | `mypy-cli.ini`, `mypy-compositor.ini`, `mypy-renderer.ini`, `mypy-system.ini` are read by no gate                           | ⬜ Open           | CI runs one scoped mypy command; nothing references these files |
| WS-05  | `pyrightconfig.json` is dead config — CI uses ruff + mypy                                                                   | ⬜ Open           | `.github/workflows/ci.yml` lint job |
| WS-06  | CI Tests job runs the whole suite in one process: 3m03s wall clock, of which 105s pytest and 32s `apt-get`                   | ⬜ Open           | run `34911924390`: Tests 157s, Lint 14s, Security 13s, Self-Lint 10s, Build 15s; `build` also `needs:` all four, adding a ~21s tail. Parallelizing the job is measured and rejected: `pytest-xdist -n 4` ran the same 528 tests in 138.41s against 59.03s serial on a 12-core host, and a module matrix would put 8 runners each re-paying ~30s of environment set-up plus 32s `apt-get` to shard 59s of work. What is left is the `apt-get` step and the dependency install repeated in every job |
| WS-07  | Root `python_files` lists `bench_*.py`, so the pass/fail gate runs 34 benchmark timings as tests                               | ⬜ Open           | `pyproject.toml:48`; `pytest modules/animator/benches modules/compositor/benches modules/renderer/benches modules/scripting/benches --collect-only -q` → 34 (animator 7, compositor 12, renderer 1, scripting 14). Fix in progress on `chore/ci-test-gate`, unmerged |

## Worktrees in use

- `docs/backlog-accuracy` → corrects the test counts and `SHARED-01` scope recorded by WS-01.
- `chore/ci-test-gate` → WS-07, plus the `--disable-warnings`/`--durations` hygiene and the
  `build` `needs:` tail described in WS-06.
- `fix/shared-pytest-collection` → SHARED-01.
- `docs/workspace-consistency-v0.2.0` → P3-02, merged; directory still on disk, remove
  once the branch is confirmed gone from the remote.
- `docs/decentralize-backlog` → WS-01, merged as PR #62; worktree and branch still present.
- `t_ef8b4cc1` → untracked scratch worktree with no branch of record; candidate for removal.

## Risk register

- **Risk:** the dashboard is the only large surface with no verified test run, and v1.0
  is gated on it. **Mitigation:** run `npm test` in `packages/dashboard` and record the
  output as `DASH-01` evidence before any P2 sign-off.
- **Risk:** an agent following `AGENTS.md` runs `pytest modules/shared`, sees "no tests ran",
  and reads that as a green module when the command in fact executed nothing. **Mitigation:**
  fix the pytest file pattern (`SHARED-01`) before adding more taxonomy contracts. CI is not
  exposed to this: its root-level `pytest modules/` does collect and run the 28.
- **Risk:** docs push agents toward `mypy modules/`, which fails on untyped modules, so
  agents report false breakage or skip the gate. **Mitigation:** scope the doc command to
  what CI runs (`WS-03`).
