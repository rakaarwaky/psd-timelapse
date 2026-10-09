# FRD — upload Feature Unit

**Status:** P3 hosted; spec-only, unbuilt (no `src/`). PSD upload for the hosted profile.

**Audience:** Engineers and QA planning PSD upload in the hosted SaaS web client.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [input/FRD.md](../input/FRD.md) — the local counterpart
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`upload/` will let hosted users upload one PSD per job submission flow via drag-drop or a file picker. The upload is delegated to the hosted API; the browser never parses the PSD. No code exists yet; this is a spec-only unit. The hosted upload flow lives here, not in the [input/](../input/FRD.md) unit (which is the local filesystem-path flow).

### 2. Scope
Included (P3, spec-only):

- PSD upload via drag-drop or file picker.
- Basic type/size pre-validation before upload.
- Upload progress and upload failure states.

Out of scope:

- PSD parsing or pipeline logic in the browser.
- Creating a job from an unconfirmed upload.

## 3. Functional Requirements

- **FR-003 (client)**: The unit shall allow users to upload one PSD file per job submission flow.
  - Validate basic file type and size before upload when possible.
  - Delegate the upload to `POST /api/uploads`; show upload progress and failure states.
  - No job is created unless the API confirms the uploaded asset is valid.
  - Edge cases: unsupported extension, file too large, network interruption, duplicate upload attempts.
  - Upload errors are actionable.

## 4. API Contract References

- Upload PSD: `POST /api/uploads` → uploaded asset identifier — see [shared/FRD.md](../shared/FRD.md) § 4.2 (hosted table, no version segment).

## 5. Non-functional Requirements

- Uploads, lists, and polling stay responsive for typical SaaS usage.
- No job submission on an unconfirmed or failed upload.

### 6. Acceptance Criteria
- **HAC-002**: The user can upload a PSD through the client.

### 7. Testing Strategy
- Unit/component tests for the upload flow, progress, and failure states (to be written when the unit is built).
- Contract tests verify the upload request payload and the API's asset-validity confirmation.

## 8. Assumptions & Constraints

- The hosted profile provides an upload route (`API-03`/`API-04` in modules/api), which is unbuilt.

## 9. Glossary

- **Uploaded asset**: a server-side reference to a user-uploaded PSD file.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [input/FRD.md](../input/FRD.md) — the local counterpart
- [modules/api/FRD.md](../../modules/api/FRD.md)

## Integration Points

{...}

## Test Scenarios

{...}
