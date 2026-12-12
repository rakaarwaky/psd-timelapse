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

import type {
  PsdErrorCauseVO,
  PsdErrorCodeVO,
  PsdErrorMessageVO,
  PsdErrorRetryableVO,
  PsdErrorStatusVO,
} from "./taxonomy_psd_vo.js";

// ── Base ───────────────────────────────────────────────────

export class PsdError extends Error {
  readonly code: PsdErrorCodeVO;
  readonly retryable: PsdErrorRetryableVO;
  readonly status?: PsdErrorStatusVO;

  constructor(
    message: PsdErrorMessageVO,
    code: PsdErrorCodeVO = { value: "PSD_ERROR" },
    retryable: PsdErrorRetryableVO = { value: false },
    status?: PsdErrorStatusVO,
    cause?: PsdErrorCauseVO,
  ) {
    super(
      message.value,
      cause?.value !== undefined ? { cause: cause.value } : undefined,
    );
    this.name = "PsdError";
    this.code = code;
    this.retryable = retryable;
    this.status = status;
  }
}

// ── Parse ──────────────────────────────────────────────────

export class PsdParseError extends PsdError {
  constructor(
    message: PsdErrorMessageVO,
    code: PsdErrorCodeVO = { value: "PSD_PARSE_ERROR" },
    cause?: PsdErrorCauseVO,
  ) {
    super(message, code, { value: false }, undefined, cause);
    this.name = "PsdParseError";
  }
}

// ── Validation ─────────────────────────────────────────────

export class PsdValidationError extends PsdError {
  constructor(
    message: PsdErrorMessageVO,
    code: PsdErrorCodeVO = { value: "PSD_VALIDATION_ERROR" },
    cause?: PsdErrorCauseVO,
  ) {
    super(message, code, { value: false }, undefined, cause);
    this.name = "PsdValidationError";
  }
}
