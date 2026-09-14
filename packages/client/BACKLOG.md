# BACKLOG — SaaS Web Client

Real condition of `packages/client`. Specification: [PRD](PRD.md). Nothing here is a
requirement, and nothing in the PRD describes what exists today.
Status is verified, not self-reported — policy in [../../BACKLOG.md](../../BACKLOG.md).

**Tier:** P3 — hosted SaaS web client over the API hosted profile.

## Built

Nothing. The directory holds [PRD.md](PRD.md) only — no `src/`, no `package.json`, no
tests. That is the intended state for v1.0, not a gap.

## Open

| ID | Item | Status | Notes |
| --- | --- | --- | --- |
| P3-SAAS | Hosted SaaS multi-user: accounts, tenancy, upload, queue, public API, billing states | ❄️ Deferred | PRD defers this to post-P2 and out of v1.0. Blocked upstream by [modules/api/BACKLOG.md](../../modules/api/BACKLOG.md) API-04, since the hosted profile it would talk to does not exist |
| CLIENT-01 | PRD § 4 assumes `/api/v1/*` routes that the API FRD does not define | ⬜ Open | The PRD marks the shapes "recommended", so this is a spec-alignment task, not a defect. Resolve it when P3 starts, not before |

## Blocked by

Nothing in this package can start while P2 is unverified. The v1.0 gate is the local
dashboard, not the hosted client.
