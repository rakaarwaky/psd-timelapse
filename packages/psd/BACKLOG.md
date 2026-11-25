# Feature Backlog: PSD Capabilities

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
State: Done
Last Updated: 2026-11-21

## Progress Overview

Done: `FR-PSD-001` through `FR-PSD-004` — validate + parse capability (extension + magic bytes + size + section walk; parse operation on the aggregate), rearrange, visibility, remove layer capabilities implemented and unit-tested; aggregate orchestrator + root container wired (AES503/AES505 orphan compliance); test files + 1 bench added with a coverage gate (≥80%). StudioContainer integration (PR-3): `createPsdAggregate` wired into `root_web_smart_container.ts`, client-side validate + parse on file pick (instant layers, no network), upload-on-render when `selectedFile` set, manual server-path inspect preserved as fallback. 7 StudioContainer wiring tests added (`unit_studio_client_psd_wiring.test.tsx`).
Blocked: none.
Next Action: Stack assembly into execute-plan/8bb62ead-final.

## Backlog Status

### FR-PSD-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| FR-PSD-001 | FRD.md | PSD Document Validation | P1 | Done | Implemented and unit-tested | @raka | shared/src/psd contracts | 2026-11-26 |

### FR-PSD-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| FR-PSD-002 | FRD.md | Layer Rearrange / Sort | P1 | Done | Implemented and unit-tested | @raka | shared/src/psd contracts | 2026-11-26 |

### FR-PSD-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| FR-PSD-003 | FRD.md | Layer Visibility Toggle | P1 | Done | Implemented and unit-tested | @raka | shared/src/psd contracts | 2026-11-26 |

### FR-PSD-004

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| FR-PSD-004 | FRD.md | Layer Remove | P1 | Done | Implemented and unit-tested | @raka | shared/src/psd contracts | 2026-11-26 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
