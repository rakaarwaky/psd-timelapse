/**
 * Error-signal conversion utility.
 *
 * Pure, stateless helper that normalises thrown values (API error envelopes,
 * Error instances, plain objects, unknowns) into the structured
 * `ApiErrorSignal` carriers. Lives in its own utility file so capabilities
 * files do not import from each other (AES403).
 */

import type { ApiErrorSignal } from "../../shared/api/taxonomy_shared_api_vo";

/** Block 1: Struct/class definitions — data types and error carriers. */

/**
 * Turn any thrown value (envelope, plain object, Error, non-error) into a
 * signal. `fallbackStage` defaults to "api" when the value carries no stage.
 *
 * The capabilities-layer `ApiError` class exposes a `signal` getter that
 * returns its own `ApiErrorSignal`. This utility detects it structurally
 * (without importing the class) by checking the marker shape.
 */
export function toErrorSignal(
  err: unknown,
  fallbackStage = "api",
): ApiErrorSignal {
  const record = isRecord(err) ? err : null;

  // Shape A: an ApiError instance (marker: name === "ApiError" + signal getter).
  if (record !== null && isApiErrorMarker(record)) {
    const signal = (record as unknown as { signal: ApiErrorSignal }).signal;
    if (isApiErrorSignal(signal)) return signal;
  }

  // Shape B: a raw envelope {error: {code, message, stage}} with an HTTP status.
  if (record !== null) {
    const errorBody = isRecord(record.error) ? record.error : null;
    if (errorBody !== null) {
      const { code, message, stage } = errorBody;
      return {
        code: nonBlank(code) ?? "API_ERROR",
        message:
          nonBlank(message) ?? "The API returned an error without a message.",
        stage: nonBlank(stage) ?? fallbackStage,
        status:
          typeof record.status === "number" ? (record.status as number) : 0,
      };
    }
  }

  // Shape C: any other thrown value.
  const message = err instanceof Error ? err.message : String(err);
  return {
    code: "API_UNREACHABLE",
    message: nonBlank(message) ?? "The local API could not be reached.",
    stage: fallbackStage,
    status: 0,
  };
}

/** Block 3: Constructors, Std Traits, Helpers — pure utility functions. */

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/**
 * Marker check: the capabilities-layer `ApiError` carries a `signal`
 * getter that returns a full `ApiErrorSignal` record. We check for the
 * presence of all four signal fields to avoid a false positive on plain
 * objects.
 */
function isApiErrorMarker(value: Record<string, unknown>): boolean {
  const s = value.signal;
  return (
    value.name === "ApiError" &&
    isApiErrorSignal(s as ApiErrorSignal | undefined)
  );
}

function isApiErrorSignal(value: ApiErrorSignal | undefined): boolean {
  if (value === undefined || value === null || typeof value !== "object")
    return false;
  return (
    "code" in value &&
    "message" in value &&
    "stage" in value &&
    "status" in value
  );
}

function nonBlank(value: unknown): string | null {
  return typeof value === "string" && value.trim() !== "" ? value : null;
}
