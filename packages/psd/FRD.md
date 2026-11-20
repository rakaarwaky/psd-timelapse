# FRD — PSD Capabilities

**Audience:** Engineers implementing the client-side PSD parse/validate/edit adapter package `packages/psd/`.

Real condition and open work: [BACKLOG.md](BACKLOG.md).

**Architecture:** this package follows the AES layer model in [ARCHITECTURE.md](../../ARCHITECTURE.md).

## Feature Overview

The `packages/psd/` package owns client-side PSD document handling: parse a user-uploaded `.psd` file into an in-memory `PsdDocumentVO`, validate it before it is sent to the Python server, and prepare/preview simple layer edits (rearrange/sort, hide/show visibility, remove layer). It follows the single-workspace pattern used by `packages/client/`: no per-member `package.json` or `tsconfig.json`; registered via `packages/root_tsconfig_entry.json` (`@psd/*` path + `psd/src`, `psd/tests`, `psd/benches` in `include`) and `packages/root_config_vite_entry.ts` (`@psd` alias).

`packages/studio/` remains passive — this package is wired into `StudioContainer` (`root_web_smart_container.ts`) for client-side validate + parse on file pick and upload-on-render. Studio surface components stay passive; wiring lives in the smart container only.

## Functional Requirements

### FR-PSD-001: PSD Document Validation

**Description:** Validate a user-uploaded `.psd` file before it is sent to the Python server, checking extension and magic bytes, and return a structured validation result.

#### Business Logic

- Reject files whose `name` does not end in `.psd` (case-insensitive) with `PsdValidationError` code `INVALID_EXTENSION`.
- Reject bytes not starting with `8BPS` with `PsdValidationError` code `INVALID_FORMAT`.
- Return `PsdValidationVO` (`valid`, `errors`, `summary`, `layerCount`).
- Cap file size at `MAX_PSD_FILE_SIZE_BYTES` (default 500 MB).

#### Edge Cases

- Non-`.psd` image files pass the studio canvas picker (`accept=".psd,image/*`) — extension check is the first gate.
- Empty / corrupt PSD → `PsdValidationError` with `retryable: false`.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IPsdValidateProtocol` |
| Method | `validatePsdFile(file)`, `validatePsdDocument(document)` |
| Input | `File` or `PsdDocumentVO` |
| Output | `PsdValidationVO` |
| Error | `PsdValidationError` (retryable=false), `PsdParseError` |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-PSD-001 | validatePsdFile with valid .psd | Returns valid=true |
| FR-PSD-001 | validatePsdFile with non-.psd | Throws PsdValidationError INVALID_EXTENSION |
| FR-PSD-001 | validatePsdFile with bad magic bytes | Throws PsdValidationError INVALID_FORMAT |
| FR-PSD-001 | validatePsdDocument with empty layers | Returns valid=true, layerCount=0 |

#### Metric

| Target Metric | Value |
|---------------|-------|
| Validation methods | 2 |

### FR-PSD-002: Layer Rearrange / Sort

**Description:** Rearrange layers in an in-memory `PsdDocumentVO` immutably (move a layer from one index to another).

#### Business Logic

- Move the layer at `fromIndex` to `toIndex`, shifting other layers.
- Return a new `PsdDocumentVO` (immutability — original unchanged).
- Clamp out-of-range indices to valid bounds.

#### Edge Cases

- `fromIndex === toIndex` → returns document unchanged.
- Empty layers → returns document unchanged.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IPsdLayerRearrangeProtocol` |
| Method | `rearrangeLayers(document, fromIndex, toIndex)` |
| Input | `PsdDocumentVO`, `fromIndex`, `toIndex` |
| Output | `PsdDocumentVO` |
| Error | None |
| Event | None |

#### Test

| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| FR-PSD-002 | rearrangeLayers move layer 0 to 2 | Layer order changes, original unchanged |
| FR-PSD-002 | rearrangeLayers same index | Returns same document order |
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
- Unknown `layerId` → returns document unchanged.

#### Edge Cases

- Layer not found → no error, document unchanged.
- Toggling already-set value → returns document with same visibility.

#### Technical Specification

| Aspect | Detail |
|--------|--------|
| Protocol | `IPsdLayerVisibilityProtocol` |
| Method | `toggleVisibility(document, layerId, visible)` |
| Input | `PsdDocumentVO`, `layerId`, `visible` |
| Output | `PsdDocumentVO` |
| Error | None |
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
| Error | None |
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

### Protocol API

| Protocol | Method | Seam Responsibility |
|----------|--------|---------------------|
| `IPsdValidateProtocol` | `validatePsdFile`, `validatePsdDocument` | PSD file/document validation (extension + magic bytes) |
| `IPsdLayerRearrangeProtocol` | `rearrangeLayers` | Immutable layer reorder / sort |
| `IPsdLayerVisibilityProtocol` | `toggleVisibility` | Immutable layer hide/show |
| `IPsdLayerRemoveProtocol` | `removeLayer` | Immutable layer removal |

### Aggregate API

| Aggregate | Method | Seam Responsibility |
|-----------|--------|---------------------|
| `IPsdAggregate` | `execute(input)` | Single dispatch over `PsdEditOperationVO` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ARCHITECTURE.md | Layer model and design rules | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
