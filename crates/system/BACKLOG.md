# BACKLOG — System (`psd-system`)

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES config: [lint_arwaky.config.yaml](../../lint_arwaky.config.yaml)
Last Updated: 2026-12-13

## Progress Overview

Ported `modules/system` into `crates/system` (`psd-system`, L2 composition root) with all 6 `ISystem*Protocol` subsystems, `ISystemAggregate`, `SystemContainer` deferred GPU/pipeline wiring, and AES103 test/bench coverage:

- **Deliberate deviation — 6th injected protocol (`ISystemLoggingProtocol`)**: In Python (`modules/system/src/agent_system_orchestrator.py`), `SystemOrchestrator` injected 5 protocols and called `logging.getLogger(LOGGER_NAME)` directly inside the agent (an AES405 sub-check 5 forbidden-I/O violation). In Rust, `SystemOrchestrator` (`agent_system_orchestrator.rs`) injects **6** `ISystem*Protocol` subsystems (`configuration`, `workspace`, `progress`, `evidence`, `pipeline`, and `logging` via `ISystemLoggingProtocol`) and routes all agent log calls through the injected logging port.
- **Known AES404 gap (documented)**: `utility_orphan_cleanup.rs` remains in-crate under `crates/system/src/` (same known deviation as `modules/system/src/utility_orphan_cleanup.py`) and imports taxonomy modules only (AES201 #5). Relocating feature-local utilities into `crates/shared` is deferred and tracked workspace-wide.

In Progress: None. Blocked: None.

## Backlog Status

### FR-SYSTEM-001: Configuration

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesSystemConfiguration` behind `ISystemConfigurationProtocol` with ordered discovery, `schema_version` check, locked output-spec rejection, and unknown key rejection. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SYSTEM-002: Evidence

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesSystemEvidence` behind `ISystemEvidenceProtocol` writing DEVOPS-11 JSONL records with best-effort degradation and `flush()`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SYSTEM-003: Logging

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesSystemLogging` behind `ISystemLoggingProtocol` on `tracing-appender` rotating file logs, and injected it as the 6th subsystem into `SystemOrchestrator`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SYSTEM-004: Pipeline

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesSystemPipeline` behind `ISystemPipelineProtocol` holding `CompositorAggregate` and `RendererAggregate` (contract + taxonomy imports only), plus lazy `DeferredPipeline` wiring in `SystemContainer`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SYSTEM-005: Progress

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesSystemProgress` behind `ISystemProgressProtocol` with monotonic tracking and terminal freeze on `Failed`/`Cancelled`. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

### FR-SYSTEM-006: Workspace

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Ported `CapabilitiesSystemWorkspace` behind `ISystemWorkspaceProtocol` and `utility_orphan_cleanup.rs` for input validation, run folder preparation, cleanup, and `.psdtimelapse` initialization. |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-13 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
