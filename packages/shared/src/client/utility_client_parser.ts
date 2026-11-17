/**
 * Stateless parsers for the PSD Timelapse client transport layer.
 *
 * Pure functions that decode SSE chunks, safely parse JSON, and
 * normalize error envelopes. No state, no side-effects (AES404).
 */

import { ApiTransportError } from "./taxonomy_client_error.js";

/**
 * Parse an SSE chunk into individual event frames.
 * Splits on blank-line boundaries and extracts event, data, and id fields.
 * Multiple consecutive `data:` lines in the same frame are concatenated with "\n".
 * Comment lines (starting with ":") and retry directives are ignored.
 */
export function parseSseChunk(
  chunk: string,
): Array<{ event?: string; data: string; id?: string }> {
  if (!chunk || !chunk.trim()) return [];

  const rawFrames = chunk.split(/\r?\n\r?\n/);
  const events: Array<{ event?: string; data: string; id?: string }> = [];

  for (const rawFrame of rawFrames) {
    if (!rawFrame.trim()) continue;

    let event: string | undefined;
    let id: string | undefined;
    const dataLines: string[] = [];

    const lines = rawFrame.split(/\r?\n/);
    for (const line of lines) {
      if (line.startsWith(":")) {
        // Comment line - ignore
        continue;
      }
      if (line.startsWith("retry:")) {
        // Retry directive - handled upstream
        continue;
      }
      if (line.startsWith("event:")) {
        let val = line.slice(6);
        if (val.startsWith(" ")) val = val.slice(1);
        event = val.trim();
      } else if (line.startsWith("data:")) {
        let val = line.slice(5);
        if (val.startsWith(" ")) val = val.slice(1);
        dataLines.push(val);
      } else if (line.startsWith("id:")) {
        let val = line.slice(3);
        if (val.startsWith(" ")) val = val.slice(1);
        id = val.trim();
      }
    }

    if (dataLines.length > 0) {
      const frameObj: { event?: string; data: string; id?: string } = {
        data: dataLines.join("\n"),
      };
      if (event !== undefined) frameObj.event = event;
      if (id !== undefined) frameObj.id = id;
      events.push(frameObj);
    }
  }

  return events;
}

/**
 * Parse a JSON string safely, returning a fallback on failure instead of throwing.
 */
export function parseJsonSafely<T = unknown>(text: string, fallback: T = null as unknown as T): T {
  try {
    return JSON.parse(text) as T;
  } catch {
    return fallback;
  }
}

/**
 * Unwraps the backend's nested `{error:{code,message,stage?}}` envelope into
 * an `ApiTransportError` with retryability derived from HTTP status:
 * - 408, 425, 429, or 5xx: retryable = true
 * - 409: retryable = true only when code === "ACTIVE_JOB_CONFLICT"
 * - 400, 404, 422, and other 4xx: retryable = false
 */
export function normalizeErrorEnvelope(status: number, json: unknown): ApiTransportError {
  let code = `HTTP_${status}`;
  let message = `Request failed with status ${status}`;
  let stage: string | undefined;

  if (typeof json === "object" && json !== null && "error" in json) {
    const err = (json as Record<string, unknown>).error;
    if (typeof err === "object" && err !== null) {
      const errObj = err as Record<string, unknown>;
      if (typeof errObj.code === "string") code = errObj.code;
      if (typeof errObj.message === "string") message = errObj.message;
      if (typeof errObj.stage === "string") stage = errObj.stage;
    }
  }

  let retryable: boolean;
  if (status === 408 || status === 425 || status === 429 || status >= 500) {
    retryable = true;
  } else if (status === 409) {
    retryable = code === "ACTIVE_JOB_CONFLICT";
  } else {
    retryable = false;
  }

  return new ApiTransportError(message, code, status, retryable, stage);
}
