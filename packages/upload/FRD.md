# FRD — upload Feature Unit

**Audience:** Engineers and QA planning PSD upload in the hosted SaaS web client.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`upload/` will let hosted users upload one PSD per job submission flow via drag-drop or a file picker. The upload is delegated to the hosted API; the browser never parses the PSD. No code exists yet; this is a spec-only unit. The hosted upload flow lives here, not in the [input/](../input/FRD.md) unit (which is the local filesystem-path flow).

Included (P3, spec-only):

- PSD upload via drag-drop or file picker.
- Basic type/size pre-validation before upload.
- Upload progress and upload failure states.

Out of scope:

- PSD parsing or pipeline logic in the browser.
- Creating a job from an unconfirmed upload.

## Functional Requirements

### FR-UPLOAD-003: PSD upload

**Description:** The unit shall allow users to upload one PSD file per job submission flow.

#### Business Logic
- Validate basic file type and size before upload when possible.
- Delegate the upload to `POST /api/uploads`; show upload progress and failure states.
- No job is created unless the API confirms the uploaded asset is valid.
- Edge cases: unsupported extension, file too large, network interruption, duplicate upload attempts.

#### Edge Cases
- Unsupported file extension selected.
- File too large for the configured limit.
- Network interruption during upload.
- Duplicate upload attempts detected.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| **Input** | `UploadRequestVO` — PSD file and target path |
| **Output** | `UploadResponseVO` — uploaded asset reference |
| **Protocol** | `IDashboardApiProtocol` |
| **Method** | `execute` |
| **Event** | upload completed |
| **Error** | validation error or network failure |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| valid PSD file | user drags and drops | upload progresses and completes |
| unsupported extension | user selects file | validation error shown |
| file too large | user selects file | validation error shown |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Upload latency | depends on file size |

## Public Interface

| Interface | Role |
|-----------|------|
| `IUploadAggregate` | Upload orchestration facade with a single `execute()` entry point |

| Value Object | Role |
|--------------|------|
| `UploadRequestVO` | Upload request (file, target path) |
| `UploadResponseVO` | Upload result (uploaded asset reference) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
