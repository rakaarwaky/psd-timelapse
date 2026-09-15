# BACKLOG — Workspace

Cross-cutting real condition. Each feature owns a backlog sitting next to its own
specification, so a spec never has to describe what the code happens to do today.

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

## Status policy

- Status is **verified, not self-reported**. A row moves to ✅ only after someone re-ran
  the evidence command and read its output. `⬜` means "not individually evidenced",
  not "broken".
- A PR that merges a fix updates every backlog row that fix invalidates, in the same
  PR. `Last verified` in any `BACKLOG.md` must name a commit hash.
- Legacy ids (`P0-CTRL`, `P1-01`, `P2-01`) keep their meaning inside the feature that
  owns them. New items use a scope prefix: `WS-*` here, `SCRIPT-*`, `ANIM-*`, `COMP-*`,
  `RENDER-*`, `SYSTEM-*`, `SHARED-*`, `CLI-*`, `API-*`, `DASH-*`, `CLIENT-*`.
- Requirement text belongs to `FRD.md`/`PRD.md` only. If a backlog row needs a
  requirement to make sense, the requirement is missing from the spec.

State legend, used in this file and every feature backlog:

| State | Meaning |
|---|---|
| 🔴 Blocking | stops a tier gate |
| ⬜ Open | real work, not started |
| 🟦 In Progress | someone is in it now |
| 🔍 In Review | PR open, awaiting review/CI |
| ⏸️ Blocked | cannot proceed, name the blocker in Actual Condition |
| ❄️ Deferred | intentionally out of current scope, reason in Actual Condition |
| ✅ Done | evidenced complete — cite command/commit/PR |
| 📌 Decision | needs a human/spec call before work can start |

Last verified: `develop @ 62d1bf0`, 2026-09-15 — `pytest modules/` → 556 passed
(benches 34, run separately), `ruff check modules/` clean.

## Definition of "deployment ready" (target v1.0)

- All P0 done. ✅
- All P1 features done + verified (API contract ✅, CLI JSON error envelope ✅). ✅
- P2 local dashboard done + verified. ✅ — `npx vitest run` → 11 files / 49 tests and
  `npm run build` OK recorded at `develop @ 62d1bf0` (2026-09-15); the manual
  AC-001..AC-010 walkthrough is still tracked as `P2-02`.
- P3 explicitly documented as deferred/optional. ✅ (`packages/client/BACKLOG.md`)
- Tests pass, lint clean, build works. ✅ — backend 556 tests, dashboard 49 tests,
  `ruff check modules/` clean, `npm run build` OK at `62d1bf0`.
- Docs complete: root [README](README.md), [ARCHITECTURE](ARCHITECTURE.md),
  [DEBUGGING](DEBUGGING.md), [TEST](TEST.md), [DEPLOYMENT](DEPLOYMENT.md), this file,
  plus one FRD/PRD and one BACKLOG per feature. 🔄

## Cross-cutting work

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| P0-CORE | — | PSD → Scripting → Animator → Compositor → Renderer → MP4 CLI pipeline | P0 | ✅ Done | `pytest modules/` → 556 passed at `develop @ 62d1bf0`; E2E `test_system_pipeline_renders_fixture_psd_to_mp4` green | — |
| P0-XDG | — | XDG Base Directory compliance | P0 | ✅ Done | released `release/2026-09-10-xdg` → main | — |
| P3-01 | — | Fix `ruff` import-sort (2 × I001) — lint gate clean | P3 | ✅ Done | `ruff check modules/` → "All checks passed!" re-run 2026-09-15 at `62d1bf0` | — |
| P3-02 | — | Docs: backlog, deployment guide, testing refresh, PRD roadmap status | P3 | ✅ Done | PR #60 → `develop` | — |
| WS-01 | — | Decentralize the backlog: per-feature `BACKLOG.md`, FRDs reduced to specification, `docs/` dissolved to repo root | — | ✅ Done | merged as PR #62 → `342bb4c` on `develop` | — |
| WS-02 | — | README advertises a license the repo does not have | — | ⬜ Open | `README.md:22` and `README.md:299` link `LICENSE`; no `LICENSE` file is tracked | — |
| WS-03 | — | Docs tell agents to run `mypy modules/`; CI type-checks only `modules/scripting/src` and `modules/shared/src` | — | ⬜ Open | re-verified 2026-09-15 at `62d1bf0`: `AGENTS.md:118` and `TEST.md:48` still say `mypy modules/`; `.github/workflows/ci.yml:121` runs mypy on the two scoped src trees only | — |
| WS-04 | — | `mypy-cli.ini`, `mypy-compositor.ini`, `mypy-renderer.ini`, `mypy-system.ini` are read by no gate | — | ⬜ Open | CI runs one scoped mypy command; nothing references these files | — |
| WS-05 | — | `pyrightconfig.json` is dead config — CI uses ruff + mypy | — | ⬜ Open | `.github/workflows/ci.yml` lint job | — |
| WS-06 | — | CI Tests job runs the whole suite in one process: 3m03s wall clock, of which 105s pytest and 32s `apt-get` | — | ⬜ Open | run `34911924390`: Tests 157s, Lint 14s, Security 13s, Self-Lint 10s, Build 15s; `build` also `needs:` all four, adding a ~21s tail. Parallelizing the job is measured and rejected: `pytest-xdist -n 4` ran the same 528 tests in 138.41s against 59.03s serial on a 12-core host, and a module matrix would put 8 runners each re-paying ~30s of environment set-up plus 32s `apt-get` to shard 59s of work. What is left is the `apt-get` step and the dependency install repeated in every job | — |
| WS-07 | — | Root `python_files` lists `bench_*.py`, so the pass/fail gate runs 34 benchmark timings as tests | — | ✅ Done | resolved by `7950553` (PR #64): benchmark files are out of the gate; benches run separately via `-o "python_files=bench_*.py"` → 34 passed at `62d1bf0` | — |

## Branches in flight

No open PRs as of 2026-09-15: PRs #61–#66 are all merged into `develop` and
`gh pr list --state open` returns empty. The local worktree directories below hold
merged or exhausted branches and are pending removal — removal needs explicit
approval (`AGENTS.md` security rule) and has not been done here.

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

- **Risk:** the dashboard now has a recorded vitest run (49 tests, `DASH-01` closed
  2026-09-15), but none of PRD AC-001..AC-010 has an observed walkthrough against a
  live local API, and v1.0 is gated on P2. **Mitigation:** run the walkthrough and
  record per-AC evidence (`P2-02`) before any P2 sign-off.
- **Risk (closed 2026-09-15):** an agent following `AGENTS.md` ran `pytest
  modules/shared`, collected zero tests, and read that as a green module when the
  command in fact executed nothing. **Resolved by** `23539d5` (PR #65):
  `pytest modules/shared -q` → 28 passed; see `SHARED-01`.
- **Risk:** docs push agents toward `mypy modules/`, which fails on untyped modules, so
  agents report false breakage or skip the gate. **Mitigation:** scope the doc command to
  what CI runs (`WS-03`).
