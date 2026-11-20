/**
 * Wire response interfaces for the PSD Timelapse client transport layer.
 *
 * Each interface matches the Pydantic response model declared in
 * `surface_api_schema_view.py`. Field names use the snake_case wire
 * format so JSON payloads deserialize without transformation.
 */

import type { PipelineStageVO, LayerBoundsVO } from "./taxonomy_client_vo.js";

// ── Health ───────────────────────────────────────────────
export interface HealthResponsePayload {
  readonly status: string;
  readonly state: string;
}

// ── Config ───────────────────────────────────────────────
export interface ConfigResponsePayload {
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

// ── Inspect ──────────────────────────────────────────────
export interface LayerPayload {
  readonly name: string;
  readonly classification: string;
  readonly reveal_style: string;
  readonly bounds: LayerBoundsVO;
  readonly visible: boolean;
}

export interface InspectResponsePayload {
  readonly valid: boolean;
  readonly summary: Record<string, unknown>;
  readonly layer_count: number;
  readonly layers: readonly LayerPayload[];
}

// ── Run handle ───────────────────────────────────────────
export interface RunHandleResponsePayload {
  readonly run_id: string;
  readonly state: string;
  readonly input_path: string;
}

// ── Progress ─────────────────────────────────────────────
export interface ProgressResponsePayload {
  readonly run_id: string;
  readonly stage: PipelineStageVO;
  readonly current: number;
  readonly total: number;
  readonly percent: number;
  readonly message: string;
}

// ── Run error detail ─────────────────────────────────────
export interface RunErrorDetailPayload {
  readonly code: string;
  readonly message: string;
  readonly stage: string | null;
}

// ── Run result ───────────────────────────────────────────
export interface RunResultResponsePayload {
  readonly run_id: string;
  readonly state: string;
  readonly input_path: string;
  readonly video_path: string | null;
  readonly scripting_manifest_path: string | null;
  readonly animator_manifest_path: string | null;
  readonly total_frames: number;
  readonly fps: number;
  readonly error: RunErrorDetailPayload | null;
}

// ── Cancel ───────────────────────────────────────────────
export interface CancelResponsePayload {
  readonly cancelled: boolean;
}

// ── Completed runs listing ───────────────────────────────
export interface ListRunsItemResponse {
  readonly run_id: string;
  readonly state: string;
  readonly input_path: string;
  readonly duration_s: number | null;
}

// ── Run view ─────────────────────────────────────────────
export interface RunViewResponsePayload {
  readonly run_id: string;
  readonly stage: string;
  readonly progress: number;
  readonly output_path: string | null;
  readonly error: RunErrorDetailPayload | null;
}

// ── Output meta ──────────────────────────────────────────
export interface OutputMetaResponsePayload {
  readonly available: boolean;
  readonly video_path: string | null;
  readonly size_bytes: number | null;
  readonly state: string;
}

// ── Error envelope ───────────────────────────────────────
export interface ApiErrorEnvelopePayload {
  readonly error: {
    readonly code: string;
    readonly message: string;
    readonly stage: string | null;
  };
}

// ── Upload ──────────────────────────────────────────────
export interface UploadFileResponsePayload {
  readonly path: string;
}
