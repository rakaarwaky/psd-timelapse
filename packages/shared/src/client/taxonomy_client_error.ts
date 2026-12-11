/**
 * Client transport error taxonomy for the PSD Timelapse web UI.
 *
 * `ClientError` is the base; specialized sub-classes carry the transport
 * context the dashboard needs to decide between retry, display, and
 * reconnect paths. Every error carries a `retryable` flag so consumers
 * never inspect status codes to decide retry eligibility.
 */

import type {
  BooleanVO,
  CauseVO,
  ErrorCodeVO,
  MessageVO,
  StatusCodeVO,
  StageVO,
} from "./taxonomy_client_vo.js";

// ── Base ─────────────────────────────────────────────────
export class ClientError extends Error {
  readonly code: ErrorCodeVO;
  readonly retryable: BooleanVO;
  readonly status?: StatusCodeVO;

  constructor(
    message: MessageVO,
    code: ErrorCodeVO = { value: "CLIENT_ERROR" },
    retryable: BooleanVO = { value: false },
    status?: StatusCodeVO,
    cause?: CauseVO,
  ) {
    super(
      message.value,
      cause !== undefined ? { cause: cause.value } : undefined,
    );
    this.name = "ClientError";
    this.code = code;
    this.retryable = retryable;
    this.status = status;
  }
}

// ── Transport ────────────────────────────────────────────
export class ApiTransportError extends ClientError {
  readonly stage?: StageVO;

  constructor(
    message: MessageVO,
    code: ErrorCodeVO,
    status: StatusCodeVO,
    retryable?: BooleanVO,
    stage?: StageVO,
    cause?: CauseVO,
  ) {
    super(
      message,
      code,
      retryable !== undefined ? retryable : { value: status.value >= 500 },
      status,
      cause,
    );
    this.name = "ApiTransportError";
    this.stage = stage;
  }
}

// ── Network ──────────────────────────────────────────────
export class NetworkConnectionError extends ClientError {
  constructor(message: MessageVO, cause?: CauseVO) {
    super(
      message,
      { value: "NETWORK_CONNECTION_ERROR" },
      { value: true },
      undefined,
      cause,
    );
    this.name = "NetworkConnectionError";
  }
}

// ── SSE stream ───────────────────────────────────────────
export class ServerStreamError extends ClientError {
  constructor(message: MessageVO, cause?: CauseVO) {
    super(
      message,
      { value: "STREAM_ERROR" },
      { value: true },
      undefined,
      cause,
    );
    this.name = "ServerStreamError";
  }
}
