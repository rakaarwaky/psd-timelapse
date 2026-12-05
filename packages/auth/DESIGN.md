# DESIGN — Web UI Auth

## Design Overview

The auth surface is a passive React surface (`LoginSurface`) under `packages/auth`. It renders a username/password login form inside a themed glass modal dialog over the normal home page, submitting credentials via a caller-supplied callback with no network or storage owned by the surface itself (AES406 passive). Token storage lives in the shared auth session utility (`setSessionToken` / `getSessionToken` / `clearSessionToken` / `hasSessionToken` over `sessionStorage`). Queue, Studio, and Gallery routes are gated behind a stored bearer token; navigating to a gated route while logged out opens the login modal over Home, remembers the intended route, and restores it after login.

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
| LoginSurface | Username/password form, POSTs via callback | `pt-login-form`        | `LoginCredentials` props, `autoFocusUsername`, local form state |
| pt-login-backdrop | Modal overlay over the home page      | `.pt-login-backdrop`   | `role="dialog"`, `aria-modal="true"`, Escape and backdrop close, Tab focus trap |
| pt-login-card| Glass login card container with close button | `.pt-login-card`     | glass card layout (shared tokens), dedicated close button |
| pt-login-error| Inline server error alert with warning icon | `.pt-login-error`   | `role="alert"`, warning icon, dismiss button |
| pt-login-submit| Submit button, disabled while loading     | `.pt-login-submit`     | disabled when loading or empty     |

### DS-AUTH-003: Route guard for gated pages

| Variant        | Use case                                  | Token | Value                                                                 |
| -------------- | ----------------------------------------- | ----- | --------------------------------------------------------------------- |
| resolveRootComponent | Route resolution for Queue/Studio/Gallery | `#queue`, `#gallery`, `#studio` | opens login modal over Home, remembers requested route, restores it on login |
| HomeRoot       | Ungated home page with login modal trigger | `#home` / `/` | shows `LoginSurface` modal when opened via header Log in or gated route |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG | Feature backlog | [BACKLOG.md](BACKLOG.md) |
