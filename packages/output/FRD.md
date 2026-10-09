# FRD — output Feature Unit

**Status:** P2 local; built. Download gate on `output/meta`. Hosted tenant-scoped output is spec-only (P3).

**Audience:** Engineers and QA implementing MP4 output retrieval in the web UI.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this unit follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md); [RULES_AES.md](../../.agents/rules/RULES_AES.md) lists the checks CI enforces with `lint-arwaky-cli`.

## 10. References

- [shared/FRD.md](../shared/FRD.md)
- [modules/api/FRD.md](../../modules/api/FRD.md)

## 1. System Overview

`output/` (`surface_output_download_component.tsx`) exposes the generated MP4 after a run completes. The download link is gated on the API's `output/meta` response; the unit never invents a link.

## 3. Functional Requirements

- **FR-008**: After completion, the unit shall expose the generated MP4 output.
  - The download link appears only when `output/meta` reports `available: true`.
  - No download link is fabricated for a failed or cancelled run; a terminal non-completed run shows an output-unavailable message.
  - The output remains local in P2: the panel shows the local path alongside the link.
- **Hosted half (spec-only, P3, unbuilt)**: retrieve completed output through tenant-scoped endpoints; output is available only for completed jobs and never exposes another tenant's output. See HAC-007.

## 4. API Contract References
### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |
### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| {...} | {...} | {...} | {...} | {...} | {...} |

## 5. Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|-------------------|
| {...} | {...} | {...} |

## 8. Assumptions & Constraints

- The API is the only source of output availability; the UI does not stat the filesystem.

## 9. Glossary

- **Output metadata**: `GET /output/meta` result — `available`, `video_path`, `size_bytes`, `state`.

## 2. Scope

Included:

- A download link shown only when `GET /api/renders/{run_id}/output/meta` reports `available: true`.
- The local output path and size, as the API reports them.

Out of scope / spec-only (hosted, P3, unbuilt):

- Tenant-scoped output retrieval (client FR-009). Marked "hosted, P3, unbuilt".

## 6. Acceptance Criteria

- **LAC-007**: Completed output can be downloaded or accessed locally.
- **HAC-007**: completed output downloadable through tenant-scoped access — spec-only, P3, unbuilt.

## 7. Testing Strategy

- Component tests: the link is absent until `output/meta` reports `available: true`; it never appears for failed or cancelled runs; the local path is displayed.
