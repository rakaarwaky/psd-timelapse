# BACKLOG — Web UI studio

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)

Last Updated: 2026-11-24

## Progress Overview

State: Done — Studio landing surface scaffolding complete (FRD.md, DESIGN.md, BACKLOG.md). Shared `--pt-*` dark glassmorphism tokens added to `packages/shared/common/styles.css`. Studio surfaces stay passive (canvas, layer panel, landing). Package tests green: `npx vitest run --config root_config_vite_entry.ts studio` → 4 files, 69 passed (2026-11-25).

Studio landing surface scaffolding complete (FRD.md, DESIGN.md, BACKLOG.md). Shared `--pt-*` dark glassmorphism tokens added to `packages/shared/common/styles.css`. Studio surfaces stay passive (canvas, layer panel, landing).

PR-3: PSD wiring added to `packages/root_web_smart_container.ts` (`StudioContainer`). `StudioContainer` imports `createPsdAggregate`, `parsePsdFile`, and the PSD contract types. Client-side validate + parse runs on file pick (instant layers, no network). On RENDER, if `selectedFile` is set, it uploads via `client.execute({operation: "upload_file", file})` then `start_render` with the returned server path. Manual server-path `inspect_full` is preserved as a fallback for users who type a valid server path. New optional `psdAggregate?: IPsdAggregate` prop on `StudioContainer` for testability. 7 wiring tests in `packages/studio/tests/unit_studio_client_psd_wiring.test.tsx`.

## Backlog Status

No declared spec IDs for this surface layer (passive surface, no FRD).

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
