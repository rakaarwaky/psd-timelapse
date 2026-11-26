/**
 * Compile-time constants for the PSD Timelapse client transport layer.
 *
 * Route templates mirror the live FastAPI surface registered in
 * `surface_api_controller.py` and its sub-controllers. Tuning parameters
 * set the default poll cadence, request timeout, and SSE reconnect interval.
 */

export const API_BASE_URL_DEFAULT = "http://127.0.0.1:8000/api" as const;

// ── Route templates ──────────────────────────────────────
export const ROUTE_HEALTH = "/health" as const;
export const ROUTE_CONFIG = "/config" as const;
export const ROUTE_INSPECT = "/inspect" as const;
export const ROUTE_UPLOAD = "/upload" as const;
export const ROUTE_RENDERS = "/renders" as const;
export const ROUTE_RENDER_DETAIL = "/renders/:run_id" as const;
export const ROUTE_RENDER_PROGRESS = "/renders/:run_id/progress" as const;
export const ROUTE_RENDER_CANCEL = "/renders/:run_id/cancel" as const;
export const ROUTE_RENDER_RETRY = "/renders/:run_id/retry" as const;
export const ROUTE_RENDER_EVENTS = "/renders/:run_id/events" as const;
export const ROUTE_RENDER_VIEW = "/renders/:run_id/view" as const;
export const ROUTE_OUTPUT = "/renders/:run_id/output" as const;
export const ROUTE_OUTPUT_META = "/renders/:run_id/output/meta" as const;

// ── Tuning parameters ────────────────────────────────────
export const POLL_INTERVAL_DEFAULT_MS = 250 as const;
export const TIMEOUT_DEFAULT_MS = 10_000 as const;
export const SSE_RECONNECT_INTERVAL_MS = 1_000 as const;

// ── Auth / CSRF headers ──────────────────────────────────
/**
 * Environment variable holding a bearer token the transport sends as the
 * `Authorization` header on every mutating backend call (inspect, upload,
 * render). Empty by default so the local loopback profile keeps working
 * without configuration; set it when the API is reachable beyond loopback.
 */
export const AUTHORIZATION_HEADER_ENV_VAR = "PSD_API_AUTH_TOKEN" as const;
/** Environment variable holding the CSRF token echoed as `X-CSRF-Token`. */
export const CSRF_TOKEN_ENV_VAR = "PSD_API_CSRF_TOKEN" as const;
/** Header name the backend reads the CSRF token from. */
export const CSRF_HEADER_ENV_VAR = "X-CSRF-Token" as const;
/** Header name the backend reads the bearer token from. */
export const AUTHORIZATION_HEADER_NAME = "Authorization" as const;

// ── Constant category ────────────────────────────────────
export enum ClientConstantKind {
  Route = "route",
  Tuning = "tuning",
}

