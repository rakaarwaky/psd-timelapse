# FRD — shell Feature Unit

**Status:** P2 local; built. App shell + local API status.

**Audience:** Engineers and QA implementing the web UI shell and status display.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)
- [modules/system/FRD.md](../../modules/system/FRD.md)

## 1. System Overview

`shell/` is the application shell: it mounts the page (the `App` in `surface_shell_layout.tsx` wires the shared state hook to the feature panels) and renders the status surface (`surface_shell_status_component.tsx`). It holds no render state of its own; everything it displays comes from the shared state hook, which mirrors the Python API.

```text
root_web_main_entry.ts (composition root)
            ↓
shell/App (surface_shell_layout)
            ├─ StatusBar (surface_shell_status_component)
            └─ feature panels (input, config, run, progress, errors, output)
```

### 2. Scope
Included:

- App shell layout mounting the feature panels.
- Local API status display: connection badge, controller state, active-run summary.
- Offline banner when the Python API is unreachable.

Out of scope:

- Business state (owned by the shared state hook).
- Feature panels (each lives in its own unit).

## 3. Functional Requirements

- **FR-S1 (shell + API status)**: The shell shall show the connection status of the local Python API and the current controller state, plus the active-run summary.
  - It shall poll or request state from the API; it shall not assume the pipeline is active if the API is unreachable.
  - It shall display a clear offline or disconnected state when the API cannot be reached.
  - **Display rules** (from the progress display contract): the status bar mirrors the controller state verbatim; it shows the active-run summary (run id, state, percentage) exactly as the API reports it; when the API is unreachable it shows an offline banner and disables the render controls until the API responds again.

## 4. API Contract References

- Health/state: `GET /api/health` — see [shared/FRD.md](../shared/FRD.md) § 4.1.

## 5. Non-functional Requirements

- Offline state is actionable: it names the unreachable base URL and states that render controls are disabled until recovery.
- Recovery is automatic (the existing poll re-adopts the restarted API without a page reload).
- No pipeline assumptions: the shell never infers a run is active when the API is unreachable.

### 6. Acceptance Criteria
- **LAC-008**: The UI works without JWT, accounts, or cloud storage (status display is loopback-only, no auth surface).
- The offline path is the LAC-008 half of FR-001: a disconnected API is shown, never guessed.

### 7. Testing Strategy
- Component tests render `App` against a mocked `fetch` router: connected → `API: CONNECTED`; unreachable → offline banner + disabled controls; restart → auto-recovery.
- Verbatim-mirroring check: the status bar text equals the API `state`/`stage` fields verbatim.

## 8. Assumptions & Constraints

- The API local profile answers `GET /api/health` with `{status, state}`.

## 9. Glossary

- **Active-run summary**: run id, state, and percentage for the run the API reports active.
- **Offline banner**: the status shown when no API response can be reached.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)
- [modules/system/FRD.md](../../modules/system/FRD.md)

## Integration Points

{...}

## Test Scenarios

{...}
