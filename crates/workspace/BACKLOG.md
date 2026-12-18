# BACKLOG — Workspace

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-18

## Progress Overview

Ported the Workspace feature crate (`psd-workspace`) from the Python tree into `crates/workspace` (L1 composition root). The crate wires three capabilities: `.psd` gitignore enforcement, XDG data symlink creation, and default workspace root resolution.

- **`root_workspace_container.rs`**: added in `crates/workspace/src/root_workspace_container.rs` (matching the pattern of `root_animator_container.rs`) to satisfy the live `lint-arwaky-cli` AES702 check on the feature crate.
- **`FRD.md` / `BACKLOG.md`**: added to `crates/workspace` with FR ids `FR-WORKSPACE-001..003`.

In Progress: None. Blocked: None.

## Backlog Status

### FR-WORKSPACE-001: Ensure `.psd` is listed in `.gitignore`

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesWorkspaceGitignore` implements `IWorkspaceGitignoreProtocol`; `.gitignore` is created or `.psd` appended, idempotent. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-18 |

### FR-WORKSPACE-002: Symlink XDG data directory into workspace

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesWorkspacePsd` implements `IWorkspacePsdProtocol`; symlink `.psd` to XDG data dir created when absent, idempotent. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-18 |

### FR-WORKSPACE-003: Resolve default workspace root

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `CapabilitiesWorkspaceRoot` implements `IWorkspaceRootProtocol`; default root is the current working directory, falling back to `"."`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-18 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |