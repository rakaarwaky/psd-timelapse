# FRD — Workspace

**Architecture:** this crate follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

The Workspace crate (`psd-workspace`, L1 composition root) prepares the isolated runtime environment for the PSD Timelapse pipeline. It wires three capabilities: ensuring `.psd` files are ignored by git, creating a symlink from the XDG data directory into the workspace root, and resolving the default workspace root path. The crate exposes a single orchestrator agent that executes one verb per invocation.

The workspace crate is the pipeline's environment preparation stage. It is invoked before any PSD processing to ensure the working directory is correctly configured for deterministic output paths and clean version control state.

```text
WorkspaceRequestVO → WorkspaceOrchestrator::execute()
                  → gitignore / psd / root → WorkspaceResponseVO
```

## Functional Requirements

### FR-WORKSPACE-001: Ensure PSD inputs and the `.psd` data link are ignored

**Description:** The crate shall ensure the workspace root contains a `.gitignore` file with `.psd` (the XDG data symlink) and `*.psd` (PSD inputs, PR-PSD-003) entries, creating the file or appending missing entries as needed.

#### Business Logic

- If `.gitignore` does not exist at the workspace root, create it with the `.psd` and `*.psd` entries.
- If `.gitignore` exists but lacks either entry, append the missing one(s) with a trailing newline.
- If the entry is already present, leave the file unchanged.
- The operation must be idempotent: repeated invocations produce the same result.

#### Edge Cases

- Workspace root is not a valid directory (propagate I/O error via `WorkspaceDomainError`).
- `.gitignore` exists but is not readable (propagate I/O error).
- `.gitignore` exists but is not writable (propagate I/O error).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IWorkspaceGitignoreProtocol` |
| Method | `ensure_psd_gitignored` |
| Input | Workspace root directory path. |
| Output | Path to the `.gitignore` file that was ensured. |
| Error | Return `WorkspaceDomainError` with descriptive message on I/O failure. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-WORKSPACE-001 | Ensure gitignore in empty workspace | `.gitignore` created with `.psd` and `*.psd` entries |
| FR-WORKSPACE-001 | Ensure gitignore when both entries present | File unchanged, `changed = false` returned |
| FR-WORKSPACE-001 | Ensure gitignore when file exists without entry | Missing entry appended, path returned |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Idempotency | 100% — repeated calls leave file identical |

### FR-WORKSPACE-002: Symlink XDG data directory into workspace

**Description:** The crate shall create a symbolic link named `.psd` in the workspace root that points to the XDG data directory for the application.

#### Business Logic

- The XDG data directory is resolved via `psd_shared::taxonomy_xdg_paths_vo::XDGPaths::data_dir()`.
- If the symlink `.psd` already exists (as a file or symlink) at the workspace root, return its path unchanged.
- If the symlink does not exist, create it pointing to the XDG data directory.
- The operation must be idempotent: repeated invocations produce the same result.

#### Edge Cases

- Workspace root is not a valid directory (propagate I/O error via `WorkspaceDomainError`).
- XDG data directory does not exist (created by `link_xdg_data` before the symlink is written; `XDGPaths::data_dir()` itself stays resolution-only).
- Symlink creation fails due to permissions or filesystem limitations (propagate I/O error).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IWorkspacePsdProtocol` |
| Method | `link_xdg_data` |
| Input | Workspace root directory path. |
| Output | Path to the created (or already-present) symlink. |
| Error | Return `WorkspaceDomainError` with descriptive message on I/O failure. |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-WORKSPACE-002 | Link XDG data in empty workspace | Symlink `.psd` created pointing to XDG data directory |
| FR-WORKSPACE-002 | Link XDG data when symlink already exists | Existing symlink path returned, no change |
| FR-WORKSPACE-002 | Link XDG data when `.psd` is a regular file | Existing file path returned, no change |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Idempotency | 100% — repeated calls leave symlink identical |

### FR-WORKSPACE-003: Resolve default workspace root

**Description:** The crate shall resolve the default workspace root path when the request does not carry an explicit one.

#### Business Logic

- The default workspace root is the current working directory of the process.
- If the current working directory cannot be determined, fall back to `"."` (current directory).

#### Edge Cases

- Process has no current working directory (rare, fallback to `"."`).

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IWorkspaceRootProtocol` |
| Method | `resolve_default_root` |
| Input | None. |
| Output | `FilePath` containing the default workspace root. |
| Error | None (fallback is built in). |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-WORKSPACE-003 | Resolve default root in normal context | Returns current working directory as `FilePath` |
| FR-WORKSPACE-003 | Resolve default root when cwd unavailable | Returns `"."` as `FilePath` |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Correctness | Returns a valid `FilePath` in all cases |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `WorkspaceOrchestrator` |
| Aggregate | `IWorkspaceAggregate` |
| Method | `execute` |
| Request | `WorkspaceRequestVO` with `operation` (`Gitignore` / `Psd`) and optional `workspace_root` |
| Response | `WorkspaceResponseVO` with `operation`, optional `path`, and `changed` flag |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |