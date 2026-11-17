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
export const ROUTE_RENDERS = "/renders" as const;
export const ROUTE_RENDER_DETAIL = "/renders/:runId" as const;
export const ROUTE_RENDER_PROGRESS = "/renders/:runId/progress" as const;
export const ROUTE_RENDER_CANCEL = "/renders/:runId/cancel" as const;
export const ROUTE_RENDER_RETRY = "/renders/:runId/retry" as const;
export const ROUTE_RENDER_EVENTS = "/renders/:runId/events" as const;
export const ROUTE_RENDER_VIEW = "/renders/:runId/view" as const;
export const ROUTE_OUTPUT = "/renders/:runId/output" as const;
export const ROUTE_OUTPUT_META = "/renders/:runId/output/meta" as const;

// ── Tuning parameters ────────────────────────────────────
export const POLL_INTERVAL_DEFAULT_MS = 250 as const;
export const TIMEOUT_DEFAULT_MS = 10_000 as const;
export const SSE_RECONNECT_INTERVAL_MS = 1_000 as const;

