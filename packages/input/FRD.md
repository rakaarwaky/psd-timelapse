# FRD — input Feature Unit

**Status:** P2 local; built. Select/inspect one local PSD. Hosted upload is spec-only in the upload/ unit.

**Audience:** Engineers and QA implementing PSD input selection and inspection in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [upload/FRD.md](../upload/FRD.md) — the hosted-side counterpart
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [upload/FRD.md](../upload/FRD.md) — the hosted-side counterpart
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`input/` (`surface_input_psd_component.tsx`) lets an admin select one local PSD by filesystem path and inspect it before a render. Inspection is delegated to the Python API; the browser never parses a PSD.

#### 2. Scope
Included:

- A local PSD path field + **Inspect** action posting `POST /api/inspect`.
- The layer summary returned by the API, rendered verbatim.
- Gating: a render may not start from an uninspected or invalid input.

Out of scope:

- Browser upload of a PSD — that is the hosted-only flow and lives in the [upload/ unit](../upload/FRD.md), not here.
- PSD validation logic (owned by the API/pipeline).

## 3. Functional Requirements

- **FR-002**: The unit shall allow the admin to select one local PSD and inspect it before rendering.
  - Input: a local PSD filesystem path (the primary P2 local flow; browser upload is hosted-only, P3).
  - Output: the API's inspection result — layer summary, or a validation error.
  - Business rules:
    - Delegate inspection to `POST /api/inspect`; do not parse PSD files in the browser.
    - Do not start a render from an invalid or uninspected input.
    - Inspection errors are shown as actionable validation messages (code + message + stage).
  - Edge cases: unsupported extension, missing file, corrupt PSD.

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

- The API validates the PSD; the unit renders the verdict and nothing else.

## 9. Glossary

- **Inspection result**: the API's verdict on one local PSD, including its layer summary.
