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
  ParsedLayerVO,
} from "./taxonomy_psd_vo.js";
import {
  MAX_PSD_FILE_SIZE_BYTES,
  MAX_LAYER_COUNT,
} from "./taxonomy_psd_constant.js";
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
/** Layer and Mask Info section: 4-byte big-endian uint32 length precedes the section. */
export const LAYER_INFO_LENGTH_FIELD_SIZE = 4;
/**
 * Fixed size of a layer record's binary-layout fields before the variable
 * extra-data block: rectangle (4 × int32) + channel count (int16) +
 * signature (4s) + blend key (4s) + opacity/clipping/flags/filler (4 × 1 byte).
 * Channel-info bytes (6 × channel count) are skipped separately.
 */
export const LAYER_RECORD_FIXED_FIELDS_BEFORE_CHANNELS = 16 + 2;
/** Bytes consumed per channel info entry (channel id int16 + data length int32). */
export const LAYER_CHANNEL_INFO_BYTES = 6;
/** Fixed record fields after channel info: signature, blend key, opacity, clipping, flags, filler. */
export const LAYER_RECORD_FIXED_FIELDS_AFTER_CHANNELS = 8 + 4;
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
    errors.push(
      `Layer count ${document.layerCount} exceeds max ${MAX_LAYER_COUNT}`,
    );
  }
  if (document.layers.length !== document.layerCount) {
    errors.push(
      `Declared layerCount ${document.layerCount} != actual layers ${document.layers.length}`,
    );
  }
  const valid = errors.length === 0;
  return {
    valid,
    errors,
    summary: {
      layerCount: document.layers.length,
      width: document.width,
      height: document.height,
    },
    layerCount: document.layers.length,
  };
}

/** Validate a File's extension and size before parsing. Throws PsdValidationError on failure. */
export function validateFileHeader(file: File): void {
  if (!hasPsdExtension(file.name)) {
    throw new PsdValidationError(
      {
        value: `Unsupported file extension. Only .psd is supported: ${file.name}`,
      },
      { value: "INVALID_EXTENSION" },
    );
  }
  if (file.size > MAX_PSD_FILE_SIZE_BYTES) {
    throw new PsdValidationError(
      {
        value: `PSD file too large: ${file.size} bytes (max ${MAX_PSD_FILE_SIZE_BYTES})`,
      },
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
function readUint32BE(
  bytes: Uint8Array,
  offset: number,
  fileLabel: string,
): number {
  if (offset + 4 > bytes.length) {
    throw new PsdValidationError(
      {
        value: `Invalid PSD file: truncated before the layer and mask info section in ${fileLabel}`,
      },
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
      {
        value: `Invalid PSD file: truncated before the layer and mask info section in ${fileLabel}`,
      },
      { value: "TRUNCATED_LAYER_INFO" },
    );
  }
  const colorModeDataLength = readUint32BE(
    bytes,
    COLOR_MODE_DATA_LENGTH_OFFSET,
    fileLabel,
  );
  const imageResourcesLengthOffset =
    COLOR_MODE_DATA_LENGTH_OFFSET + 4 + colorModeDataLength;
  const imageResourcesLength = readUint32BE(
    bytes,
    imageResourcesLengthOffset,
    fileLabel,
  );
  const layerInfoLengthOffset =
    imageResourcesLengthOffset + 4 + imageResourcesLength;
  const layerInfoLength = readUint32BE(bytes, layerInfoLengthOffset, fileLabel);
  const offset = layerInfoLengthOffset + LAYER_INFO_LENGTH_FIELD_SIZE;
  if (offset + layerInfoLength > bytes.length) {
    throw new PsdValidationError(
      {
        value:
          `Invalid PSD file: layer and mask info section is truncated in ${fileLabel} ` +
          `(section end ${offset + layerInfoLength} exceeds file size ${bytes.length})`,
      },
      { value: "TRUNCATED_LAYER_INFO" },
    );
  }
  return { offset, length: layerInfoLength };
}

/**
 * Read the real layer count from the Layer and Mask Information section.
 *
 * Per the PSD spec, the first 4 bytes of the section are the big-endian
 * uint32 "layer info length"; the signed int16 layer count follows at
 * offset + 4. Reading the first 2 bytes of the length field (the old
 * behaviour) yields the high bytes of the length, not the count.
 *
 * Throws PsdValidationError EMPTY_LAYER_INFO when the section is absent
 * or too short to hold a count, and TRUNCATED_LAYER_INFO when it runs
 * past EOF.
 */
export function parsePsdLayerCount(
  bytes: Uint8Array,
  fileLabel: string,
): number {
  const { offset, length } = readLayerInfoSection(bytes, fileLabel);
  // A zero-length Layer and Mask Information section is a valid PSD with no
  // layers (empty document), not a corrupt file.
  if (length === 0) {
    return 0;
  }
  // The signed int16 count sits 4 bytes into the section content
  // (immediately after the 4-byte nested layer-info length prefix).
  const countOffset = offset + LAYER_INFO_LENGTH_FIELD_SIZE;
  if (countOffset + 2 > offset + length) {
    throw new PsdValidationError(
      {
        value: `Invalid PSD file: layer and mask info section is missing or empty in ${fileLabel}`,
      },
      { value: "EMPTY_LAYER_INFO" },
    );
  }
  // Signed big-endian int16: high byte << 8 OR low byte, then sign-extend.
  const raw = (bytes[countOffset] << 8) | bytes[countOffset + 1];
  const layerCount = Math.abs(raw > 0x7fff ? raw - 0x10000 : raw);
  if (layerCount > MAX_LAYER_COUNT) {
    throw new PsdValidationError(
      {
        value: `Layer count ${layerCount} exceeds max ${MAX_LAYER_COUNT} in ${fileLabel}`,
      },
      { value: "LAYER_COUNT_EXCEEDS_MAX" },
    );
  }
  return layerCount;
}

// ── Parse ──────────────────────────────────────────────────

/** Parse a user-uploaded File into an in-memory PsdDocumentVO.
 *
 * Reads the real layer count, width, and height from the PSD header
 * and the Layer and Mask Information section (issue #306). v2 decodes
 * real layer names, visibility, and bounds from the layer records in
 * the Layer and Mask Information section.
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

  const parsed = parsePsdLayers(uint8, file.name, layerCount);
  const layers: LayerVO[] = parsed.map((layer, index) => ({
    id: `layer-${index}`,
    name: layer.name,
    visible: layer.visible,
    bounds: layer.bounds,
    classification: undefined,
  }));

  const document: PsdDocumentVO = {
    width,
    height,
    layerCount: layers.length,
    layers,
    colorMode: undefined,
    previewUrl: undefined,
    sourceFile: {
      name: file.name,
      sizeBytes: file.size,
      type: file.type,
    },
  };

  return document;
}

// ── Layer record decoding ──────────────────────────────────

/**
 * Decode real layer records from the Layer and Mask Information section.
 *
 * Reads each layer record (rectangle, channels, blend key, opacity,
 * clipping, flags, then the variable extra-data block) and extracts the
 * layer name, bounds, and hidden flag. Names come from the `luni`
 * (Unicode) tag when present, else the Pascal string inside the extra
 * data. Section-divider layers (empty name) are dropped so the panel
 * shows only real layers. Returns an empty array when the section is
 * absent or a record cannot be read.
 */
export function parsePsdLayers(
  bytes: Uint8Array,
  fileLabel: string,
  layerCount: number,
): ParsedLayerVO[] {
  const { offset } = readLayerInfoSection(bytes, fileLabel);
  // Records begin after the 4-byte nested length + 2-byte signed int16 count
  // (offset already points right after the outer 4-byte section length field).
  let rec = offset + LAYER_INFO_LENGTH_FIELD_SIZE + 2;
  const out: ParsedLayerVO[] = [];

  for (let i = 0; i < layerCount; i++) {
    const recordEnd = rec;
    rec = readLayerRecord(bytes, rec, out, i, recordEnd);
  }

  // Drop section dividers / unnamed layers; keep only real layers.
  return out;
}

/**
 * Read a single layer record starting at `pos`, append its ParsedLayerVO
 * to `out`, and return the position of the next record. Returns `pos`
 * unchanged (no append) when the record is unreadable.
 */
function readLayerRecord(
  bytes: Uint8Array,
  pos: number,
  out: ParsedLayerVO[],
  index: number,
  recordEnd: number,
): number {
  let rec = pos;
  // Bounds: 4 × int32 (top, left, bottom, right).
  if (rec + 16 > bytes.length) return recordEnd;
  const top = readUint32BE(bytes, rec, "psd");
  const left = readUint32BE(bytes, rec + 4, "psd");
  const bottom = readUint32BE(bytes, rec + 8, "psd");
  const right = readUint32BE(bytes, rec + 12, "psd");
  rec += 16;

  // Channel count (int16), then channel info (6 bytes each).
  if (rec + 2 > bytes.length) return recordEnd;
  const channelCount = ((bytes[rec] << 8) | bytes[rec + 1]) & 0xffff;
  rec += 2;
  rec += channelCount * LAYER_CHANNEL_INFO_BYTES;

  // Signature (4s), blend key (4s), opacity, clipping, flags, filler.
  if (rec + LAYER_RECORD_FIXED_FIELDS_AFTER_CHANNELS > bytes.length)
    return recordEnd;
  rec += 8; // signature + blend key
  const opacity = bytes[rec];
  const clipping = bytes[rec + 1];
  const flags = bytes[rec + 2];
  rec += 4;
  void opacity;
  void clipping;
  const hidden = (flags & 0x01) !== 0;

  // Extra-data block length (int32) then the block itself.
  if (rec + 4 > bytes.length) return recordEnd;
  const extraLen = readUint32BE(bytes, rec, "psd");
  rec += 4;
  const extraStart = rec;
  rec += extraLen;
  if (rec > bytes.length) return recordEnd;
  const extra = bytes.subarray(extraStart, rec);

  const name = readLayerName(extra);
  // Skip section dividers / unnamed layers so the panel shows real layers.
  if (name === "") return rec;
  out.push({
    id: `layer-${index}`,
    name,
    visible: !hidden,
    bounds: { x: left, y: top, width: right - left, height: bottom - top },
  });
  return rec;
}

/**
 * Extract the layer name from a layer's extra-data block. Prefers the
 * `luni` (Unicode layer name) tag when present, else the Pascal string
 * that terminates the fixed extra region (mask data + blending ranges).
 */
function readLayerName(extra: Uint8Array): string {
  // Walk the extra region: mask data (len-prefixed block), blending
  // ranges (len-prefixed block), then the Pascal name, then 8BIM blocks.
  let p = 0;
  p = skipLengthBlock(extra, p); // mask data
  p = skipLengthBlock(extra, p); // blending ranges
  if (p < extra.length) {
    const pascalLen = extra[p];
    p += 1;
    if (p + pascalLen <= extra.length) {
      const pascalName = decodeLatin1(extra.subarray(p, p + pascalLen));
      // Pad to 4 bytes (Pascal names are 4-byte padded in the extra data).
      p += pascalLen;
      while (p % 4 !== 0 && p < extra.length) p += 1;
      const unicodeName = readUnicodeName(extra, p);
      // `luni` wins when it carries a name; fall back to Pascal.
      return unicodeName !== null ? unicodeName : pascalName;
    }
  }
  // No Pascal name: try a direct `luni` scan of the whole extra block.
  return readUnicodeName(extra, 0) ?? "";
}

/** Skip one uint32-length-prefixed block, returning the next offset. */
function skipLengthBlock(bytes: Uint8Array, pos: number): number {
  if (pos + 4 > bytes.length) return bytes.length;
  const len = readUint32BE(bytes, pos, "psd");
  const next = pos + 4 + len;
  return next > bytes.length ? bytes.length : next;
}

/**
 * Scan `bytes` from `from` for an 8BIM `luni` tag and return its
 * UTF-16BE name, or null when no `luni` tag is present.
 */
function readUnicodeName(bytes: Uint8Array, from: number): string | null {
  let p = from;
  while (p + 12 <= bytes.length) {
    // 8BIM / 8B64 signature.
    if (!(bytes[p] === 0x38 && bytes[p + 1] === 0x42)) break;
    const key = bytes.subarray(p + 4, p + 8);
    if (
      key[0] === 0x6c &&
      key[1] === 0x75 &&
      key[2] === 0x6e &&
      key[3] === 0x69
    ) {
      // `luni`: 4-byte char count + UTF-16BE chars.
      const charCount = readUint32BE(bytes, p + 12, "psd");
      const start = p + 16;
      if (start + charCount * 2 <= bytes.length) {
        return decodeUtf16BE(bytes.subarray(start, start + charCount * 2));
      }
      return "";
    }
    const blockLen = readUint32BE(bytes, p + 8, "psd");
    p += 12 + blockLen;
    if (blockLen % 2 === 1) p += 1;
  }
  return null;
}

/** Decode a byte range as Latin-1 (PSD Pascal names are single-byte). */
function decodeLatin1(bytes: Uint8Array): string {
  let out = "";
  for (let i = 0; i < bytes.length; i++) out += String.fromCharCode(bytes[i]);
  return out.replace(/\0+$/, ""); // strip Pascal-string null terminator padding
}

/** Decode big-endian UTF-16 bytes (the `luni` Unicode layer name tag). */
function decodeUtf16BE(bytes: Uint8Array): string {
  let out = "";
  for (let i = 0; i + 1 < bytes.length; i += 2) {
    out += String.fromCharCode((bytes[i] << 8) | bytes[i + 1]);
  }
  return out.replace(/\0+$/, ""); // strip a trailing null terminator, as Latin-1 names do
}

/** Serialize a PsdDocumentVO back to a Blob (optional/v1-deferred output). */
export async function serializePsdDocument(
  document: PsdDocumentVO,
): Promise<Blob> {
  const json = JSON.stringify(document);
  return new Blob([json], { type: "application/json" });
}
