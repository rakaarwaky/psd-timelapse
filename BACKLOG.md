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

Last verified: `develop @ ba8a4f1`, 2026-09-15 — `pytest modules/` → **553 passed,
3 skipped** (556 collected) in 58.35s with `PSD_RASTER_BACKEND=cpu`. `ruff check modules/`
clean. The eight per-module runs (`pytest modules/<m>`, the command `AGENTS.md` documents)
sum to the same **556**: animator 28, api 43, cli 79, compositor 180, renderer 75,
scripting 81, shared 28, system 42.

Both invocations agree because of two fixes: `modules/shared` now collects its 28 either
way ([SHARED-01](modules/shared/BACKLOG.md), closed by `23539d5`), and the 34 `bench_*`
timing tests are collected by neither (`WS-07`, closed by `7950553`). Before those two
merges the root read 562 passed (564 collected) while the per-module sum was 536. The 3
skips are GPU-path regressions that a forced CPU backend cannot exercise (`WS-09`); 2 of
them were already there before either change, the third arrived with the surface-cache
work in `ba8a4f1`.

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
| P0-CORE | PSD → Scripting → Animator → Compositor → Renderer → MP4 CLI pipeline                                                   | ✅ Done           | `pytest modules/` → 553 passed, 3 skipped on `develop @ ba8a4f1`; E2E `test_system_pipeline_renders_fixture_psd_to_mp4` |
| P0-XDG | XDG Base Directory compliance                                                                                             | ✅ Done           | released `release/2026-09-10-xdg` → main |
| P3-01  | Fix `ruff` import-sort (2 × I001) — lint gate clean                                                                       | ✅ Done           | `ruff check modules/` → "All checks passed!" (2026-09-14) |
| P3-02  | Docs: backlog, deployment guide, testing refresh, PRD roadmap status                                                      | ✅ Done           | PR #60 → `develop @ 1633e52` |
| WS-01  | Decentralize the backlog: per-feature `BACKLOG.md`, FRDs reduced to specification, `docs/` dissolved to repo root         | ✅ Merged         | PR #62 → `342bb4c` on `develop`; this branch corrects the counts it recorded |
| WS-02  | README advertises a license the repo does not have                                                                        | ⬜ Open           | `README.md:22` and `README.md:299` link `LICENSE`; no `LICENSE` file is tracked |
| WS-03  | Docs tell agents to run `mypy modules/`; CI type-checks only `modules/scripting/src` and `modules/shared/src`             | ⬜ Open           | `.github/workflows/ci.yml:99`; `AGENTS.md` Quick Facts/Definition of Done, `TEST.md`, `MIGRATION_PYTHON.md` |
| WS-04  | `mypy-cli.ini`, `mypy-compositor.ini`, `mypy-renderer.ini`, `mypy-system.ini` are read by no gate                           | ⬜ Open           | CI runs one scoped mypy command; nothing references these files |
| WS-05  | `pyrightconfig.json` is dead config — CI uses ruff + mypy                                                                   | ⬜ Open           | `.github/workflows/ci.yml` lint job |
| WS-06  | CI Tests job spends 30s of its 2m3s on environment set-up before pytest starts; the `Run tests` step itself is 86s for the 530 tests that run in 59.5s locally                       | ⬜ Open           | Per-step timings for job `104219884283` (run `34918060053`, `develop @ 342bb4c` + #64): `Set up job` 1s + checkout 2s + `Install uv` 2s + `Set up Python` 1s + `Install system GL libraries` 21s + `Install project` 1s + `Install runtime and test dependencies` 2s, so pytest starts 30s in; `Run tests` then takes 86s and `Collect benchmarks` 1s. The GL step is `sudo apt-get update && apt-get install libegl1 libgl1 ffmpeg` and measured 32s on run `34917633206`, so it varies with the Ubuntu mirrors. The 15 hand-pinned `uv pip install` packages are re-resolved by every job because root `[project]` declares no `dependencies` and `uv.lock` therefore carries nothing real. Caching apt or using an image that ships FFmpeg and GL is the remaining lever and needs a CI-config decision. Parallelism is measured and rejected: `pytest-xdist -n 4` ran the suite in 138.41s against 59.03s serial on a 12-core host (both `562 passed, 2 skipped`, recorded before `WS-07` dropped the benchmarks), and a module matrix would put 8 runners each re-paying ~30s of set-up to shard 86s of work |
| WS-07  | Root `python_files` listed `bench_*.py`, so the pass/fail gate ran 34 benchmark timings as tests                               | ✅ Done           | closed by `7950553` (PR #64). The gate went from 564 collected (562 passed) to 530 collected (528 passed, 2 skipped, 59.5s) on that base, and CI Tests job 2m45s → 2m3s on the same base (`342bb4c`). At `ba8a4f1` the same rule collects 556 and reports 553 passed, 3 skipped in 58.35s — the 26-test rise is new renderer work, not benchmarks returning. The 34 `bench_*` tests (`animator` 7, `compositor` 12, `renderer` 1, `scripting` 14) still run: a `Collect benchmarks` step imports them every CI run, and their timings are read locally with `pytest modules/*/benches -o "python_files=bench_*.py"` |
| WS-08  | Neither `develop` nor `main` is protected, so every gate in `.github/workflows/` is advisory — red CI does not block a merge or push                       | ⬜ Open           | `GET /repos/rakaarwaky/psd-timelapse/branches/develop/protection` and `/main/protection` both → HTTP 404 "Branch not protected" (2026-09-15). PR #62 was merged with `Check UI rasterizer` and `Build distributable` red for the same reason. Enabling protection is a repository-settings change and needs explicit approval |
| WS-09  | CI pins `PSD_RASTER_BACKEND: cpu`, so the three GPU rasterizer regressions skip on every CI run — the gate never exercises the GPU raster path                       | ⬜ Open           | `.github/workflows/ci.yml:70`. On `develop @ ba8a4f1` the skips are `regression_renderer_gpu_rasterizer_thread.py:52` and `:78` ("GPU rasterizer thread affinity is meaningless when the CPU backend is forced") plus `regression_renderer_pipeline_size_invariant.py:176` ("the GPU pipeline invariant is meaningless when the CPU backend is forced"). Measured `72 passed, 3 skipped` in 15.57s under `PSD_RASTER_BACKEND=cpu` against `75 passed` in 7.04s without it, on the same 75 collected tests. The E2E encode alone goes 5.98s → 14.33s. A runner with GPU access, or a documented acceptance that the GPU path is only ever verified locally, closes this |

## Worktrees in use

- `docs/backlog-accuracy` → this branch: corrects the counts and `SHARED-01` scope recorded
  by WS-01, and adds the `WS-06`–`WS-09` findings measured while fixing CI.
- `chore/ci-test-gate` → `WS-07`, merged as PR #64 → `7950553`; worktree and branch still
  present, removal is a destructive cleanup awaiting approval.
- `fix/shared-pytest-collection` → `SHARED-01`, merged as PR #65 → `23539d5`; worktree and
  branch still present, same.
- `docs/workspace-consistency-v0.2.0` → P3-02, merged; directory still on disk, remove
  once the branch is confirmed gone from the remote.
- `docs/decentralize-backlog` → WS-01, merged as PR #62; worktree and branch still present.
- `t_ef8b4cc1` → untracked scratch worktree with no branch of record; candidate for removal.

## Risk register

- **Risk:** the dashboard is the only large surface with no verified test run, and v1.0
  is gated on it. **Mitigation:** run `npm test` in `packages/dashboard` and record the
  output as `DASH-01` evidence before any P2 sign-off.
- **Risk:** a module-level `[tool.pytest.ini_options]` silently empties the per-module
  command that `AGENTS.md` tells agents to run — `SHARED-01` did exactly that for
  `modules/shared`, and `pytest modules/shared` reported "no tests ran" while looking green.
  CI never saw it because its root-level invocation ignored the section. Nothing stops a
  second occurrence. **Mitigation:** the root `Last verified` paragraph now sums the eight
  per-module runs against the root collection (both `530`); re-run that comparison whenever
  a module gains a pytest section or a test file is renamed.
- **Risk:** docs push agents toward `mypy modules/`, which fails on untyped modules, so
  agents report false breakage or skip the gate. **Mitigation:** scope the doc command to
  what CI runs (`WS-03`).
- **Risk:** no branch protection, so a red pipeline is information, not a barrier — CI says
  "all green" and a human or agent can merge over it anyway. **Mitigation:** decide whether
  to require checks on `develop`/`main` (`WS-08`).
