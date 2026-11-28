# DESIGN — Web UI Auth

## Design Overview

The auth surface is a passive React surface (`surface_login_component.tsx`) under `packages/auth/src/`. It renders a username/password login form (`LoginSurface`) that POSTs credentials via a caller-supplied callback — no network or storage is owned by the surface itself (AES406 passive). Token storage lives in `utility_auth_session.ts` (`setSessionToken` / `getSessionToken` / `clearSessionToken` / `hasSessionToken` over `sessionStorage`). Queue, Studio, and Gallery routes are gated behind a stored bearer token; a logged-out user lands on Home, which shows `LoginSurface`.

## Design Requirements

### DS-AUTH-001: Session-backed bearer token storage

Canonical storage scheme: `sessionStorage` key `pt_auth_token`. `hasSessionToken` returns true when a token is stored; `setSessionToken` persists it; `clearSessionToken` removes it (logout). Passive utility — no React, no network (AES406).

| Variant        | Use case                                 | Token                          | Value                            |
| -------------- | ---------------------------------------- | ------------------------------ | -------------------------------- |
| setSessionToken| Persist bearer token after successful login | `setSessionToken(token: string)` | writes `pt_auth_token` key      |
| getSessionToken| Read stored bearer token                 | `getSessionToken(): string | null`| reads `pt_auth_token` key        |
| clearSessionToken| Remove bearer token (logout)            | `clearSessionToken(): void`    | deletes `pt_auth_token` key      |
| hasSessionToken| Gate gated routes on logged-in state     | `hasSessionToken(): boolean`   | true when a token is stored      |

### DS-AUTH-002: Login surface

| Variant      | Use case                                   | Token                  | Value                              |
| ------------ | ------------------------------------------ | ---------------------- | ---------------------------------- |
| LoginSurface | Username/password form, POSTs via callback | `pt-login-form`        | `LoginCredentials` props + local form state |
| pt-login-card| Login card container                       | `.pt-login-card`       | glass card layout (shared tokens)  |
| pt-login-error| Server error display with dismiss button   | `.pt-login-error`      | `role="alert"`, dismiss × button   |
| pt-login-submit| Submit button, disabled while loading     | `.pt-login-submit`     | disabled when loading or empty     |

### DS-AUTH-003: Route guard for gated pages

| Variant        | Use case                                  | Token | Value                                                                 |
| -------------- | ----------------------------------------- | ----- | --------------------------------------------------------------------- |
| resolveRootComponent | Route resolution for Queue/Studio/Gallery | `/queue`, `/gallery`, `/studio` | redirect to Home (with `LoginSurface`) when no session token |
| HomeRoot       | Ungated home page showing login prompt    | `/`   | shows `LoginSurface` when login requested and not logged in           |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG | Feature backlog | [BACKLOG.md](BACKLOG.md) |
