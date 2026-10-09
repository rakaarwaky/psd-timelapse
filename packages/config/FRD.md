# FRD — config Feature Unit

**Status:** P2 local; built. Read-only view of local output config defaults.

**Audience:** Engineers and QA implementing the output configuration display in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)
- [modules/compositor/FRD.md](../../modules/compositor/FRD.md)

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)
- [modules/compositor/FRD.md](../../modules/compositor/FRD.md)

## 1. System Overview

`config/` (`surface_config_output_component.tsx`) shows the local output configuration the API serves as read-only defaults. The UI does not author or override these values in P2.

#### 2. Scope
Included:

- A read-only panel listing the defaults from `GET /api/config`: `1080×1920`, `30 FPS`, H.264, CRF `18`, `veryfast` preset, `yuv420p` pixel format.

Out of scope:

- Editing or overriding output options (values are locked in P2).
- Hosted quota/entitlement configuration (P3, spec-only).

## 3. Functional Requirements

- **FR-003**: The unit shall expose the basic output configuration supported by the local API as a read-only view.
  - Use the API-provided defaults when available.
  - The default output contract aligns with the PRD and Compositor/Renderer defaults: `1080×1920`, `30 FPS`, H.264, CRF `18`, `veryfast`, `yuv420p`.
  - Values are locked in P2: the panel displays them, it does not offer overrides.
  - A config-endpoint failure must not block an otherwise valid render: the panel degrades to an empty/unavailable state and Start remains usable.

## 4. API Contract References
### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |
### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| {...} | {...} | {...} | {...} |

## 5. Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## Test Scenarios

{
- {...}

## 8. Assumptions & Constraints

- The API serves `GET /api/config`; the UI treats the response as authoritative and read-only.

## 9. Glossary

- **Config defaults**: the output parameters (`1080×1920 / 30 FPS / h264 / CRF 18 / veryfast / yuv420p`) the API reports for local renders.
