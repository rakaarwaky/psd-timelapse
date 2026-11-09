# FRD — auth Feature Unit

**Audience:** Engineers and QA planning the hosted SaaS web client authentication.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## Feature Overview

`auth/` will hold authentication and session handling for the hosted profile: the user authenticates, a session/token is maintained for hosted API requests, and unauthorized/forbidden responses are handled gracefully. No code exists yet; this is a spec-only unit.

Included (P3, spec-only):

- Authentication and session establishment for hosted API calls.
- Graceful handling of `401`/`403`: re-authentication prompts and tenant/permission error states.

Out of scope:

- Any runtime detection of the deployment mode. The mode is chosen at build time via `VITE_DEPLOYMENT` (see [shared/FRD.md](../shared/FRD.md) § 5): a `local` bundle contains no auth or hosted code.
- Storing secrets or service credentials in browser-accessible storage.

## Functional Requirements

### FR-AUTH-001: Authentication and session

**Description:** The unit shall allow users to authenticate and maintain a session for hosted API calls.

#### Business Logic

- Attach authentication information to hosted API requests.
- Handle unauthorized and forbidden responses gracefully: unauthorized prompts re-authentication; forbidden shows a tenant/permission error.
- No secrets in browser storage.
- No runtime detection: the deployment mode is build-time via `VITE_DEPLOYMENT`.

#### Edge Cases

- Expired session token mid-request.
- Concurrent login attempts from multiple tabs.
- Network failure during authentication flow.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Description | The unit shall allow users to authenticate and maintain a session for hosted API calls. |
| Business Rules | Attach authentication information to hosted API requests. Handle unauthorized and forbidden responses gracefully: unauthorized prompts re-authentication; forbidden shows a tenant/permission error. No secrets in browser storage. No runtime detection: the deployment mode is build-time via `VITE_DEPLOYMENT`. |
| Edge Cases | Expired session token mid-request. Concurrent login attempts from multiple tabs. Network failure during authentication flow. |
| Capability | Authentication and session management for hosted API calls. |
| Protocol | `IDashboardApiProtocol` |
| Method | `execute` |
| Input | `AuthRequestVO` — credentials and tenant scope |
| Output | `AuthResponseVO` — session token and expiry |
| Error | `401` unauthorized or `403` forbidden |
| Event | session established |
| Test | Authentication flow validates credentials, issues session token on valid credentials, shows `401` on invalid credentials, and prompts re-authentication on session expiry. |
| Metric | Auth latency < 500ms |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `AuthOrchestrator` |
| Aggregate | `IAuthAggregate` |
| Method | `execute` |
| Request | `AuthRequestVO` |
| Response | `AuthResponseVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md] |
| Backlog | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md] |
| Architecture | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| FRD | Feature specification and contract | [FRD.md](FRD.md) |
