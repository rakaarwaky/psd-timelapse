/**
 * Stateless PSD parser / validation utility for the PSD Timelapse psd feature.
 *
 * Pure functions that validate a user-uploaded PSD file's extension and
 * magic bytes, parse a minimal in-memory document model, and serialize a
 * document back to a Blob. No state, no side-effects (AES404).
 *
 * Imports only taxonomy (AES201 row 5 — utility allows only taxonomy).
 */

import type {
  PsdDocumentVO,
  LayerVO,
} from "./taxonomy_psd_vo.js";
import { MAX_PSD_FILE_SIZE_BYTES, MAX_LAYER_COUNT } from "./taxonomy_psd_constant.js";
import { PsdValidationError } from "./taxonomy_psd_error.js";

// ── Magic bytes ────────────────────────────────────────────

/** PSD file magic-byte signature: "8BPS" (0x38, 0x42, 0x50, 0x53). */
export const PSD_MAGIC = new Uint8Array([0x38, 0x42, 0x50, 0x53]);

// ── PSD binary-layout offsets ──────────────────────────────

/** Total fixed header size in bytes (signature through color mode). */
export const PSD_HEADER_SIZE = 26;
/** Big-endian uint32 height offset within the fixed header. */
export const HEADER_HEIGHT_OFFSET = 14;
/** Big-endian uint32 width offset within the fixed header. */
export const HEADER_WIDTH_OFFSET = 18;
/** Color mode data length (big-endian uint32) immediately after the header. */
export const COLOR_MODE_DATA_LENGTH_OFFSET = PSD_HEADER_SIZE;
/** Layer and Mask Info section: first 2 bytes are the big-endian uint16 layer count. */
export const LAYER_COUNT_OFFSET_IN_SECTION = 0;
/** Layer and Mask Info section: 4-byte big-endian uint32 length precedes the section. */
export const LAYER_INFO_LENGTH_FIELD_SIZE = 4;
/** Fixed header fields that must be present for the section walk to proceed. */
export const MIN_HEADER_BYTES = PSD_HEADER_SIZE + LAYER_INFO_LENGTH_FIELD_SIZE;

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
      { value: `Unsupported file extension. Only .psd is supported: ${file.name}` },
      { value: "INVALID_EXTENSION" },
    );
  }
  if (file.size > MAX_PSD_FILE_SIZE_BYTES) {
    throw new PsdValidationError(
      { value: `PSD file too large: ${file.size} bytes (max ${MAX_PSD_FILE_SIZE_BYTES})` },
      { value: "FILE_TOO_LARGE" },
    );
  }
}

/** Read a File's bytes into a Uint8Array. Callers must enforce the size cap first. */
export async function readFileBytes(file: File): Promise<Uint8Array> {
  const bytes = await file.arrayBuffer();
  return new Uint8Array(bytes);
}

// ── Header / section walk ──────────────────────────────────

/** Read a big-endian uint32 at `offset`; throws when the read would run past EOF. */
function readUint32BE(bytes: Uint8Array, offset: number, fileLabel: string): number {
  if (offset + 4 > bytes.length) {
    throw new PsdValidationError(
      { value: `Invalid PSD file: truncated before the layer and mask info section in ${fileLabel}` },
      { value: "TRUNCATED_LAYER_INFO" },
    );
  }
  return (
    bytes[offset] * 0x1000000 +
    (bytes[offset + 1] << 16) +
    (bytes[offset + 2] << 8) +
    bytes[offset + 3]
  );
}

/** Big-endian uint32 width from the fixed 26-byte header. */
export function readPsdWidth(bytes: Uint8Array): number {
  return readUint32BE(bytes, HEADER_WIDTH_OFFSET, "psd");
}

/** Big-endian uint32 height from the fixed 26-byte header. */
export function readPsdHeight(bytes: Uint8Array): number {
  return readUint32BE(bytes, HEADER_HEIGHT_OFFSET, "psd");
}

/**
 * Walk the PSD header + color mode data + image resources to the Layer
 * and Mask Information section. Returns the section's content offset
 * (first byte after the 4-byte big-endian length field) and its length.
 * Throws PsdValidationError TRUNCATED_LAYER_INFO when a length field or
 * the section itself runs past EOF.
 */
export function readLayerInfoSection(
  bytes: Uint8Array,
  fileLabel: string,
): { offset: number; length: number } {
  if (bytes.length < MIN_HEADER_BYTES) {
    throw new PsdValidationError(
      { value: `Invalid PSD file: truncated before the layer and mask info section in ${fileLabel}` },
      { value: "TRUNCATED_LAYER_INFO" },
    );
  }
  const colorModeDataLength = readUint32BE(bytes, COLOR_MODE_DATA_LENGTH_OFFSET, fileLabel);
  const imageResourcesLengthOffset = COLOR_MODE_DATA_LENGTH_OFFSET + 4 + colorModeDataLength;
  const imageResourcesLength = readUint32BE(bytes, imageResourcesLengthOffset, fileLabel);
  const layerInfoLengthOffset =
    imageResourcesLengthOffset + 4 + imageResourcesLength;
  const layerInfoLength = readUint32BE(bytes, layerInfoLengthOffset, fileLabel);
  const offset = layerInfoLengthOffset + LAYER_INFO_LENGTH_FIELD_SIZE;
  if (offset + layerInfoLength > bytes.length) {
    throw new PsdValidationError(
      { value: `Invalid PSD file: layer and mask info section is truncated in ${fileLabel} ` +
        `(section end ${offset + layerInfoLength} exceeds file size ${bytes.length})` },
      { value: "TRUNCATED_LAYER_INFO" },
    );
  }
  return { offset, length: layerInfoLength };
}

/**
 * Read the real layer count from the Layer and Mask Information section
 * (first 2 bytes of the section, big-endian uint16).
 *
 * A zero-length section is a valid PSD with no layers and returns 0
 * (Adobe permits a zero-length Layer and Mask Information section).
 * Throws PsdValidationError TRUNCATED_LAYER_INFO when a 1-byte section
 * or a section that runs past EOF is encountered, and
 * LAYER_COUNT_EXCEEDS_MAX when the count is out of bounds.
 */
export function parsePsdLayerCount(bytes: Uint8Array, fileLabel: string): number {
  const { offset, length } = readLayerInfoSection(bytes, fileLabel);
  if (length === 0) {
    return 0; // valid PSD with no layers
  }
  if (length < 2) {
    throw new PsdValidationError(
      { value: `Invalid PSD file: layer and mask info section is truncated in ${fileLabel}` },
      { value: "TRUNCATED_LAYER_INFO" },
    );
  }
  const layerCount =
    (bytes[offset + LAYER_COUNT_OFFSET_IN_SECTION] << 8) |
    bytes[offset + LAYER_COUNT_OFFSET_IN_SECTION + 1];
  if (layerCount > MAX_LAYER_COUNT) {
    throw new PsdValidationError(
      { value: `Layer count ${layerCount} exceeds max ${MAX_LAYER_COUNT} in ${fileLabel}` },
      { value: "LAYER_COUNT_EXCEEDS_MAX" },
    );
  }
  return layerCount;
}

// ── Parse ──────────────────────────────────────────────────

/** Parse a user-uploaded File into an in-memory PsdDocumentVO.
 *
 * Reads the real layer count, width, and height from the PSD header
 * and the Layer and Mask Information section (issue #306). v1 still
 * synthesizes N placeholder LayerVOs from the real count rather than
 * decoding full layer records; full fidelity is deferred pending the
 * parser strategy decision (Open Question 1).
 */
export async function parsePsdFile(file: File): Promise<PsdDocumentVO> {
  validateFileHeader(file);

  const bytes = await file.arrayBuffer();
  const uint8 = new Uint8Array(bytes);

  if (!validateMagicBytes(uint8)) {
    throw new PsdValidationError(
      { value: `Invalid PSD format: missing 8BPS magic bytes in ${file.name}` },
      { value: "INVALID_FORMAT" },
    );
  }

  const layerCount = parsePsdLayerCount(uint8, file.name);
  const width = readPsdWidth(uint8);
  const height = readPsdHeight(uint8);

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
    width,
    height,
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