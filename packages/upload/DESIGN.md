# DESIGN — Upload Surface

> Visual and interaction contract. Tokens, scales, and component anatomy.
> Audience: designers, surface engineers, TUI developers.
> Condition: [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) (workspace) + each feature
> [BACKLOG.md](BACKLOG.md).

## Design Overview

`upload/` surfaces the hosted PSD upload flow in the web client: drag-drop or file picker, type/size pre-validation, upload progress, and upload failure states. The browser never parses the PSD; upload is delegated to the hosted API. No code exists yet; this is a spec-only surface.

## Design Requirements

### DS-UPLOAD-001: Drag-Drop Zone and File Picker

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Drag zone | User drops a `.psd` file onto the page | `upload.dropZone.border` | `2px dashed color.primary` |
| Drag zone active | File is being dragged over the zone | `upload.dropZone.active` | `background: color.primary.10` |
| File picker | User clicks to open the OS file dialog | `upload.filePicker.accept` | `.psd` |

### DS-UPLOAD-002: Type and Size Pre-Validation

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Type check | Reject non-PSD files before upload | `upload.validation.type` | `.psd` only |
| Size check | Reject oversized files before upload | `upload.validation.maxSize` | `500MB` |
| Invalid file message | Shown when pre-validation fails | `upload.validation.error` | `color.error` |

### DS-UPLOAD-003: Upload Progress and Failure States

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Progress bar | Shows upload completion percentage | `upload.progress` | `0%–100%` |
| Failure banner | Shown when the upload fails | `upload.failure` | `color.error` text |
| Retry action | User retries after a failure | `upload.retry` | `color.primary` button |

### DS-UPLOAD-004: API-Confirmed Job Creation

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Job created | Only after API confirms valid asset | `upload.jobCreated` | `API-04` confirmed |
| No job | Uploaded asset rejected by API | `upload.jobBlocked` | `color.error` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [root_psd_timelapse_entry.md](../../root_psd_timelapse_entry.md) |
| ROADMAP | Timeline, phasing, and dependencies | [root_psd_timelapse_container.md](../../root_psd_timelapse_container.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
