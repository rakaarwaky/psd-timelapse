# BACKLOG — SaaS Web Client

PRD: [PRD](PRD.md)
Tier: P3
State: ❄️ Deferred
Next action: Nothing before the P2 sign-off; resolve CLIENT-01 when P3 work starts.
Last verified: `develop @ 62d1bf0`, 2026-09-15 — no tests exist for this package; the directory holds the PRD only

Real condition of `packages/client`. Nothing here is a requirement, and nothing in
the PRD describes what exists today. Status is verified, not self-reported — policy in
[../../BACKLOG.md](../../BACKLOG.md).

P3 — hosted SaaS web client over the API hosted profile.

| ID | Spec Ref | Work Item | Priority | State | Actual Condition | Depends On |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | Build anything | P3 | ❄️ Deferred | Nothing built. The directory holds [PRD.md](PRD.md) only — no `src/`, no `package.json`, no tests. That is the intended state for v1.0, not a gap | — |
| P3-SAAS | — | Hosted SaaS multi-user: accounts, tenancy, upload, queue, public API, billing states | P3 | ❄️ Deferred | PRD defers this to post-P2 and out of v1.0. Blocked upstream by [modules/api/BACKLOG.md](../../modules/api/BACKLOG.md) API-04, since the hosted profile it would talk to does not exist | API-04 |
| CLIENT-01 | — | PRD § 4 assumes `/api/v1/*` routes that the API FRD does not define | P3 | ⬜ Open | The PRD marks the shapes "recommended", so this is a spec-alignment task, not a defect. Resolve it when P3 starts, not before | — |

## Blocked by

Nothing in this package can start before the P2 dashboard sign-off completes
(the AC-001..AC-010 walkthrough, `P2-02` in
[packages/dashboard/BACKLOG.md](../dashboard/BACKLOG.md)). The v1.0 gate is the local
dashboard, not the hosted client.
