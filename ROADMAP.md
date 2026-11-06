# PSD Timelapse — Roadmap

## Milestones

| Milestone | Scope | Status | Target |
|-----------|-------|--------|--------|
| P0 | Core PSD-to-MP4 pipeline (Scripting → Animator → Compositor → Renderer) | Done | Q3 2026 |
| P1 | Web UI feature units (shell, shared, input, config, run, progress, errors, output) | Done | Q3 2026 |
| P2 | Hosted profile (SaaS upload, tenancy, queue) | Planned | Q4 2026 |
| P3 | Deferred features (upload workflow, hosting) | Planned | Q1 2027 |

## Phasing

- P0: Local CLI render pipeline, one `.psd` per process, H.264 MP4 output at 1080x1920, 30fps, CRF 18.
- P1: Web UI layer, shared state hook, HTTP client, all feature units under `packages/`.
- P2: Hosted API profile, upload route, hosted UI surface.
- P3: Deferred features carried in BACKLOG files under `packages/`.
