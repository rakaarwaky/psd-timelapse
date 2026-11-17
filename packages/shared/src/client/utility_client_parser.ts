/**
 * Stateless parsers for the PSD Timelapse client transport layer.
 *
 * Pure functions that decode SSE chunks, safely parse JSON, and
 * normalize error envelopes. No state, no side-effects (AES404).
 */

import type { ApiErrorEnvelopePayload } from "./taxonomy_client_response.js";

/**
 * Parse one SSE data line into its event name and JSON data.
 * Returns `null` when the chunk is a comment, retry directive, or empty.
 */
export function parseSseChunk(
  chunk: string,
): { event: string; data: unknown; id: string | null } | null {
  let event = "message";
  let data: string | null = null;
  let id: string | null = null;

  for (const line of chunk.split("\n")) {
    if (line.startsWith("event: ")) {
      event = line.slice(7).trim();
    } else if (line.startsWith("data: ")) {
      data = line.slice(6);
    } else if (line.startsWith("id: ")) {
      id = line.slice(4).trim();
    }
  }

  if (data === null) return null;

  const parsed = parseJsonSafely(data);
  return { event, data: parsed ?? data, id };
}

/**
 * Parse a JSON string, returning `null` on failure instead of raising.
 */
export function parseJsonSafely(raw: string): unknown | null {
  try {
    return JSON.parse(raw) as unknown;
  } catch {
    return null;
  }
}

/**
 * Normalize a response body into the standard error envelope shape,
 * returning `null` when the body does not match.
 */
export function normalizeErrorEnvelope(body: unknown): ApiErrorEnvelopePayload | null {
  if (
    typeof body === "object" &&
    body !== null &&
    "error" in body &&
    typeof (body as Record<string, unknown>).error === "object"
  ) {
    const err = (body as Record<string, unknown>).error as Record<string, unknown>;
    if (typeof err.code === "string" && typeof err.message === "string") {
      return body as ApiErrorEnvelopePayload;
    }
  }
  return null;
}
