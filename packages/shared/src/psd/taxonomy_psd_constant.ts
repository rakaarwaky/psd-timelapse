/**
 * Compile-time constants for the PSD Timelapse psd feature.
 *
 * Tuning parameters set the default maximum file size, maximum layer
 * count, and the PSD magic-byte signature ("8BPS").
 *
 * AES401 taxonomy role — constants are compile-time only; no
 * business rules, no cross-layer imports.
 */

// ── Magic bytes ────────────────────────────────────────────

export const PSD_MAGIC_BYTES = new Uint8Array([0x38, 0x42, 0x50, 0x53]); // "8BPS"

// ── Tuning parameters ──────────────────────────────────────

export const MAX_PSD_FILE_SIZE_BYTES = 500_000_000; // 500 MB
export const MAX_LAYER_COUNT = 10_000;

// ── Constant category ──────────────────────────────────────

export enum PsdConstantKind {
  MagicBytes = "magic_bytes",
  Tuning = "tuning",
}
