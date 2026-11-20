/**
 * Stateless PSD parser / validation utility for the PSD Timelapse psd feature.
 *
 * Pure functions that validate a user-uploaded PSD file's extension and
 * magic bytes, parse a minimal in-memory document model, and serialize a
 * document back to a Blob. No state, no side-effects (AES404).
 *
 * Imports only taxonomy (AES201 row 5 — utility allows only taxonomy).
 */

import type { PsdDocumentVO, LayerVO, LayerBoundsVO, PsdFileInfoVO } from "./taxonomy_psd_vo.js";
import { PSD_MAGIC_BYTES, MAX_PSD_FILE_SIZE_BYTES, MAX_LAYER_COUNT } from "./taxonomy_psd_constant.js";
import { PsdValidationError } from "./taxonomy_psd_error.js";

// ── Magic bytes ────────────────────────────────────────────

/** PSD file magic-byte signature: "8BPS" (0x38, 0x42, 0x50, 0x53). */
export const PSD_MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]);

// ── Validation ─────────────────────────────────────────────

/** Returns true when `bytes` start with the PSD magic bytes "8BPS". */
export function validateMagicBytes(bytes: Uint8Array): boolean {
  if (bytes.length < PSD_MAGIC.length) return false;
  for (let i = 0; i < PSD_MAGIC.length; i++) {
    if (bytes[i] !== PSD_MAGIC[i]) return false;
  }
  return true;
}

/** Returns true when `name` ends with ".psd" (case-insensitive). */
export function hasPsdExtension(name: string): boolean {
  return /\.psd$/i.test(name);
}

/** Validate a PsdDocumentVO in memory: layer count within bounds, non-empty when expected. */
export function validatePsdDocument(document: PsdDocumentVO): {
  valid: boolean;
  errors: string[];
  summary: Record<string, unknown>;
  layerCount: number;
} {
  const errors: string[] = [];
  if (document.layerCount > MAX_LAYER_COUNT) {
    errors.push(`Layer count ${document.layerCount} exceeds max ${MAX_LAYER_COUNT}`);
  }
  if (document.layers.length !== document.layerCount) {
    errors.push(`Declared layerCount ${document.layerCount} != actual layers ${document.layers.length}`);
  }
  const valid = errors.length === 0;
  return {
    valid,
    errors,
    summary: { layerCount: document.layers.length, width: document.width, height: document.height },
    layerCount: document.layers.length,
  };
}

/** Validate a File's extension and size before parsing. Throws PsdValidationError on failure. */
export function validateFileHeader(file: File): void {
  if (!hasPsdExtension(file.name)) {
    throw new PsdValidationError(
      `Unsupported file extension. Only .psd is supported: ${file.name}`,
      "INVALID_EXTENSION",
    );
  }
  if (file.size > MAX_PSD_FILE_SIZE_BYTES) {
    throw new PsdValidationError(
      `PSD file too large: ${file.size} bytes (max ${MAX_PSD_FILE_SIZE_BYTES})`,
      "FILE_TOO_LARGE",
    );
  }
}

// ── Parse ──────────────────────────────────────────────────

/** Minimal layer value object extracted from a parsed PSD. */
export interface ParsedLayerVO {
  readonly id: string;
  readonly name: string;
  readonly visible: boolean;
  readonly bounds: LayerBoundsVO;
}

/** Parse a user-uploaded File into an in-memory PsdDocumentVO.
 *
 * v1 is main-thread with an async Promise<PsdDocumentVO> signature kept
 * stable so a future Web Worker offload does not change the call contract.
 * Only the document model (layer names, bounds, visibility) is retained,
 * not pixel data — a parsed document is small even for multi-hundred-MB PSDs.
 */
export async function parsePsdFile(file: File): Promise<PsdDocumentVO> {
  validateFileHeader(file);

  const bytes = await file.arrayBuffer();
  const uint8 = new Uint8Array(bytes);

  if (!validateMagicBytes(uint8)) {
    throw new PsdValidationError(
      `Invalid PSD format: missing 8BPS magic bytes in ${file.name}`,
      "INVALID_FORMAT",
    );
  }

  // v1 minimal parse: header (26 bytes) + color mode (2 bytes) +
  // layer count (2 bytes, big-endian at offset 10) and placeholder layer
  // metadata. Full fidelity parse is deferred to PR2a pending the parser
  // strategy decision (Open Question 1).
  const layerCount = Math.min(
    Number(uint8[10]) * 256 + Number(uint8[11]),
    MAX_LAYER_COUNT,
  );

  const layers: LayerVO[] = [];
  for (let i = 0; i < layerCount; i++) {
    layers.push({
      id: `layer-${i}`,
      name: `Layer ${i + 1}`,
      visible: true,
      bounds: { x: 0, y: 0, width: 0, height: 0 },
      classification: undefined,
    });
  }

  const document: PsdDocumentVO = {
    width: 0,
    height: 0,
    layerCount: layers.length,
    layers,
    colorMode: undefined,
    sourceFile: {
      name: file.name,
      sizeBytes: file.size,
      type: file.type,
    },
  };

  return document;
}

/** Serialize a PsdDocumentVO back to a Blob (optional/v1-deferred output). */
export async function serializePsdDocument(document: PsdDocumentVO): Promise<Blob> {
  const json = JSON.stringify(document);
  return new Blob([json], { type: "application/json" });
}
