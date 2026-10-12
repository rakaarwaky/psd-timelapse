/**
 * Wire types for the PSD Timelapse Python API (local profile).
 *
 * Route table (authoritative, reconciled with modules/api):
 *   GET  /api/health                         {status, state}
 *   GET  /api/config                         read-only defaults
 *   POST /api/inspect            {input_path}
 *   POST /api/renders            {input_path, output_path?} -> {run_id, ...}
 *   GET  /api/renders/{id}/progress          {stage, current, total, percent, message}
 *   GET  /api/renders/{id}                   terminal run evidence
 *   POST /api/renders/{id}/cancel            {cancelled}
 *   POST /api/renders/{id}/retry             new run handle
 *   GET  /api/renders/{id}/output/meta       {available, ...}
 *   GET  /api/renders/{id}/output            video/mp4 FileResponse
 *
 * Error payloads are {error: {code, message, stage}}. The dashboard mirrors
 * API state only: states are opaque strings; the terminal set below is the
 * only classification it performs.
 */

export type ApiState = string;

/** Terminal states per PRD glossary: COMPLETED / FAILED / CANCELLED. */
export const TERMINAL_STATES: readonly string[] = [
  "completed",
  "failed",
  "cancelled",
];

export function isTerminalState(state: string | null | undefined): boolean {
  return state != null && TERMINAL_STATES.includes(state.toLowerCase());
}

export function isIdleState(state: string | null | undefined): boolean {
  return state != null && state.toLowerCase() === "idle";
}

/** Structured error body as sent by the API (or synthesized on transport failure). */
export interface ApiErrorBody {
  code: string;
  message: string;
  stage: string;
}

/** Error body plus the HTTP status it arrived with (status 0 = transport failure). */
export interface ApiErrorSignal extends ApiErrorBody {
  status: number;
}

export interface HealthResponse {
  status: string;
  state: ApiState;
}

export interface SystemConfig {
  width: number;
  height: number;
  fps: number;
  codec: string;
  crf: number;
  preset: string;
  pixel_format: string;
  output_dir: string;
  workspace_dir: string;
  cleanup_on_failure: boolean;
}

export interface InspectLayer {
  name: string;
  type?: string;
  visible?: boolean;
}

/** POST /api/inspect response (P1-01). Normalized into InspectView by the client. */
export interface InspectResult {
  valid: boolean;
  input_path: string;
  layer_count: number;
  layers: InspectLayer[];
  /** Validation error reported inside a 2xx response, if any. */
  error?: Partial<ApiErrorBody> | null;
}

/** POST /api/renders and POST /api/renders/{id}/retry response. */
export interface RunHandle {
  run_id: string;
  state: ApiState;
  input_path: string;
}

/** GET /api/renders/{id}/progress response. */
export interface ProgressSnapshot {
  run_id: string;
  stage: ApiState;
  current: number;
  total: number;
  percent: number;
  message: string;
}

/** GET /api/renders/{id} response (terminal evidence). */
export interface RunResult {
  run_id: string;
  state: ApiState;
  input_path: string;
  video_path: string | null;
  scripting_manifest_path: string | null;
  animator_manifest_path: string | null;
  total_frames: number;
  fps: number;
  error: ApiErrorBody | null;
}

/** GET /api/renders/{id}/output/meta response (P1-01). */
export interface OutputMeta {
  available: boolean;
  path?: string | null;
  size_bytes?: number | null;
  /** Alternate spelling of size_bytes; the client uses either. */
  size?: number | null;
  content_type?: string | null;
}

/** POST /api/renders/{id}/cancel response. */
export interface CancelResponse {
  cancelled: boolean;
}

/** Health mirror rendered by the status bar. */
export interface HealthView {
  /** Whether the last /api/health call succeeded. */
  reachable: boolean;
  /** Whether at least one health probe has completed (before that: unknown). */
  checked: boolean;
  /** Controller state as reported by the API, or null when unreachable. */
  state: string | null;
}

/** Inspection result plus the error and pending flag surfaced by the input panel. */
export interface InspectView {
  result: InspectResult | null;
  error: ApiErrorBody | null;
  pending: boolean;
}

export type ToErrorSignalFn = (
  err: unknown,
  fallbackStage?: string,
) => ApiErrorSignal;

export interface DashboardApi {
  health(): Promise<HealthResponse>;
  config(): Promise<SystemConfig>;
  inspect(inputPath: string): Promise<InspectResult>;
  startRender(inputPath: string, outputPath?: string): Promise<RunHandle>;
  progress(runId: string): Promise<ProgressSnapshot>;
  result(runId: string): Promise<RunResult>;
  cancel(runId: string): Promise<CancelResponse>;
  retry(runId: string): Promise<RunHandle>;
  outputMeta(runId: string): Promise<OutputMeta>;
}

export interface DashboardDeps {
  api: DashboardApi;
  baseUrl: string;
  toErrorSignal: ToErrorSignalFn;
}

/**
 * The dashboard controller contract: a single snapshot of API-mirrored state
 * plus the actions that drive it. Components receive it as props; the state
 * hook produces it. Defined in the taxonomy layer so passive surfaces may
 * depend on it without importing the hook.
 */
export interface DashboardController {
  baseUrl: string;
  health: HealthView;
  config: SystemConfig | null;
  inputPath: string;
  outputPath: string;
  inspect: InspectView;
  run: RunHandle | null;
  progress: ProgressSnapshot | null;
  progressWarning: string | null;
  result: RunResult | null;
  outputMeta: OutputMeta | null;
  starting: boolean;
  busyAction: "cancel" | "retry" | null;
  error: ApiErrorBody | null;
  // Derived gates.
  runActive: boolean;
  inspectValid: boolean;
  canStart: boolean;
  startBlockedReason: string | null;
  // Actions.
  setInputPath: (path: string) => void;
  setOutputPath: (path: string) => void;
  inspectPsd: () => Promise<void>;
  start: () => Promise<void>;
  cancel: () => Promise<void>;
  retry: () => Promise<void>;
  refreshOutput: () => Promise<void>;
  dismissError: () => void;
}
