/**
 * HTTP client for the PSD Timelapse Python API (local profile).
 *
 * Targets the reconciled route table only (see taxonomy_shared_api_vo.ts).
 * No pipeline access, no secrets, no browser storage: every value shown in
 * the UI originates from an API response.
 */

import type { DashboardApi } from "../../shared/api/contract_api_client_protocol";
import type {
  ApiErrorSignal,
  CancelResponse,
  HealthResponse,
  InspectLayer,
  InspectResult,
  OutputMeta,
  ProgressSnapshot,
  RunHandle,
  RunResult,
  SystemConfig,
} from "../../shared/api/taxonomy_shared_api_vo";

/** API base from VITE_API_BASE, defaulting to the local API bind. */
export const API_BASE: string = (
  import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export const POLL_INTERVAL_MS = 1000;

/** Error carrying the API's structured {code, message, stage} plus HTTP status. */
export class ApiError extends Error {
  readonly code: string;
  readonly stage: string;
  readonly status: number;

  constructor(signal: ApiErrorSignal) {
    super(signal.message);
    this.name = "ApiError";
    this.code = signal.code;
    this.stage = signal.stage;
    this.status = signal.status;
  }

  get signal(): ApiErrorSignal {
    return {
      code: this.code,
      message: this.message,
      stage: this.stage,
      status: this.status,
    };
  }
}

/** Turn any thrown value (envelope, plain object, Error, non-error) into a signal. */
export function toErrorSignal(
  err: unknown,
  fallbackStage = "api",
): ApiErrorSignal {
  if (err instanceof ApiError) return err.signal;
  if (isRecord(err) && isRecord(err.error)) {
    const { code, message, stage } = err.error;
    return {
      code: nonBlank(code) ?? "API_ERROR",
      message:
        nonBlank(message) ?? "The API returned an error without a message.",
      stage: nonBlank(stage) ?? fallbackStage,
      status: typeof err.status === "number" ? err.status : 0,
    };
  }
  const message = err instanceof Error ? err.message : String(err);
  return {
    code: "API_UNREACHABLE",
    message: nonBlank(message) ?? "The local API could not be reached.",
    stage: fallbackStage,
    status: 0,
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function nonBlank(value: unknown): string | null {
  return typeof value === "string" && value.trim() !== "" ? value : null;
}

async function parseError(
  response: Response,
  fallbackStage: string,
): Promise<ApiError> {
  let body: unknown = null;
  try {
    body = await response.clone().json();
  } catch {
    try {
      body = { detail: await response.text() };
    } catch {
      body = null;
    }
  }
  const record = isRecord(body) ? body : null;
  const envelope = record && isRecord(record.error) ? record.error : null;
  if (envelope) {
    return new ApiError({
      code: nonBlank(envelope.code) ?? `HTTP_${response.status}`,
      message:
        nonBlank(envelope.message) ??
        "The API returned an error without a message.",
      stage: nonBlank(envelope.stage) ?? fallbackStage,
      status: response.status,
    });
  }
  // Non-envelope shapes (e.g. FastAPI {"detail": "..."}) still surface code + message.
  const detail = record
    ? (nonBlank(record.detail) ?? nonBlank(record.message))
    : null;
  return new ApiError({
    code: `HTTP_${response.status}`,
    message:
      detail ??
      `Request failed with status ${response.status} ${response.statusText}`.trim(),
    stage: fallbackStage,
    status: response.status,
  });
}

async function request<T>(
  method: "GET" | "POST",
  path: string,
  body?: unknown,
  stage = "api",
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers:
        body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (err) {
    // fetch rejects on connection failure / CORS / abort: surface as unreachable API.
    throw new ApiError(toErrorSignal(err, stage));
  }
  if (!response.ok) throw await parseError(response, stage);
  if (response.status === 204) return undefined as T;
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError({
      code: "INVALID_RESPONSE",
      message: `API returned non-JSON body for ${method} ${path}.`,
      stage,
      status: response.status,
    });
  }
}

function normalizeInspect(
  raw: Partial<InspectResult>,
  requestedPath: string,
): InspectResult {
  const layersRaw: unknown[] = Array.isArray(raw.layers) ? raw.layers : [];
  const layers: InspectLayer[] = layersRaw.map((layer: unknown) => {
    if (typeof layer === "string") return { name: layer };
    const record = isRecord(layer) ? layer : null;
    return {
      name: record ? (nonBlank(record.name) ?? "unnamed") : String(layer),
      type: record ? (nonBlank(record.type) ?? undefined) : undefined,
      visible:
        record && typeof record.visible === "boolean"
          ? record.visible
          : undefined,
    };
  });
  return {
    valid: raw.valid !== false,
    input_path: nonBlank(raw.input_path) ?? requestedPath,
    layer_count:
      typeof raw.layer_count === "number" ? raw.layer_count : layers.length,
    layers,
    error: raw.error ?? null,
  };
}

export class ApiClient implements DashboardApi {
  // baseUrl is accepted for DI / testability; request() uses the module-level API_BASE.
  constructor(readonly baseUrl: string = API_BASE) {}

  health = (): Promise<HealthResponse> =>
    request<HealthResponse>("GET", "/api/health", undefined, "health");

  config = (): Promise<SystemConfig> =>
    request<SystemConfig>("GET", "/api/config", undefined, "config");

  inspect = async (inputPath: string): Promise<InspectResult> => {
    const raw = await request<Partial<InspectResult>>(
      "POST",
      "/api/inspect",
      { input_path: inputPath },
      "inspect",
    );
    return normalizeInspect(raw, inputPath);
  };

  startRender = (
    inputPath: string,
    outputPath?: string,
  ): Promise<RunHandle> =>
    request<RunHandle>(
      "POST",
      "/api/renders",
      outputPath
        ? { input_path: inputPath, output_path: outputPath }
        : { input_path: inputPath },
      "start",
    );

  progress = (runId: string): Promise<ProgressSnapshot> =>
    request<ProgressSnapshot>(
      "GET",
      `/api/renders/${encodeURIComponent(runId)}/progress`,
      undefined,
      "progress",
    );

  result = (runId: string): Promise<RunResult> =>
    request<RunResult>(
      "GET",
      `/api/renders/${encodeURIComponent(runId)}`,
      undefined,
      "result",
    );

  cancel = (runId: string): Promise<CancelResponse> =>
    request<CancelResponse>(
      "POST",
      `/api/renders/${encodeURIComponent(runId)}/cancel`,
      undefined,
      "cancel",
    );

  retry = (runId: string): Promise<RunHandle> =>
    request<RunHandle>(
      "POST",
      `/api/renders/${encodeURIComponent(runId)}/retry`,
      undefined,
      "retry",
    );

  outputMeta = (runId: string): Promise<OutputMeta> =>
    request<OutputMeta>(
      "GET",
      `/api/renders/${encodeURIComponent(runId)}/output/meta`,
      undefined,
      "output",
    );
}

export const api = new ApiClient();

/** Direct download URL for the MP4 (browser navigation, not fetch). */
export function outputUrl(runId: string): string {
  return `${API_BASE}/api/renders/${encodeURIComponent(runId)}/output`;
}
