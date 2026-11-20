/**
 * Response value objects for the PSD Timelapse psd feature.
 *
 * Mirrors the client-side response shapes returned by the psd
 * capabilities layer: validation payload and layer-edit payload.
 *
 * AES401 taxonomy role — primitives may be used directly in response
 * VOs; no business rules, no cross-layer imports.
 */

import type { PsdDocumentVO } from "./taxonomy_psd_vo.js";

// ── Validate response ──────────────────────────────────────

export interface ValidatePsdResponsePayload {
  readonly valid: boolean;
  readonly errors: readonly string[];
  readonly summary: Record<string, unknown>;
  readonly layerCount: number;
}

// ── Layer-edit response ────────────────────────────────────

export interface LayerEditResponsePayload {
  readonly ok: boolean;
  readonly editedLayerId?: string;
  readonly layerCount: number;
  readonly document: PsdDocumentVO;
}
