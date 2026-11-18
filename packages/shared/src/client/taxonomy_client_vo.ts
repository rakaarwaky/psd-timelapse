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

// ── Run identity ─────────────────────────────────────────
export interface RunIdVO {
  readonly value: string;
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
