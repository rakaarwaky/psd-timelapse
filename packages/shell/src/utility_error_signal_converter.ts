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
 * `ApiError` instances are recognised structurally (a plain object whose
 * `name` is "ApiError" and which carries a `signal` property matching the
 * full `ApiErrorSignal` shape). A plain JSON envelope cannot forge this
 * shape because the four-field `signal` sub-object is set only by the
 * capabilities layer, not by network responses.
 */
export function toErrorSignal(
  err: unknown,
  fallbackStage = "api",
): ApiErrorSignal {
  const record = isRecord(err) ? err : null;

  // Shape A: an ApiError instance (marker: name + full signal record).
  if (record !== null && isApiErrorSignalLike(record)) {
    const signal = record.signal as ApiErrorSignal;
    return signal;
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
 * Structural marker for the capabilities-layer `ApiError` class.
 * Requires both the `name` marker AND a `signal` sub-object with all four
 * ApiErrorSignal fields — a plain network envelope carries neither.
 */
function isApiErrorSignalLike(value: Record<string, unknown>): boolean {
  if (value.name !== "ApiError") return false;
  const s = value.signal;
  return (
    isRecord(s) &&
    "code" in s &&
    "message" in s &&
    "stage" in s &&
    "status" in s &&
    typeof (s as Record<string, unknown>).code === "string" &&
    typeof (s as Record<string, unknown>).message === "string" &&
    typeof (s as Record<string, unknown>).stage === "string" &&
    typeof (s as Record<string, unknown>).status === "number"
  );
}

function nonBlank(value: unknown): string | null {
  return typeof value === "string" && value.trim() !== "" ? value : null;
}
