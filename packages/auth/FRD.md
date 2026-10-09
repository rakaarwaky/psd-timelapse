# FRD — auth Feature Unit

**Status:** P3 hosted; spec-only, unbuilt (no `src/`). Authentication and session for the hosted profile.

**Audience:** Engineers and QA planning the hosted SaaS web client authentication.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [tenant/FRD.md](../tenant/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`auth/` will hold authentication and session handling for the hosted profile: the user authenticates, a session/token is maintained for hosted API requests, and unauthorized/forbidden responses are handled gracefully. No code exists yet; this is a spec-only unit.

### 2. Scope
Included (P3, spec-only):

- Authentication and session establishment for hosted API calls.
- Graceful handling of `401`/`403`: re-authentication prompts and tenant/permission error states.

Out of scope:

- Any runtime detection of the deployment mode. The mode is chosen at build time via `VITE_DEPLOYMENT` (see [shared/FRD.md](../shared/FRD.md) § 5): a `local` bundle contains no auth or hosted code.
- Storing secrets or service credentials in browser-accessible storage.

## 3. Functional Requirements

- **FR-001 (client)**: The unit shall allow users to authenticate and maintain a session for API calls.
  - Attach authentication information to hosted API requests.
  - Handle unauthorized and forbidden responses gracefully: unauthorized prompts re-authentication; forbidden shows a tenant/permission error.
  - No secrets in browser storage.
  - No runtime detection: the deployment mode is build-time via `VITE_DEPLOYMENT`.

## 4. API Contract References

- Session/user: `GET /api/me` — see [shared/FRD.md](../shared/FRD.md) § 4.2 (hosted table, no version segment).

## 5. Non-functional Requirements

- Security: no sensitive backend secrets stored; token/session data handled securely.
- Graceful degradation on expired sessions, refresh failure, and cross-device logout.

### 6. Acceptance Criteria
- **HAC-001**: Hosted user can authenticate and access the tenant workspace.

### 7. Testing Strategy
- Unit/component tests for auth states and 401/403 handling (to be written when the unit is built).
- Contract tests against a mocked hosted API verifying auth headers and tenant-scoped responses.

## 8. Assumptions & Constraints

- The Python API hosted profile exists and implements authentication (`API-04` in modules/api), which is unbuilt.

## 9. Glossary

- **Session**: the authenticated context used for hosted API requests.
- **Hosted profile**: Python API deployment mode for SaaS usage.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [tenant/FRD.md](../tenant/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## Integration Points

{...}

## Test Scenarios

{...}
