/**
 * Request value objects for the PSD Timelapse psd feature.
 *
 * Mirrors the client-side request shapes accepted by the psd
 * capabilities layer (validate, rearrange, toggle visibility,
 * remove layer). Field names match the wire/request format used
 * by the aggregate dispatch envelope.
 *
 * AES401 taxonomy role — primitives may be used directly in request
 * VOs; no business rules, no cross-layer imports.
 */

import type { PsdDocumentVO } from "./taxonomy_psd_vo.js";

// ── Validate ───────────────────────────────────────────────

export interface ValidatePsdRequest {
  readonly file: File;
}

// ── Rearrange / sort layers ────────────────────────────────

export interface RearrangeLayersRequest {
  readonly document: PsdDocumentVO;
  readonly fromIndex: number;
  readonly toIndex: number;
}

// ── Toggle visibility ──────────────────────────────────────

export interface ToggleVisibilityRequest {
  readonly document: PsdDocumentVO;
  readonly layerId: string;
  readonly visible: boolean;
}

// ── Remove layer ───────────────────────────────────────────

export interface RemoveLayerRequest {
  readonly document: PsdDocumentVO;
  readonly layerId: string;
}
