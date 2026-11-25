# FRD — PSD Capabilities

**Audience:** Engineers implementing the client-side PSD parse/validate/edit adapter package `packages/psd/`.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this package follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Feature Overview

The `packages/psd/` package owns client-side PSD document handling: parse a user-uploaded `.psd` file into an in-memory `PsdDocumentVO`, validate it before it is sent to the Python server, and prepare/preview simple layer edits (rearrange/sort, hide/show visibility, remove layer). It follows the single-workspace pattern used by `packages/client/`: no per-member `package.json` or `tsconfig.json`; registered via `packages/root_tsconfig_entry.json` (`@psd/*` path + `psd/src`, `psd/tests`, `psd/benches` in `include`).
`packages/studio/` remains passive — this package is wired into the studio smart container for client-side validate + parse on file pick and upload-on-render. Studio surface components stay passive; wiring lives in the smart container only.

### Threat Model

Trust boundary: local File (untrusted) → `PsdValidate.parsePsdFile`/`validatePsdFile` → in-memory `PsdDocumentVO` → upload.

Assets: server availability, user session, render integrity.

Threats and mitigations:

- Tampering (forged 8BPS / header / crafted section lengths) → `validateMagicBytes` + `readLayerInfoSection` + `parsePsdLayerCount` with bounded reads and truncation/oversize checks.
- Resource exhaustion (oversized file, many layers) → `MAX_PSD_FILE_SIZE_BYTES` (500 MB) enforced via `file.size` before any buffer allocation; `MAX_LAYER_COUNT` (10,000) bounds synthesized layer records.
- Spoofed extension (`.psd` name, non-PSD bytes) → extension gate then magic-byte gate.
- Silent failures → each rejection emits a structured security audit event `{ code, fileName, sizeBytes, timestamp }` through the injected `PsdSecurityAuditSink`.

Residual risk: parse still buffers the whole file after the size gate; see PSD-S1-003.

## Functional Requirements

### FR-PSD-001: PSD Document Validation and Parse

**Description:** Validate a user-uploaded `.psd` file before it is sent to the Python server (extension, magic bytes, size, Layer and Mask Information section) and parse it into an in-memory `PsdDocumentVO` exposed via the aggregate `"parse"` operation.

#### Business Logic

- Reject files whose `name` does not end in `.psd` (case-insensitive) with `PsdValidationError` code `INVALID_EXTENSION`.
- Reject bytes not starting with `8BPS` with `PsdValidationError` code `INVALID_FORMAT`.
- Reject files above `MAX_PSD_FILE_SIZE_BYTES` with `PsdValidationError` code `FILE_TOO_LARGE` before reading the bytes.
- Reject truncated/corrupt sections with `PsdValidationError` code `TRUNCATED_LAYER_INFO`.
- Return `PsdValidationVO` (`valid`, `errors`, `summary`, `layerCount`).
- Parse (`parsePsdFile`) reads real width, height, and layer count; v1 synthesizes placeholder LayerVOs from the real count (full layer-record decoding deferred). Serialize is v1-deferred.

#### Edge Cases

- Non-`.psd` image files pass the studio canvas picker (`accept=".psd,image/*`) — extension check is the first gate.
- Empty / corrupt PSD → `PsdValidationError` with `retryable: false`.
- Zero-length Layer and Mask Information section → valid empty document, `layerCount: 0`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IPsdValidateProtocol` |
| Method | `validatePsdFile(file)`, `validatePsdDocument(document)`, `parsePsdFile(file)` |
| Input | `File` or `PsdDocumentVO` |
| Output | `PsdValidationVO` or `PsdDocumentVO` |
| Error | `PsdValidationError` (retryable=false), `PsdParseError` |
| Event | Security audit event per rejection |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-PSD-001 | validatePsdFile with valid .psd | Returns valid=true |
| FR-PSD-001 | validatePsdFile with non-.psd | Throws PsdValidationError INVALID_EXTENSION |
| FR-PSD-001 | validatePsdFile with bad magic bytes | Throws PsdValidationError INVALID_FORMAT |
| FR-PSD-001 | validatePsdFile with oversized file | Throws PsdValidationError FILE_TOO_LARGE |
| FR-PSD-001 | validatePsdDocument with empty layers | Returns valid=true, layerCount=0 |
| FR-PSD-001 | parsePsdFile with valid file | Returns document with real layerCount |
| FR-PSD-001 | parsePsdFile with zero-length section | Returns valid document, layerCount 0 |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Validation methods | 2 |
| Parse methods | 1 |

### FR-PSD-002: Layer Rearrange / Sort

**Description:** Rearrange layers in an in-memory `PsdDocumentVO` immutably (move a layer from one index to another).

#### Business Logic

- Move the layer at `fromIndex` to `toIndex`, shifting other layers.
- Return a new `PsdDocumentVO` (immutability — original unchanged).
- Truncate fractional indices toward zero, then clamp both `fromIndex` and `toIndex` to `[0, count-1]`.

#### Edge Cases

- `fromIndex === toIndex` (before or after clamping) → returns document unchanged.
- Negative indices clamp to `0`; indices `>= count` clamp to `count-1`.
- Fractional indices truncate toward zero before clamping (e.g. `1.9 → 1`).
- A pre-clamp-unequal pair that clamps to the same index (e.g. `-5` and `0` on a 3-layer doc) returns the document unchanged.
- Empty layers → returns document unchanged.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IPsdLayerRearrangeProtocol` |
| Method | `rearrangeLayers(document, fromIndex, toIndex)` |
| Input | `PsdDocumentVO`, `fromIndex`, `toIndex` |
| Output | `PsdDocumentVO` |
| Error | `PsdEditResultVO.errors` populated when `ok:false` (missing document/indices) |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-PSD-002 | rearrangeLayers move layer 0 to 2 | Layer order changes, original unchanged |
| FR-PSD-002 | rearrangeLayers same index | Returns same document order |
| FR-PSD-002 | rearrangeLayers negative index | Clamps to 0 |
| FR-PSD-002 | rearrangeLayers fractional index | Truncates toward zero |
| FR-PSD-002 | rearrangeLayers equal after clamp | Returns document unchanged |
| FR-PSD-002 | rearrangeLayers empty layers | Returns document unchanged |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Edit operations preserved | 100% (immutability) |

### FR-PSD-003: Layer Visibility Toggle

**Description:** Toggle the visibility of a single layer in an in-memory `PsdDocumentVO` immutably.

#### Business Logic

- Find the layer by `layerId` and set its `visible` flag.
- Return a new `PsdDocumentVO` (immutability).
- Recompute `layerCount` to `layers.length` so the document stays self-consistent.
- Unknown `layerId` → returns document unchanged.
- `visible` is required; a `toggle_visibility` request without it is a caller error.

#### Edge Cases

- Layer not found → no error, document unchanged.
- Toggling already-set value → returns document with same visibility.
- Omitted `visible` at the aggregate boundary → `editResult.ok:false` with a reason, document unchanged.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IPsdLayerVisibilityProtocol` |
| Method | `toggleVisibility(document, layerId, visible)` |
| Input | `PsdDocumentVO`, `layerId`, `visible` |
| Output | `PsdDocumentVO` |
| Error | `PsdEditResultVO.errors` populated when `ok:false` (missing document/layerId/visible) |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-PSD-003 | toggleVisibility existing layer | Visibility flipped, original unchanged |
| FR-PSD-003 | toggleVisibility unknown layerId | Document unchanged |
| FR-PSD-003 | toggleVisibility already-visible | Visibility stays true |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Edit operations preserved | 100% (immutability) |

### FR-PSD-004: Layer Remove

**Description:** Remove a single layer from an in-memory `PsdDocumentVO` immutably.

#### Business Logic

- Find the layer by `layerId` and remove it.
- Decrement `layerCount`.
- Return a new `PsdDocumentVO` (immutability).
- Unknown `layerId` → returns document unchanged.

#### Edge Cases

- Removing the only layer → layerCount 0, empty layers array.
- Layer not found → no error, document unchanged.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IPsdLayerRemoveProtocol` |
| Method | `removeLayer(document, layerId)` |
| Input | `PsdDocumentVO`, `layerId` |
| Output | `PsdDocumentVO` |
| Error | `PsdEditResultVO.errors` populated when `ok:false` (missing document/layerId) |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-PSD-004 | removeLayer existing layer | Layer removed, layerCount decremented |
| FR-PSD-004 | removeLayer unknown layerId | Document unchanged |
| FR-PSD-004 | removeLayer only layer | layerCount 0 |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Edit operations preserved | 100% (immutability) |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | `PsdOrchestrator` |
| Aggregate | `IPsdAggregate` |
| Method | `execute` |
| Request | `PsdEditOperationVO` |
| Response | `PsdEditResultVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
