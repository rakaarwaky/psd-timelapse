# FRD — shell Feature Unit

**Audience:** Engineers and QA implementing the web UI shell and status display.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`shell/` is the application shell: it mounts the page (the `App` in `<corresponding module file>x` wires the shared state hook to the feature panels) and renders the status surface (`<corresponding module file>x`). It holds no render state of its own; everything it displays comes from the shared state hook, which mirrors the Python API.

```text
<corresponding module file> (composition root)
            ↓
shell/App (surface_shell_layout)
            ├─ StatusBar (surface_shell_status_component)
            └─ feature panels (input, config, run, progress, errors, output)
```

Included:

- App shell layout mounting the feature panels.
- Local API status display: connection badge, controller state, active-run summary.
- Offline banner when the Python API is unreachable.

Out of scope:

- Business state (owned by the shared state hook).
- Feature panels (each lives in its own unit).

## Functional Requirements

### FR-SHELL-001: Shell + API status

**Description:** The shell shall show the connection status of the local Python API and the current controller state, plus the active-run summary.

It shall poll or request state from the API; it shall not assume the pipeline is active if the API is unreachable. It shall display a clear offline or disconnected state when the API cannot be reached. The status bar mirrors the controller state verbatim; it shows the active-run summary (run id, state, percentage) exactly as the API reports it; when the API is unreachable it shows an offline banner and disables the render controls until the API responds again.

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `DashboardOrchestrator` |
| Aggregate | `IDashboardAggregate` |
| Method | `execute` |
| Request | `DashboardRequestVO` |
| Response | `DashboardResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
