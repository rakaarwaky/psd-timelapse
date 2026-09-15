# BACKLOG — Compositor

FRD: [FRD](FRD.md)
Tier: P0
State: ⬜ Open
Next action: Map the 10 FRD scenarios to named tests and re-run them as recorded evidence (COMP-01).
Last verified: `develop @ 62d1bf0`, 2026-09-15 — `pytest modules/compositor -q` → 180 passed

Real condition of `modules/compositor`. Nothing here is a requirement, and nothing in
the FRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P0 — scene assembly stage (canvas mapping, UI planes, design mockup, camera).

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| P0-CURSOR | — | interaction overlay cursor/brush tracking | P0 | ✅ Done | PR #44–47 merged to develop, CI green | — |
| P0-48 | — | drag cursor rides the projected design center | P0 | ✅ Done | Was an open conflicting PR whose gates failed 41× on develop; reconciled and merged as `cd0e397` after 433/433 green on the merge branch | — |
| — | — | Five capabilities behind one orchestrator (canvas mapping, interaction UI, Photoshop UI, design mockup, scene stream) | P0 | ✅ Done | 180 tests pass across 15 files, incl. `unit_compositor_canvas_mapping.py`, `unit_compositor_orchestrator.py`, `unit_compositor_frame_stream.py`, `regression_compositor_interaction_overlay_tracking.py` | — |
| — | — | Benchmarks | P0 | ✅ Done | 12 tests across 6 files in `benches/`; out of the pass/fail gate since `7950553` (`WS-07`), collected only via `-o "python_files=bench_*.py"` | — |
| COMP-01 | — | None of the 10 FRD scenarios carries individually recorded evidence | P0 | ⬜ Open | Several are plainly covered by named regression tests (overlay tracking, UI canvas scaling, frame stream ordering), but nobody has mapped scenario-to-test and re-run it as evidence. Visual qualities the scenarios name — "wipe rather than a flicker", "without jitter" — have no assertion at all and may stay unverifiable by test | — |

## FRD scenario coverage

[FRD § Test Scenarios](FRD.md) declares 10 scenarios, none self-checked at authoring time.
Module suite is green (180 functional tests); see COMP-01 for the mapping gap.
