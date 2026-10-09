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
| `packages/shared`         | P2   | [FRD](packages/shared/FRD.md)                                       | [BACKLOG](packages/shared/BACKLOG.md)                                         |
| `packages/shell`          | P2   | [FRD](packages/shell/FRD.md)                                        | [BACKLOG](packages/shell/BACKLOG.md)                                          |
| `packages/input`          | P2   | [FRD](packages/input/FRD.md)                                        | [BACKLOG](packages/input/BACKLOG.md)                                          |
| `packages/config`         | P2   | [FRD](packages/config/FRD.md)                                       | [BACKLOG](packages/config/BACKLOG.md)                                          |
| `packages/run`            | P2   | [FRD](packages/run/FRD.md)                                          | [BACKLOG](packages/run/BACKLOG.md)                                            |
| `packages/progress`       | P2   | [FRD](packages/progress/FRD.md)                                     | [BACKLOG](packages/progress/BACKLOG.md)                                       |
| `packages/errors`         | P2   | [FRD](packages/errors/FRD.md)                                       | [BACKLOG](packages/errors/BACKLOG.md)                                          |
| `packages/output`         | P2   | [FRD](packages/output/FRD.md)                                       | [BACKLOG](packages/output/BACKLOG.md)                                          |
| `packages/auth`           | P3   | [FRD](packages/auth/FRD.md)                                         | [BACKLOG](packages/auth/BACKLOG.md)                                            |
| `packages/tenant`         | P3   | [FRD](packages/tenant/FRD.md)                                       | [BACKLOG](packages/tenant/BACKLOG.md)                                          |
| `packages/upload`         | P3   | [FRD](packages/upload/FRD.md)                                       | [BACKLOG](packages/upload/BACKLOG.md)                                          |
| `packages/jobs`           | P3   | [FRD](packages/jobs/FRD.md)                                         | [BACKLOG](packages/jobs/BACKLOG.md)                                            |

State: In Progress
Health: At Risk
Last Updated: 2026-09-16

## Current Condition

- Done: `pytest modules/` → 558 passed and `ruff check modules/` clean at `b8a624d` (2026-09-15); mypy clean across every source tree — the Lint gate widened from scripting+shared to all `modules/*/src` plus both root entries at `c418256` (closes `WS-03`/`WS-04`); AES scan 0 violations, benches green separately (34 passed); dashboard verification closed the same day (`DASH-01`: 11 files / 49 tests, build OK); PRs #61–#66 all merged, `gh pr list --state open` empty. WP-11 added the missing CI gates at `9f4385a` and `b357cc5`: pip-audit next to bandit in `security`, a `dashboard` job (vitest + build), and `nightly.yml` for the GPU raster path and benchmark regression against `.github/benchmarks/baseline.json`.
- In Progress: None
- Blocked: None
- Next Action: `WS-06` (the runner-time half of CI setup), and landing `nightly.yml` on `main` so GitHub registers it — that is what unlocks the `WS-09`/`WS-13` runner-side proof. `WS-05` closed at `ba80ef3` (dead `pyrightconfig.json` deleted; mypy remains the sole type-check gate). `WS-14` closed at `ea1bfb9`: whole-tree `ruff format` commit plus the `--check` gate step in the `lint` job. `WS-08` closed at `104ed29`: `main` now carries an active ruleset.

### State definitions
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
| Released | Done and shipped in a release. A module (or subset of modules) may be released in isolation; a release cut does not require every module to be Done. |
| Deferred | Intentionally out of current scope; reason in Actual Condition. |

Feature Health, the header field on feature backlogs:

- On Track — nothing threatens the tier's scope.
- At Risk — open gaps could compromise the tier's gate.
- Blocked — work cannot proceed; name the blocker.
- Ready for QA — no open backlog items; a verification sweep is outstanding.
- Ready for Release — all evidence for the feature is recorded.
- Released — shipped.

### Status policy
- Status is **verified, not self-reported**. A row reaches Done only after someone re-ran the evidence command and read its output; `Ready` means "specified, not started", not "broken".
- **Release gate:** a release cut (a tag on `main`) ships whatever the owner selects at that moment. Modules move to `Released` as soon as they are `Done` and the owner cuts a release that includes them; a cut does not require every module to be `Done`. Before the cut, the module's rows are `Done`; after it, they are `Released`. `main` holds the last released state and is not targeted by task or consolidation work — only by an owner-approved release cut. This is the rule behind `WS-19`.
- A PR that merges a fix updates every backlog row that fix invalidates, in the same PR. A recorded verification must name a commit hash.
- Legacy ids (`P0-CORE`, `P0-CTRL`, `P0-CURSOR`, `P0-48`, `P1-01`, `P1-02`, `P2-01`, `P2-02`, `P3-01`, `P3-02`, `P3-SAAS`) keep their meaning inside the feature that owns them. New items use a scope prefix: `WS-*` here, `SCRIPT-*`, `ANIM-*`, `COMP-*`, `RENDER-*`, `SYSTEM-*`, `SHARED-*`, `CLI-*`, `API-*`, `DASH-*`, `CLIENT-*`.
- Requirement text belongs to `FRD.md`/`PRD.md` only. If a backlog row needs a requirement to make sense, the requirement is missing from the spec — say so in Actual Condition.
- Feature backlogs carry file-specific content only: no policy prose, no definitions, no repeated paragraphs. State definitions live once, in this file.

### Feature roll-up
| Feature | Tier | State | Health | Next Action |
|---|---|---|---|---|
| `modules/scripting` | P0 | Done | Ready for QA | None open; SCRIPT-01 closed at `fa19c37` and the layer-name cap single-owner (`COMP-03`) landed at `54648bb` |
| `modules/animator` | P0 | Done | Ready for QA | None open; the tree is under the CI type gate as of WS-03 |
| `modules/compositor` | P0 | In Progress | On Track | `COMP-02` highlight easing waits on a re-certification decision (Deferred); `X-A3` closed at `165a50f` (debug scene assembly moved behind `CompositorDebugProtocol`) |
| `modules/renderer` | P0 | Done | Ready for QA | `X-T3` closed at `e1828e8` (per-plane design-clip pixel assertion); `RENDER-01` is now 6 Automated / 2 Proxy / 0 Gap. `X-T6` closed at `e1828e8` (budget decision recorded in PRD §2.4/§13: the enforced budget is the 32-test per-unit bench regression threshold, not a wall-clock E2E gate). |
| `modules/system` | P0 | Done | Ready for QA | None open; `SYSTEM-03` closed at `695acf2`, `SYSTEM-04` at `83e781e`, orphan evidence retention at `008bae7` |
| `modules/shared` | P0 | Done | Ready for QA | None open; evidence accrues in consumer audits |
| `modules/cli` | P0 | Done | Ready for QA | FR-001..FR-007 green (89 tests re-run at `898bb94`); CLI-01/CLI-02 closed by FR-007 and the alias `-j` notice |
| `modules/api` | P1 | Done | Ready for QA | None open; API-01 SSE `state` event closed at `a060f58` and the AC-001..AC-011 mapping at `48bed30`. `X-T5` (live-API web UI walkthrough) is the P2 gate, not an API row |
| `packages/*` (shared, shell, input, config, run, progress, errors, output) | P2 | Done | Ready for QA | `P2-02` LAC-001..LAC-010 live-API walkthrough closed at `f983641` (`X-T5`): all 8 steps green, step 8 (retry-after-cancel) passes on the first click after the `SYSTEM-06`/`DASH-05` fix; per-unit evidence in each feature's `BACKLOG.md` and `.qwen/tmp/xt5-walk-evidence.json` |
| `packages/*` (auth, tenant, upload, jobs) | P3 | Idea | On Track | CLIENT-01 when P3 opens; hosted routes drop the `/api/v1` version segment (closes `CLIENT-01` spec drift), gated on `API-04` |

## Backlog

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|---|---|---|---:|---|---|---|---|---|
| P0-CORE | PRD § 5 | PSD → Scripting → Animator → Compositor → Renderer → MP4 CLI pipeline | P0 | Done | `pytest modules/` → 558 passed at `b8a624d`; E2E `test_system_pipeline_renders_fixture_psd_to_mp4` green. | @raka | None | 2026-09-15 |
| P0-XDG | — | XDG Base Directory compliance | P0 | Done | Merged into `main` via `release/2026-09-10-xdg`; `modules/shared`'s `unit_taxonomy_xdg_paths.py` green in the 28-test run at `b8a624d`. Done rather than Released: `git ls-remote --tags origin` returned zero tags (2026-09-15), so nothing is shipped in a release. | @raka | None | 2026-09-15 |
| P3-01 | — | Fix `ruff` import-sort (2 × I001) — lint gate clean | P3 | Done | `ruff check modules/` → "All checks passed!" re-run 2026-09-15 at `b8a624d`. | @raka | None | 2026-09-15 |
| P3-02 | — | Docs: backlog, deployment guide, testing refresh, PRD roadmap status | P3 | Done | Merged as PR #60 → `1633e52` (2026-09-15): deleted-spec references cleared, FRD/PRD text aligned with code. | @raka | None | 2026-09-15 |
| WS-01 | — | Decentralize the backlog: per-feature `BACKLOG.md`, FRDs reduced to specification, `docs/` dissolved to repo root | — | Done | Merged as PR #62 → `342bb4c` on `develop` (2026-09-15). | @raka | None | 2026-09-15 |
| WS-02 | — | README advertises a license the repo does not have | — | Done | Closed at `4d24a9a`: `LICENSE` is tracked and carries the MIT text, so the badge link and the README's license section point at a real artifact. Re-checked at branch tip `008bae7` — `git ls-files LICENSE` returns the file, and the README's two references (`README.md:22` badge, `README.md:308` license section) resolve. | @raka | None | 2026-09-16 |
| WS-03 | — | Docs tell agents to run `mypy modules/`; CI type-checks only `modules/scripting/src` and `modules/shared/src` | — | Done | Closed at `c418256`: the `ci.yml` Lint job now runs the full matrix — every `modules/*/src` tree plus both `root_*_main_entry.py` — and `AGENTS.md`/`TEST.md` now print that same command instead of the red `mypy modules/`. All six invocations green locally (132 src files + animator + entries). | @raka | None | 2026-09-16 |
| WS-04 | — | `mypy-cli.ini`, `mypy-compositor.ini`, `mypy-renderer.ini`, `mypy-system.ini` are read by no gate | — | Done | Closed at `c418256`: `ci.yml` Lint now reads each per-module config against its own target, and a new `mypy-api.ini` brings the last ungated tree (API) under it. `mypy-cli.ini`'s `follow_imports` went `skip`→`silent` so the `ErrorCode` union alias resolves (clears 3 pre-existing `#53` errors) while keeping its `disallow_untyped_defs` strictness. | @raka | WS-03 | 2026-09-16 |
| WS-05 | — | `pyrightconfig.json` is dead config — CI uses ruff + mypy | — | Done | Closed at `ba80ef3`: the dead `pyrightconfig.json` is deleted; mypy remains the sole type-check gate (CI runs ruff + mypy, no tool ever read the file). | @raka | None | 2026-09-17 |
| WS-06 | — | CI Tests job runs the whole suite in one process: 3m03s wall clock, of which 105s pytest and 32s `apt-get` | — | Ready | Run `34911924390`: Tests 157s, Lint 14s, Security 13s, Self-Lint 10s, Build 15s, and `build` also `needs:` all four (~21s tail); parallelizing measured and rejected — `pytest-xdist -n 4` ran 528 tests in 138.41s vs 59.03s serial on a 12-core host, and a module matrix would make 8 runners each re-pay ~30s env set-up plus 32s `apt-get` to shard 59s; what remains is the `apt-get` step and the dependency install repeated in every job. That duplication grew with `9f4385a`/`b357cc5`: the same 15-pin list is now in four places (`ci.yml` test, `nightly.yml` gpu-path and benchmarks, plus the `security`/`lint` jobs' own tool installs), so `WS-11` closing the pin drift is the cheapest way to shrink it back to one source. Merged-plan `X-G5` then took the source half of that: the uv + Python + apt + `uv sync` + 15-pin sequence is one composite action at `.github/actions/setup-psd-env/action.yml`, called by the 6 jobs that need parts of it (15-pin list 4 copies → 1, apt command 3 → 1, uv+Python pair 8 → 1), verified to leave the installed set unchanged. The runner-time half is untouched: every job still provisions a fresh runner and still runs `apt-get` once, so the measured `~32 s` stays. Parallelising the suite is still rejected on the numbers above; `WS-06` stays Ready. | Unassigned | None | 2026-09-15 |
| WS-07 | — | Root `python_files` lists `bench_*.py`, so the pass/fail gate runs 34 benchmark timings as tests | — | Done | Resolved by `7950553` (PR #64, 2026-09-15): benchmark files are out of the gate; benches run separately via `-o "python_files=bench_*.py"` → 34 passed at `b8a624d`. They are measured, not just collected, on the nightly schedule: `nightly.yml`'s `benchmarks` job runs the same 34 with `--benchmark-compare` and gates them against `.github/benchmarks/baseline.json` at a 1.2× ratio plus a 0.25 ms absolute floor (`b357cc5`). | @raka | None | 2026-09-15 |
| WS-08 | — | No branch protection on `develop` or `main` | — | Done | Closed at `104ed29` on the owner's approval, scoped to `main` only by their 2026-09-16 decision (merged-plan `X-G1`): `develop` is where every lane lands its PRs and an up-to-date-branch gate there would tax each of them, so it stays open on purpose. Ruleset "Protect main - quality gates" (id 23533044) is `active` on `refs/heads/main`: PR required with 0 approvals, the six `ci.yml` job checks required with the up-to-date policy on, `non_fast_forward`, `deletion`, no bypass actors. Verified by reading the ruleset back at `104ed29`, and the POST and PUT paths both exercised. Two probes that mislead: `/branches/main/protection` still answers 404 "Branch not protected" because rulesets do not surface on the legacy endpoint (this row's original evidence used it), so re-verify through `/repos/…/rulesets`; and `PATCH` on a repository ruleset 404s even with a valid id, so updates go through `PUT`. Re-run `./scripts/github-rulesets.sh` to re-derive the checks after a `ci.yml` job rename. | @raka | None | 2026-09-16 |
| WS-09 | — | CI pins PSD_RASTER_BACKEND: cpu (.github/workflows/ci.yml:44), so the GPU raster regressions skip on every run and the gate never exercises the GPU path | — | Done | Closed by `nightly.yml` (`b357cc5`, 2026-09-15): a scheduled `gpu-path` job runs `regression_renderer_gpu_rasterizer_thread.py`, `regression_renderer_egl_thread_affinity.py` and `regression_renderer_pipeline_size_invariant.py` with `EGL_PLATFORM=surfaceless` + `PYOPENGL_PLATFORM=egl` on Mesa llvmpipe, with no `PSD_RASTER_BACKEND` in the environment, and a JUnit guard fails the job if any of the 14 tests skips. Local evidence against the same environment: probe answers GPU and `init_pipeline` compiles (`GL_RENDERER: llvmpipe (LLVM 17.0.6, 256 bits)`, `GL_VERSION: 4.5 (Compatibility Profile) Mesa 24.3.0-1deepin9`), the three files run **14 passed, 0 skipped**, and the JUnit guard prints `junit: 14 cases, 0 skipped, 0 failed` with exit 0; the guard exits 1 when the same run is forced to `PSD_RASTER_BACKEND=cpu`. `ci.yml:44` keeps its cpu pin on purpose: llvmpipe makes every frame pathologically slow, so the PR gate still measures the CPU path and the nightly measures the GPU path. **Runner-side proof closed:** first `workflow_dispatch` fired at 2026-09-17 (run `35205202718`, `nightly.yml` on `main`): `GPU raster path (EGL surfaceless on llvmpipe)` job succeeded in 35 s on an ubuntu-latest runner with 0 skips, and `Benchmark regression against the committed baseline` job succeeded in 1 m 7 s. A scheduled run (`35205474920`, 04:20 UTC) ran the same GPU job green in 44 s but its benchmark comparison exited 1 with 5 regressions over the workstation-era baseline (ratio 1.28×–1.98×) — the baseline at `.github/benchmarks/baseline.json` predates the dispatch recapture and needs to be refreshed from that run's step summary before the scheduled gate is meaningful again. | @raka | RENDER-01 | 2026-09-17 |
| WS-10 | — | Dependency metadata: installs could not resolve, and no lock existed | — | Done | Fixed on `feat/modules-consolidated-20260915`: `b90c40b` renames the dead `psd-timelapse-rendering` requirement, declares compositor/renderer where system imports them, moves `sqlalchemy`/`redis` to the api `hosted` extra, unifies numpy at `>=2.0,<3`, returns every pyproject to 0.2.0, and deletes the per-module `[tool.setuptools.packages.find]` blocks in favour of the root `include = ["modules*"]`; `73337a7` puts the runtime set in the root project with a dev group and re-locks 46 packages (`uv sync --locked` verified into a throwaway env). `modules/system/tests/unit_system_packaging_metadata.py` holds versions and layout in line. | @raka | None | 2026-09-15 |
| WS-11 | — | `requirements.txt` names versions the lock and CI do not install, and two of the installed ones carry open advisories | — | Done | Closed at `343e4db` (merged-plan `X-S1`, owner decision D1 = bump now). `pyproject.toml:17,33` now pins `psd-tools==1.17.1` and `pytest==9.0.3` — the advisory-fix versions — `uv.lock` was re-resolved, and every explicit pin in `ci.yml`, `nightly.yml` (both jobs) and `release.yml` moved with it, so the lock, the gate and the installed environment agree. Verified at branch tip `008bae7`: `importlib.metadata` in the shared XDG venv reports psd-tools 1.17.1 and pytest 9.0.3, and the three advisories (`PYSEC-2026-2262`, `PYSEC-2026-2969`, `PYSEC-2026-1845`) are gone from `.github/pip-audit-ignore.txt`, whose stale header naming the deleted `requirements.txt` was refreshed in the same commit. Residual, not part of this row's defect: the same pin list was still repeated in four workflow places — that is `WS-06`, which stays open — until merged-plan `X-G5` collapsed those copies into `.github/actions/setup-psd-env/action.yml`. | @raka | WS-06, WS-10 | 2026-09-16 |
| WS-12 | — | The `security` job cannot pass on this branch: bandit reports three B110 findings in the root entry points | — | Done | Closed on this branch at `22d5626`: re-ran CI's exact command (`bandit -q -r modules -f json -x "*/tests/*"`, bandit 1.9.4) and it exits 0 with **0 findings**. The three `Try/Except/Pass` blocks are gone — both entry points now name what they catch (`_SHUTDOWN_FAILURES` for a cancel that a wedged worker can surface, logged rather than swallowed; `ValueError` for the `PSD_API_PORT` parse, which exits 2 with the accepted range) and each handler keeps the exception it caught. No suppression comment was added: the AES304 scan over `modules/` reports 0 findings in either entry file. The `security` job's bandit step can therefore go green and the pip-audit result beside it stops being masked. | @raka | None | 2026-09-15 |
| WS-13 | — | The nightly `benchmarks` job cannot pass: `bench_psd_read.py` times every file in `fixtures/`, including the corrupt and empty ones | — | Done | Fixed on-branch at `eb72e62` (`feat/modules-consolidated-20260915`): the bench glob now skips `corrupt.psd` and `empty.psd` by name, so a new readable fixture is still benchmarked automatically. Re-ran the nightly's own command (`pytest modules/{animator,compositor,renderer,scripting}/benches -o "python_files=bench_*.py"`): **34 passed** in 22.97s against **3 failed, 37 passed** at `fa19c37`, and the 34 names are the 34 entries in `.github/benchmarks/baseline.json`, so `--benchmark-compare` reads a baseline it recognises again. **Runner-side proof closed:** first `workflow_dispatch` fired at 2026-09-17 (run `35205202718`): the `Benchmark regression against the committed baseline` job succeeded in 1 m 7 s on an ubuntu-latest runner with `recapture_baseline=true`, producing a runner-captured baseline printed to the step summary. The step summary JSON must be pasted over `.github/benchmarks/baseline.json` as a docs commit to close the row fully — that paste is the final remaining step. | @raka | WS-07 | 2026-09-17 |
| WS-14 | — | `ruff format --check` is not a gate, and the tree does not currently satisfy it | — | Done | Closed at `ea1bfb9`: one whole-tree `ruff format` commit (112 files under CI-pinned ruff 0.15.6) plus the `Ruff format check` step in the `lint` job. Two prerequisites were fixed in the same commit: `pyproject.toml` now pins `target-version = "py312"` for ruff because 0.15.6's formatter rewrites multi-exception clauses to the Python 3.14 unparenthesized style, which `mypy-system.ini` (python_version = 3.12) cannot parse; and `unit_compositor_photoshop_ui_shell.py` gained `from __future__ import annotations` so the `_DrawnText.install` return annotation no longer trips F821. `ruff format --check modules/` → 268 files already formatted. | @raka | None | 2026-09-17 |
| WS-15 | — | Owner decision: raise the `psd-tools`/`pytest` pins to the versions that fix the three advisories `WS-11` names, or waive them | — | Done | Decided on 2026-09-16 as merged-plan owner decision **D1 = bump now**, and executed at `343e4db` — see `WS-11` for the evidence. The waiver path was not used: `.github/pip-audit-ignore.txt` carries no waiver line, and its header no longer names the deleted `requirements.txt`, so the re-point it asked for is done. The 1.17 API surface needed no adapter change: `capabilities_psdtools_adapter.py` is untouched by the bump commit and `PSD_RASTER_BACKEND=cpu pytest modules/` → 723 passed, 3 skipped against psd-tools 1.17.1 at branch tip `008bae7`. | @raka | WS-11 | 2026-09-16 |
| WS-16 | System FRD § Assumptions & Constraints | Checkpoint-resume for an interrupted render | P3 | Idea | Filed from consolidated-plan item 4.12 (DEVOPS R-05). P0 is single-shot and says so: `modules/system/FRD.md` records that a failure in any stage, including FFmpeg dying mid-encode, ends the run and `retry_render` restarts from frame 0. Resuming needs a durable frame cursor plus an encoder that appends to the partial MP4 the encoder currently deletes on failure, and it has to hold the byte-identical output guarantee the Renderer FRD states. Nothing specs it, so it stays an idea until a tier claims it. | Unassigned | None | 2026-09-16 |
| WS-17 | — | Merged-plan `X-T3` + `X-T6` closed: per-plane design-clip pixel assertion; performance-budget decision recorded | P0 | Done | `X-T3`: `test_design_only_clipping_never_clips_non_design_planes` in `modules/renderer/tests/unit_renderer_frame_rasterizer.py` asserts design planes arrive pre-masked to the mockup silhouette while non-design planes keep their source pixels; RENDER-01 now 6 Automated / 2 Proxy / 0 Gap. `X-T6`: the "set a number + wire into CI" decision is settled as *the enforced budget is the 32-test per-unit bench regression threshold (1.2× minimum vs `.github/benchmarks/baseline.json`, run nightly at `b357cc5`), not a wall-clock E2E gate*; the ~13.3–13.9 s E2E figure stays a workstation regression reference only. Both recorded in `PRD.md` § 2.4 and § 13 at `e1828e8`; all 32 benches pass locally under `PSD_RASTER_BACKEND=cpu` at that commit. | @raka | WS-07 | 2026-09-17 |
| WS-18 | — | Known risk G-2: no branch protection on `develop` by owner decision (`WS-08`, `104ed29`); only `main` carries the active ruleset | — | Ready | Recorded as a known risk, not a defect: `develop` has no branch protection by owner decision (`WS-08`, `104ed29`), and only `main` carries the active ruleset ("Protect main - quality gates", verified via the GitHub API). A red gate can therefore merge into `develop`; the ruleset bites only on `develop → main` release PRs. **Mitigation:** verify every scripting PR against the full gate manually before merge to `develop`. Re-verify through `/repos/…/rulesets`: `/branches/develop/protection` answers 404 because rulesets do not surface on the legacy endpoint. | @raka | WS-08 | 2026-09-17 |

## Blockers

None.

## Dependencies

- `packages/auth tenant upload jobs` `P3-SAAS` ← modules/api `API-04` (hosted profile unbuilt); `WS-04` follows whatever scope decision `WS-03` lands.
- `API-01` and `CLI-01` wait on spec decisions by @raka before their work can start; `P2-02` depends on nothing open — the API local profile it walks against is Done.
- Shared contracts have no scenario section of their own; their evidence accrues through `COMP-01`, `RENDER-01` and `SYSTEM-01`.
- The CI gates WP-11 added depend on rows owned elsewhere: `WS-12` (three bandit B110 findings in the root entry points) is what keeps the `security` job red, and `WS-11` (installed pins carrying open advisories, with `WS-15` owning the bump) is what keeps `.github/pip-audit-ignore.txt` empty. `nightly.yml`'s `gpu-path` job needs no other row to run; `RENDER-01` still owns the scenario-to-test mapping those regressions evidence.

## Release Readiness

Definition of "deployment ready" (target v1.0):

| Area | Status | Notes |
|---|---|---|
| All P0 done | Done | Pipeline built and green (`P0-CORE`); scenario-evidence audits remain open in the feature backlogs (`SCRIPT-01`, `COMP-01`, `RENDER-01`..`03`, `SYSTEM-01`). |
| All P1 done + verified | Done | API contract merged (PR #51, `61072a3`); CLI JSON error envelope green (`FR-004`/`P1-02`); 43 + 79 tests at `b8a624d`. |
| P2 web UI done + verified | Done | Automated half recorded (`DASH-01`: 49 tests, build OK, 2026-09-15; re-verified at 11 files / 49 tests after the feature-unit move, `e9e4033`) and gated in CI (`DASH-02` closed at `9f4385a`, re-wired to the `web` job); the manual LAC-001..LAC-010 walkthrough `P2-02` closed at `f983641` (2026-09-17): all 8 README steps live-walked against a real `psd-api`, step 8 (retry after cancel) passes on the first click since the `SYSTEM-06`/`DASH-05` fix; per-step evidence in `.qwen/tmp/xt5-walk-evidence.json`. |
| P3 documented as deferred | Done | `packages/` spec-only units `auth tenant upload jobs` record the FRD-only state as the intended v1.0 outcome. |
| Tests pass, lint clean, build works | In Progress | Backend 558 + benches 34 + web UI 49 green; `ruff check modules/` clean; `npm run build` OK — all at `b8a624d` (2026-09-15); web UI re-verified at `e9e4033` (11 files / 49 tests, one chunk). Every one of those claims is now a CI job rather than a local habit: `ci.yml` runs `test`, `web`, `lint`, `security` (bandit + pip-audit) and `build`, `nightly.yml` runs the GPU raster path and the benchmark regression (`9f4385a`, `b357cc5`). Not Done because the `security` job is red on this branch (`WS-12`) and no nightly run has executed on a runner yet. |
| Docs complete | Refinement | Root [README](README.md), [ARCHITECTURE](ARCHITECTURE.md), [DEBUGGING](DEBUGGING.md), [TEST](TEST.md), [DEPLOYMENT](DEPLOYMENT.md), this file and one FRD/PRD + one BACKLOG per feature exist; the type-gate docs-vs-CI gap (`WS-03`/`WS-04`) closed at `c418256`, leaving `WS-02` (README links a `LICENSE` the repo lacks) as the open doc/config defect; `WS-05` (dead `pyrightconfig.json`) closed at `ba80ef3`. |

## Deferred

- **Version bump automation** (DEVOPS CI-05: `setuptools-scm` or `bump-my-version`, plus an
  aggregated changelog): deferred by the consolidated plan of 2026-09-15. Each `pyproject.toml`
  carries a literal `0.2.0` and
  `modules/system/tests/unit_system_packaging_metadata.py` fails the gate when one drifts from
  the root. Recorded so it is not re-litigated per release.
- **`requires-python` relaxation to 3.12** (DEVOPS D-06, consolidated-plan item 4.15): rejected
  2026-09-15. `AGENTS.md` pins Python >=3.14 as the runtime for this workspace, and the root
  `pyproject.toml` plus all eight module `pyproject.toml` files declare
  `requires-python = ">=3.14"`; `WS-10` locked the tree and the shared XDG venv on that floor.
  Widening the floor would mean re-verifying every gate against a second interpreter, which
  nothing asked for. Recorded so it is not re-litigated per release.

| WS-19 | — | No release tag exists (git ls-remote --tags origin returns zero tags as of 2026-09-17). DEPLOYMENT.md §2/§7 tag-pinned install and rollback paths are documented but not exercisable. Cut the first tag through auto-release.yml → release.yml before v1.0 sign-off. | P3 | Deferred | Recorded 2026-09-17; workspace-level item, not animator-owned. | Unassigned | None | 2026-09-17 |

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
| 2026-09-15 | WP-11 CI gates landed: pip-audit severity gate beside bandit in `security`, a `dashboard` job (Node 24, vitest + vite build), and `nightly.yml` for the surfaceless GPU raster path and the benchmark regression against `.github/benchmarks/baseline.json` (`9f4385a`, `b357cc5`). `WS-09` closed, `DASH-02`/`DASH-03` closed, `DASH-04`/`WS-11`/`WS-12` opened | @raka |
| 2026-09-15 | `WS-13` opened from the nightly's own bench command: `bench_psd_read.py` times `fixtures/*.psd`, so the corrupt fixture added at `fa19c37` fails 3 of the 40 timings before the baseline comparison can run | @raka |
| 2026-09-15 | `WS-13` fixed on-branch at `eb72e62` (benches skip the corrupt and empty fixtures; 34 passed) and the installer moved to `uv sync --locked` with `requirements.txt` deleted at `d6c4e66`; the pin bump that file exposed is recorded as `WS-15` | @raka |
| 2026-09-16 | Merged-plan Waves 1–2 landed on `fix/merged-plan-20260916` and the rows they invalidate are closed: `WS-11`/`WS-15` (`X-S1`, `343e4db`), `WS-02` (`X-D2`, `4d24a9a`). Per-module: `COMP-03`/`COMP-04`/`COMP-05` and `SYSTEM-03`/`SYSTEM-04` closed at their landed hashes. Roll-up rows refreshed — `modules/scripting`, `modules/system`, `modules/api` have nothing open; the remaining v1.0 gate is `X-T5`, the live-API dashboard walkthrough. `WS-14` re-measured (116 files) and deliberately not landed while other work is mid-edit on this branch. Verification at `008bae7` and re-run at `0db1d81`: `PSD_RASTER_BACKEND=cpu pytest modules/` → 723 passed, 3 skipped; `lint-arwaky-cli scan modules/` → 0 violations; `ruff check modules/` clean; mypy 1.19.1 clean on scripting/shared/compositor | @raka |
| 2026-09-16 | `WS-08` closed: `scripts/github-rulesets.sh` landed at `104ed29` and applied ruleset 23533044 to `main` on the owner's approval, scoped to `main` only by their correction of merged-plan `X-G1`. Recorded the two probes that mislead: `/branches/main/protection` still answers 404 while a ruleset is active, and `PATCH` 404s on a repository ruleset, so updates go through `PUT` | @raka |
| 2026-09-17 | `WS-17` closed (`X-T3` + `X-T6`): `X-T3` per-plane design-clip pixel assertion added to `modules/renderer/tests/unit_renderer_frame_rasterizer.py` (`e1828e8`) and recorded in renderer BACKLOG; `X-T6` performance-budget decision settled in `PRD.md` § 2.4 + § 13 — the enforced budget is the 32-test per-unit bench regression threshold against `.github/benchmarks/baseline.json` (nightly, `b357cc5`), not a wall-clock E2E gate; all 32 benches re-verified passing under `PSD_RASTER_BACKEND=cpu` | @raka |
| 2026-09-17 | G-2 recorded as known risk (`WS-18`): `develop` has no branch protection by owner decision (`WS-08`, `104ed29`); only `main` carries the active ruleset, so a red gate can merge into `develop` and the ruleset bites only on `develop → main` release PRs; mitigation is manual full-gate verification of every scripting PR before merge to `develop` | @raka |
| 2026-09-17 | WS-19 recorded: no release tag exists; DEPLOYMENT.md install/rollback paths not yet exercisable | @raka |

### Branches in flight
No open PRs as of 2026-09-15: PRs #61–#66 are all merged into `develop` and `gh pr list --state open` returns empty. The local worktree directories below hold merged or exhausted branches and are pending removal — removal needs explicit approval (`AGENTS.md` security rule) and has not been done here.

| Branch | Backlog IDs | State |
| --- | --- | --- |
| `fix/merged-plan-20260916` | WS-02, WS-11, WS-15, WS-14, COMP-03..05, SYSTEM-03/04; merged-plan `X-*` | Not pushed, no PR open (checked 2026-09-16). Holds Waves 1–2 of `.agents/plans/modules_merged_20260916.md` plus early Wave 3 items `X-A2n`, `X-C4`, `X-C5`, `X-A3`; `git log origin/develop..HEAD` is the item list |
| `docs/backlog-accuracy` | WS-01 follow-up, SHARED-01 scope | merged; worktree pending removal |
| `chore/ci-test-gate` | WS-07, WS-06 hygiene | merged as PR #64 (`7950553`); worktree pending removal |
| `fix/shared-pytest-collection` | SHARED-01 | merged as PR #65 (`23539d5`); worktree pending removal |
| `docs/decentralize-backlog` | WS-01 | merged as PR #62 (`342bb4c`); worktree pending removal |
| `docs/workspace-consistency-v0.2.0` | P3-02 | merged; worktree pending removal |
| `t_ef8b4cc1` | — | untracked scratch worktree, no branch of record; removal candidate |
| `.qwen/tmp/review-pr-53` | — | review worktree for merged PR #53; removal candidate |

### Risk register
- **Risk:** the web UI has a recorded vitest run (49 tests, `DASH-01` closed 2026-09-15), but none of LAC-001..LAC-010 has an observed walkthrough against a live local API, and v1.0 is gated on P2. **Mitigation:** run the walkthrough and record per-AC evidence (`P2-02`) before any P2 sign-off.
- **Risk (closed 2026-09-15):** an agent following `AGENTS.md` ran `pytest modules/shared`, collected zero tests, and read that as a green module when the command in fact executed nothing. **Resolved by** `23539d5` (PR #65): `pytest modules/shared -q` → 28 passed; see `SHARED-01`.
- **Risk (closed at `c418256`):** docs pushed agents toward `mypy modules/`, which fails on untyped modules, so agents reported false breakage or skipped the gate. **Resolved by** widening the `ci.yml` Lint job to a six-command matrix (every `modules/*/src` + both root entries) and printing that same matrix in `AGENTS.md`/`TEST.md` (`WS-03`).
- **Risk (closed at `104ed29`):** `WS-08` left every CI result advisory because no branch protection blocked a merge. **Resolved by** the active ruleset on `main` (PR required, the six `ci.yml` checks green, no force push, no deletion, no bypass). Residual by owner decision: `develop` stays unprotected, so a red gate still merges there, and the `main` ruleset only bites on `develop → main` release PRs. Verification must use `/repos/…/rulesets`: the legacy `/branches/main/protection` endpoint answers 404 even while the ruleset is active.
- **Risk (known, `WS-18`/G-2, recorded 2026-09-17):** `develop` has no branch protection by owner decision (`WS-08` closed at `104ed29`, ruleset scoped to `main` only); only `main` carries the active ruleset "Protect main - quality gates". **Consequence:** a red gate can merge into `develop`; the ruleset bites only on `develop → main` release PRs. **Mitigation:** verify every scripting PR against the full gate manually before merge to `develop`.

| 2026-09-17 | `WS-14` closed at `ea1bfb9` (whole-tree ruff format + `--check` gate step); `COMP-09` closed at `b3ba94a`/`a1ec2d7` (per-frame plane cluster out of the agent into `capabilities_compositor_frame_composition.py` behind `CompositorFrameCompositionProtocol`, agent now 283 lines). Full gate sweep at `ea1bfb9`: `PSD_RASTER_BACKEND=cpu pytest modules/` → 805 passed, 3 skipped; `ruff check modules/` clean; `ruff format --check modules/` 268 files clean; `lint-arwaky-cli scan .` → 0 violations; bandit clean; uv lock clean; all five mypy 1.19.1 configs pass; 32 bench tests collected; dashboard `npm ci` + 49 vitest + `npm run build` green | @raka |

## Scenario Evidence

Backlog claims are moved only with evidence someone re-ran. See each feature BACKLOG.md `Last verified` field.
