# BACKLOG — Shared Contracts and Taxonomy

DATA: [DATA.md](DATA.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
Last Updated: 2026-12-13

## Progress Overview

DT-SHARED-001..DT-SHARED-005 ported from `modules/shared` (plus preemptive API utilities `utility_common_{auth,network,output_policy}.rs` per AES703) into `crates/shared` (L0). In Progress: None. Blocked: None.

## Backlog Status

### DT-SHARED-001: Pipeline state values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `PipelineStage`, `PipelineProgress`, `PsdToMp4Config`, `CommonDomainError`, `PipelineStateError`, and `PipelineCancelledError`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DT-SHARED-002: Common geometry and visual values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `Uuid`, `FilePath`, `Duration`, `FrameCount`, `FrameRate`, `Rect2D`, `Bounds`, `BlendMode`, and `Opacity`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DT-SHARED-003: Path and XDG values

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `PsdFilePathVO`, `ManifestPathVO`, `XDGPaths`, and `utility_common_filesystem`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### DT-SHARED-004: Logging and request context vocabulary

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `taxonomy_logging_constant` (no import-time global logger side effect) and `utility_common_request_context` (thread-local sync binding + RAII `RequestIdGuard` / `with_request_id`). |
| In Progress | None |
| Risk | Follow-up before PR 9 (`api` HTTP surface): add async task-local (`tokio::task_local!`) or `tracing::Span` propagation so request IDs do not leak or vanish across `.await` points on multi-threaded Tokio workers. |
| Updated | 2026-12-13 |

### DT-SHARED-005: Auth, network, and output policy vocabulary

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `utility_common_account` (PBKDF2+SHA-256), `utility_common_layer_name`, and preemptively relocated `utility_common_{auth,network,output_policy}` from `modules/api/src/` per AES703. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| DATA | Shared data vocabulary specification | [DATA.md](DATA.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
