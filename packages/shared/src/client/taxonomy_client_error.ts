/**
 * Client transport error taxonomy for the PSD Timelapse web UI.
 *
 * `ClientError` is the base; specialized sub-classes carry the transport
 * context the dashboard needs to decide between retry, display, and
 * reconnect paths. Every error carries a `retryable` flag so consumers
 * never inspect status codes to decide retry eligibility.
 */

// ── Base ─────────────────────────────────────────────────
export class ClientError {
  readonly name: string = "ClientError";
  readonly code: string;
  readonly message: string;
  readonly retryable: boolean;
  readonly status: number | null;
  readonly cause: unknown;

  constructor(opts: {
    code: string;
    message: string;
    retryable?: boolean;
    status?: number | null;
    cause?: unknown;
  }) {
    this.code = opts.code;
    this.message = opts.message;
    this.retryable = opts.retryable ?? false;
    this.status = opts.status ?? null;
    this.cause = opts.cause ?? null;
  }
}

// ── Transport ────────────────────────────────────────────
export class ApiTransportError extends ClientError {
  override readonly name: string = "ApiTransportError";

  constructor(opts: {
    code: string;
    message: string;
    status: number;
    retryable?: boolean;
    cause?: unknown;
  }) {
    super({
      code: opts.code,
      message: opts.message,
      status: opts.status,
      retryable: opts.retryable ?? opts.status >= 500,
      cause: opts.cause,
    });
  }
}

// ── Network ──────────────────────────────────────────────
export class NetworkConnectionError extends ClientError {
  override readonly name: string = "NetworkConnectionError";

  constructor(opts: { message: string; cause?: unknown }) {
    super({
      code: "NETWORK_ERROR",
      message: opts.message,
      retryable: true,
      status: null,
      cause: opts.cause,
    });
  }
}

// ── SSE stream ───────────────────────────────────────────
export class ServerStreamError extends ClientError {
  override readonly name: string = "ServerStreamError";

  constructor(opts: { message: string; cause?: unknown }) {
    super({
      code: "STREAM_ERROR",
      message: opts.message,
      retryable: true,
      status: null,
      cause: opts.cause,
    });
  }
}
