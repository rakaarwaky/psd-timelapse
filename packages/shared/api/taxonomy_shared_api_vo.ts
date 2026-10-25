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
 * API state only: states are opaque strings; the terminal set is the only
 * classification it performs.
 */

/**
 * Terminal / idle state sets per PRD glossary. Defined in Taxonomy so both
 * contracts and capabilities may classify `ApiState` strings without crossing
 * into each other.
 */
import { TERMINAL_STATES, IDLE_STATE } from "./taxonomy_shared_state_constant";

export type ApiState = string;

/** One of the terminal API states: completed, failed, cancelled. */
export type TerminalState = (typeof TERMINAL_STATES)[number];

/** Terminal states per PRD glossary. */
export const terminalStates: readonly TerminalState[] = TERMINAL_STATES;

/** Idle state per PRD glossary. */
export const idleState: TerminalState = IDLE_STATE;

/** Branded Value Objects for contract method signatures — primitives are
 *  forbidden at layer boundaries per AES402. */
export type InputPath = string & { readonly __brand: "InputPath" };
export type RunId = string & { readonly __brand: "RunId" };
export type OutputPath = string & { readonly __brand: "OutputPath" };
export type FilePath = string & { readonly __brand: "FilePath" };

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

/**
 * DashboardSnapshot view-model VO.
 * A UI view-model data concept defined in Taxonomy to allow passive
 * surfaces to type their props against pure data without importing Contract.
 * Contains only data fields; zero functions or action methods.
 */
export interface DashboardSnapshot {
  readonly baseUrl: string;
  readonly health: HealthView;
  readonly config: SystemConfig | null;
  readonly inputPath: string;
  readonly outputPath: string;
  readonly inspect: InspectView;
  readonly run: RunHandle | null;
  readonly progress: ProgressSnapshot | null;
  readonly progressWarning: string | null;
  readonly result: RunResult | null;
  readonly outputMeta: OutputMeta | null;
  readonly starting: boolean;
  readonly busyAction: "cancel" | "retry" | null;
  readonly error: ApiErrorBody | null;
  readonly runActive: boolean;
  readonly inspectValid: boolean;
  readonly canStart: boolean;
  readonly startBlockedReason: string | null;
}

/**
 * Structural lifecycle interface for the dashboard orchestrator.
 * Defined in Taxonomy so the Utility-surface React hook (role: hook) can
 * import it without crossing into the Contract layer (§10).
 * The Agent orchestrator implements both DashboardController (Contract
 * aggregate) and this structural interface; the composition root passes the
 * concrete instance to the hook.
 */
export interface DashboardOrchestratorLifecycle {
  startPolling(): void;
  stopPolling(): void;
  subscribe(fn: () => void): () => void;
}
