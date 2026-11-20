/**
 * Error taxonomy for the PSD Timelapse psd feature.
 *
 * Mirrors the Python-side PsdParseError / PsdValidationError naming
 * (modules/shared/src/scripting/taxonomy_scripting_error.py) for
 * cross-stack consistency. Every error carries a `code` and a
 * `retryable` flag so consumers never inspect status codes to decide
 * retry eligibility.
 *
 * AES401 taxonomy role — errors use VOs/constants instead of
 * primitives; no business rules, no cross-layer imports.
 */

// ── Base ───────────────────────────────────────────────────

export class PsdError extends Error {
  readonly code: string;
  readonly retryable: boolean;
  readonly status?: number;

  constructor(
    message: string,
    code: string = "PSD_ERROR",
    retryable: boolean = false,
    status?: number,
    cause?: Error,
  ) {
    super(message, cause !== undefined ? { cause } : undefined);
    this.name = "PsdError";
    this.code = code;
    this.retryable = retryable;
    this.status = status;
  }
}

// ── Parse ──────────────────────────────────────────────────

export class PsdParseError extends PsdError {
  constructor(message: string, code: string = "PSD_PARSE_ERROR", cause?: Error) {
    super(message, code, false, undefined, cause);
    this.name = "PsdParseError";
  }
}

// ── Validation ─────────────────────────────────────────────

export class PsdValidationError extends PsdError {
  constructor(message: string, code: string = "PSD_VALIDATION_ERROR", cause?: Error) {
    super(message, code, false, undefined, cause);
    this.name = "PsdValidationError";
  }
}
