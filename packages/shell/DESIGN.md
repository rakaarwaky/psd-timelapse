# DESIGN — Shell Feature Unit

> Visual and interaction contract. Tokens, scales, and component anatomy.
> Audience: designers, surface engineers, TUI developers.
> Condition: [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) (workspace) + each feature
> [BACKLOG.md](BACKLOG.md).

## Design Overview

`shell/` is the application shell: it mounts the page (the `App` in `<corresponding module file>x` wires the shared state hook to the feature panels) and renders the status surface (`<corresponding module file>x`). It holds no render state of its own; everything it displays comes from the shared state hook, which mirrors the Python API.

## Design Requirements

- One composition root per feature unit; shell mounts the page and renders the status surface via `surface_shell_layout`.
- Shell holds no render state of its own; everything it displays comes from the shared state hook.
- Local API status display: connection badge, controller state, active-run summary.
- Offline banner when the Python API is unreachable.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
