# DESIGN — Studio Surface (`packages/studio`)

## Design Overview

The studio landing surface is a passive React surface (`surface_studio_landing_component.tsx`) under `packages/studio/src/`. It consumes the shared dark glassmorphism token layer from `packages/shared/common/styles.css` and imports nothing from architectural layers (AES406).

## Design Requirements

### DS-STUDIO-001: Passive landing surface

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| StudioLanding | Marketing landing page | `--pt-shell` | dark shell background |

### DS-STUDIO-002: Surface folder purity

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| surface files only | `packages/studio/src/` holds only `surface_*` files | AES703 | satisfied |

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Business goals, user stories, and scope         | [PRD.md] |
| Backlog      | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap      | Timeline, phasing, and dependencies             | [ROADMAP.md] |
| Architecture | System boundaries, tech stack, and infra        | [ARCHITECTURE.md](ARCHITECTURE.md) |
