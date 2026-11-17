/**
 * Client transport error taxonomy for the PSD Timelapse web UI.
 *
 * `ClientError` is the base; specialized sub-classes carry the transport
 * context the dashboard needs to decide between retry, display, and
 * reconnect paths. Every error carries a `retryable` flag so consumers
 * never inspect status codes to decide retry eligibility.
 */

// ── Base ─────────────────────────────────────────────────
export class ClientError extends Error {
  readonly code: string;
  readonly retryable: boolean;
  readonly status?: number;

  constructor(
    message: string,
    code = "CLIENT_ERROR",
    retryable = false,
    status?: number,
    cause?: unknown,
  ) {
    super(message, cause !== undefined ? { cause } : undefined);
    this.name = "ClientError";
    this.code = code;
    this.retryable = retryable;
    this.status = status;
  }
}

// ── Transport ────────────────────────────────────────────
export class ApiTransportError extends ClientError {
  readonly stage?: string;

  constructor(
    message: string,
    code: string,
    status: number,
    retryable?: boolean,
    stage?: string,
    cause?: unknown,
  ) {
    super(
      message,
      code,
      retryable !== undefined ? retryable : status >= 500,
      status,
      cause,
    );
    this.name = "ApiTransportError";
    this.stage = stage;
  }
}

// ── Network ──────────────────────────────────────────────
export class NetworkConnectionError extends ClientError {
  constructor(message: string, cause?: unknown) {
    super(message, "NETWORK_CONNECTION_ERROR", true, undefined, cause);
    this.name = "NetworkConnectionError";
  }
}

// ── SSE stream ───────────────────────────────────────────
export class ServerStreamError extends ClientError {
  constructor(message: string, cause?: unknown) {
    super(message, "STREAM_ERROR", true, undefined, cause);
    this.name = "ServerStreamError";
  }
}
