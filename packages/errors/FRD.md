# FRD — errors Feature Unit

**Status:** P2 local; built. Last structured error panel. Hosted error states are spec-only (P3).

**Audience:** Engineers and QA implementing error display in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`errors/` (`surface_error_panel_component.tsx`) surfaces the last structured error returned by any API call: code, message, and stage. It is a presentation surface; the unit decides nothing about the pipeline.

## 3. Functional Requirements

- **FR-006**: The unit shall display errors and available run diagnostics from the Python API.
  - The last structured error from any API call is shown: the machine `code` is primary and the human `message` sits beside it (with `stage` when present).
  - Unknown codes are rendered raw; nothing renders blank.
  - A terminal run error is surfaced in the panel.
  - The panel is dismissible.
  - The unit shall not conceal controller or pipeline errors.
- **Hosted half (spec-only, P3, unbuilt)**: quota, upload, and entitlement error states from the API (client FR-010). The hosted client shows actionable messages for common hosted failures without becoming the source of truth for billing/quota rules. See [shared/FRD.md](../shared/FRD.md) § 4.2 and HAC-009.

## 4. API Contract References
### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |
### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## 5. Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## 8. Assumptions & Constraints

- The API returns structured error envelopes; the panel renders, not interprets.

## 9. Glossary

- **Error envelope**: `{error: {code, message, stage}}`.
- **Raw code**: an unknown error code rendered verbatim rather than mapped.

## 2. Scope

Included:

- The last structured error from any API call, with the machine code primary and the message beside it.
- Unknown codes rendered raw (never blank).
- A terminal run error is surfaced from the run result.
- A dismiss control.

Out of scope / spec-only (hosted, P3, unbuilt):

- Hosted quota/entitlement/tenant error states (client FR-010). Marked "hosted, P3, unbuilt".

## 6. Acceptance Criteria

- **LAC-006**: Errors display actionable messages with API error codes.
- **HAC-009**: hosted quota/upload/permission errors with actionable messages — spec-only, P3, unbuilt.

## 7. Testing Strategy

- Component tests: code + message + stage rendering; unknown codes render raw; malformed envelopes stay non-blank; terminal run error surfaced; dismissible.
