# Feature Backlog: Web UI Auth

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
Last Updated: 2026-12-06

## Progress Overview

Done: bearer/CSRF session-backed auth surface (`LoginSurface`, `utility_auth_session`) wired into the root Web UI entry as a themed glass modal dialog over Home (with close button, autofocus, Tab focus trap, Escape/backdrop close, and inline error alert with warning icon), with queue/studio/gallery gated behind a session token and intended-route restoration on login. Package and route-guard tests green.
Blocked: None.

## Backlog Status

### DS-AUTH-001

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-AUTH-001 | DESIGN.md | Session-backed bearer token storage | P0 | Done | `setSessionToken` / `getSessionToken` / `clearSessionToken` / `hasSessionToken` over `sessionStorage` | @raka | None | 2026-11-28 |

### DS-AUTH-002

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-AUTH-002 | DESIGN.md | Login surface | P0 | Done | `LoginSurface` renders inside a themed glass modal over Home (`autoFocusUsername`, Tab focus trap, close button, inline error alert), posts credentials to `POST /auth/login`, and stores token on success | @raka | DS-AUTH-001 | 2026-12-06 |

### DS-AUTH-003

| ID | FRD Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|---------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-AUTH-003 | DESIGN.md | Route guard for gated pages | P0 | Done | Gated routes (`#queue`, `#studio`, `#gallery`) open the login modal over Home, remember the requested route, and restore it after login | @raka | DS-AUTH-001 | 2026-12-06 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| DESIGN | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
