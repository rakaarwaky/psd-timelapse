# FRD — upload Feature Unit

**Audience:** Engineers and QA planning PSD upload in the hosted SaaS web client.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## References

- [ARCHITECTURE.md](../../ARCHITECTURE.md)
- [RULES_AES.md](../../.agents/rules/RULES_AES.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)
- [PRD.md](../../PRD.md)
- [ROADMAP.md](../../ROADMAP.md)
- [shared/FRD.md](../shared/FRD.md)

## System Overview

`upload/` will let hosted users upload one PSD per job submission flow via drag-drop or a file picker. The upload is delegated to the hosted API; the browser never parses the PSD. No code exists yet; this is a spec-only unit. The hosted upload flow lives here, not in the [input/](../input/FRD.md) unit (which is the local filesystem-path flow).

Included (P3, spec-only):

- PSD upload via drag-drop or file picker.
- Basic type/size pre-validation before upload.
- Upload progress and upload failure states.

Out of scope:

- PSD parsing or pipeline logic in the browser.
- Creating a job from an unconfirmed upload.

## Functional Requirements

### FR-003: PSD upload

**Description:** The unit shall allow users to upload one PSD file per job submission flow.

Validate basic file type and size before upload when possible. Delegate the upload to `POST /api/uploads`; show upload progress and failure states. No job is created unless the API confirms the uploaded asset is valid. Edge cases: unsupported extension, file too large, network interruption, duplicate upload attempts. Upload errors are actionable.

## API Contract

| Agent | Aggregate | Method | Request | Response |
|-------|-----------|--------|---------|----------|
| `UploadOrchestrator` | `IUploadAggregate` | `upload` | `UploadRequestVO` | `UploadResponseVO` |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| modules/api `POST /api/uploads` | outbound | PSD upload delegation | network failure, invalid extension, file too large |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| Pre-validation | type + size before upload | client-side check |
| Upload progress | reported to UI | progress events |

## Assumptions & Constraints

- Upload delegates to hosted API; no browser-side PSD parsing.
- Job creation only after API confirms uploaded asset validity.

## Glossary

- **UploadRequestVO**: Request value object for PSD upload.
- **UploadResponseVO**: Response value object for upload result.
