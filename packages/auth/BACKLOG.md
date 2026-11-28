# Feature Backlog: Web UI Auth

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
Last Updated: 2026-11-28

## Progress Overview

Done: bearer/CSRF session-backed auth surface (`LoginSurface`, `utility_auth_session`) wired into the root Web UI entry, with queue/studio/gallery gated behind a session token. Package tests green: `npx vitest run packages/auth/tests` (2026-11-28).
Blocked: None.

## Backlog Status

### DS-AUTH-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-AUTH-001 | DESIGN.md | Session-backed bearer token storage | P0 | Done | `setSessionToken` / `getSessionToken` / `clearSessionToken` / `hasSessionToken` over `sessionStorage` | @raka | None | 2026-11-28 |

### DS-AUTH-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-AUTH-002 | DESIGN.md | Login surface | P0 | Done | `LoginSurface` posts credentials to `POST /api/auth/login`, stores token, and routes gated pages on success | @raka | DS-AUTH-001 | 2026-11-28 |

### DS-AUTH-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-AUTH-003 | DESIGN.md | Route guard for gated pages | P0 | Done | Queue/Studio/Gallery redirect to Home (with LoginSurface) when no session token is present | @raka | DS-AUTH-001 | 2026-11-28 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
