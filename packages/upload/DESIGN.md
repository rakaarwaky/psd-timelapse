# DESIGN — Upload Surface

> Visual and interaction contract. Tokens, scales, and component anatomy.
> Audience: designers, surface engineers, TUI developers.
> Condition: [ROADMAP.md](../../ROADMAP.md) (workspace) + each feature
> [BACKLOG.md](BACKLOG.md).

## Design Overview

`upload/` surfaces the hosted PSD upload flow in the web client: drag-drop or file picker, type/size pre-validation, upload progress, and upload failure states. The browser never parses the PSD; upload is delegated to the hosted API. No code exists yet; this is a spec-only surface.

## Design Requirements

- PSD upload via drag-drop or file picker.
- Basic type/size pre-validation before upload when possible.
- Upload progress and upload failure states shown to the user.
- No job is created unless the API confirms the uploaded asset is valid.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
