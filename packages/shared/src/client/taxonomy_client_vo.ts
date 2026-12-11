/**
 * Domain value objects for the PSD Timelapse client transport layer.
 *
 * Each VO mirrors a Python-side taxonomy type or a field that the
 * dashboard needs to render progress, layer info, and run lifecycle.
 * `PipelineStageVO` values match the live `PipelineStage` StrEnum in
 * `taxonomy_pipeline_state_vo.py`.
 */

import type { LayerPayload } from "./taxonomy_client_response.js";

// ── Pipeline stage ───────────────────────────────────────
export type PipelineStageVO =
  | "idle"
  | "validating"
  | "planning"
  | "animating"
  | "compositing"
  | "encoding"
  | "completed"
  | "failed"
  | "cancelled";

// ── Error value objects ──────────────────────────────────
export interface ErrorCodeVO {
  readonly value: string;
}

export interface MessageVO {
  readonly value: string;
}

export interface BooleanVO {
  readonly value: boolean;
}

export interface StatusCodeVO {
  readonly value: number;
}

export interface StageVO {
  readonly value: string;
}

// ── Cause value object ───────────────────────────────────
export interface CauseVO {
  readonly value: Error;
}

// ── Run identity ─────────────────────────────────────────
export interface RunIdVO {
  readonly value: string;
}

/** Run id accepted either as a VO or a plain string. */
export type RunIdParam = RunIdVO | string;

// ── Client path value objects ────────────────────────────
export interface ClientInputPathVO {
  readonly value: string;
}

export interface ClientOutputPathVO {
  readonly value: string | null;
}

export interface ClientRoutePathVO {
  readonly value: string;
}

// ── Stream options ───────────────────────────────────────
export interface StreamOptions {
  readonly baseUrl?: string;
}

// ── Stream state event ───────────────────────────────────
export interface StateEvent {
  readonly stage: StageVO;
  readonly runId: RunIdVO;
  readonly terminal: BooleanVO;
}

// ── Render execution handle ──────────────────────────────
export interface RenderExecutionHandle {
  readonly runId: RunIdVO;
  readonly state: PipelineStageVO;
  readonly inputPath: ClientInputPathVO;
}

// ── Client operation identity ────────────────────────────
export type ClientOperationVO =
  | "inspect"
  | "inspect_full"
  | "start_render"
  | "check_progress"
  | "fetch_result"
  | "cancel"
  | "retry"
  | "watch_progress"
  | "probe_health"
  | "load_config"
  | "download_output"
  | "list_completed_runs"
  | "upload_file";

// ── Client aggregate execute input/output ────────────────
export interface ClientExecuteInput {
  readonly operation: ClientOperationVO;
  readonly inputPath?: ClientInputPathVO;
  readonly file?: File;
  readonly outputPath?: ClientOutputPathVO;
  readonly runId?: RunIdVO;
  readonly signal?: AbortSignal;
  readonly onStatus?: (
    status: "connecting" | "open" | "closed" | "error",
  ) => void;
  readonly onState?: (state: { stage: string; terminal: boolean }) => void;
  readonly onProgress?: (snapshot: ProgressSnapshotVO) => void;
  readonly onComplete?: (meta: RenderOutputMetaVO) => void;
  readonly onError?: (err: Error) => void;
}

export interface ClientExecuteOutput {
  readonly operation: ClientOperationVO;
  readonly info?: PsdDocumentInfoVO;
  readonly inspectFull?: InspectFullVO;
  readonly handle?: RenderExecutionHandle;
  readonly progress?: ProgressSnapshotVO;
  readonly outputMeta?: RenderOutputMetaVO;
  readonly cancelled?: BooleanVO;
  readonly health?: SystemHealthVO;
  readonly config?: SystemConfigVO;
  readonly download?: RenderDownloadVO;
  readonly completedRuns?: readonly RenderCompletedVO[];
  readonly uploadPath?: ClientUploadPathVO;
  readonly unsubscribe?: () => void;
}

// ── Layer metadata ───────────────────────────────────────
export type LayerClassificationType = string;

export interface LayerBoundsVO {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
}

export interface LayerMetadataVO {
  readonly name: string;
  readonly classification: LayerClassificationType;
  readonly reveal_style: string;
  readonly bounds: LayerBoundsVO;
  readonly visible: boolean;
}

// ── PSD document info ────────────────────────────────────
export interface PsdDocumentInfoVO {
  readonly has_layers: boolean;
  readonly width: number;
  readonly height: number;
  readonly layer_count: number;
  readonly top_level_count: number;
}

// ── Progress ─────────────────────────────────────────────
export interface ProgressSnapshotVO {
  readonly run_id: string;
  readonly stage: PipelineStageVO;
  readonly current: number;
  readonly total: number;
  readonly percent: number;
  readonly message: string;
}

// ── Output metadata ──────────────────────────────────────
export interface RenderOutputMetaVO {
  readonly available: boolean;
  readonly video_path: string | null;
  readonly size_bytes: number | null;
  readonly state: string;
}

// ── System configuration ─────────────────────────────────
export interface SystemConfigVO {
  readonly width: number;
  readonly height: number;
  readonly fps: number;
  readonly codec: string;
  readonly crf: number;
  readonly preset: string;
  readonly pixel_format: string;
  readonly output_dir: string;
  readonly workspace_dir: string;
  readonly cleanup_on_failure: boolean;
}

// ── System health ────────────────────────────────────────
export interface SystemHealthVO {
  readonly status: string;
  readonly state: string;
}

// ── Inspect full ─────────────────────────────────────────
export interface InspectFullVO extends PsdDocumentInfoVO {
  readonly layers: readonly LayerPayload[];
}

// ── Render download ──────────────────────────────────────
export interface RenderDownloadVO {
  readonly blob: Blob;
  readonly filename: string;
  readonly sizeBytes: number;
}

// ── Completed runs listing ───────────────────────────────
export interface RenderCompletedVO {
  readonly runId: string;
  readonly state: string;
  readonly inputPath: string;
  readonly durationSeconds: number | null;
}

// ── Upload path ──────────────────────────────────────────
export interface ClientUploadPathVO {
  readonly value: string;
}
