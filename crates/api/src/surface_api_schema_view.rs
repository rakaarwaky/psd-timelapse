//! Typed OpenAPI contract for the local PSD Timelapse API surface.
//!
//! Every JSON route answers with one of these schemas so `/openapi.json`
//! documents the exact wire contract consumed by the dashboard. Declares shapes
//! only; payload mapping lives in `surface_api_response_view`.

use serde::{Deserialize, Serialize};
use utoipa::ToSchema;

/// Inner fields of the dashboard error envelope.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct ErrorDetail {
    /// Machine-readable transport or controller code.
    pub code: String,
    /// Human-readable failure detail.
    pub message: String,
    /// Pipeline stage the failure was raised in, when known.
    pub stage: Option<String>,
}

/// The one error envelope every route answers with.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct ErrorResponse {
    /// Structured error detail.
    pub error: ErrorDetail,
}

/// Service liveness plus the controller's current stage.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct HealthResponse {
    /// Service status (`"ok"`).
    pub status: String,
    /// Current controller stage.
    pub state: String,
}

/// Validated local configuration, including the locked output spec.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct ConfigResponse {
    /// Output frame width in pixels.
    pub width: u32,
    /// Output frame height in pixels.
    pub height: u32,
    /// Output frame rate in frames per second.
    pub fps: f64,
    /// Video codec identifier.
    pub codec: String,
    /// Constant rate factor.
    pub crf: u32,
    /// Encoder preset.
    pub preset: String,
    /// Pixel format.
    pub pixel_format: String,
    /// Output directory path.
    pub output_dir: String,
    /// Workspace directory path.
    pub workspace_dir: String,
    /// Whether failed/cancelled runs clean up partial outputs.
    pub cleanup_on_failure: bool,
}

/// Login credentials accepted by `/api/auth/login`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct LoginRequest {
    /// Login username.
    pub username: String,
    /// Plaintext password to verify.
    pub password: String,
}

/// Bearer token response returned by `/api/auth/login`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct LoginResponse {
    /// Bearer token unlocking mutating routes.
    pub token: String,
    /// Token type (`"bearer"`).
    pub token_type: String,
}

/// Local PSD render request accepted by `POST /api/renders`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct StartRenderRequest {
    /// Path to the input `.psd` file.
    pub input_path: String,
    /// Optional local MP4 output path.
    pub output_path: Option<String>,
}

/// Local PSD inspection request accepted by `POST /api/inspect`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct InspectRequest {
    /// Path to the local `.psd` file.
    pub input_path: String,
}

/// One accepted render and the identity used to poll it.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct RunHandleResponse {
    /// Run UUID string.
    pub run_id: String,
    /// Initial pipeline stage.
    pub state: String,
    /// Input `.psd` path.
    pub input_path: String,
}

/// Whether a cancellation was pending for the addressed run.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct CancelResponse {
    /// True when cancellation was requested.
    pub cancelled: bool,
}

/// One monotonic progress snapshot of a run.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct ProgressResponse {
    /// Run UUID string.
    pub run_id: String,
    /// Active pipeline stage.
    pub stage: String,
    /// Completed units in stage.
    pub current: u64,
    /// Total units in stage.
    pub total: u64,
    /// Overall percentage `[0.0, 100.0]`.
    pub percent: f64,
    /// Status message.
    pub message: String,
}

/// Terminal run evidence error detail.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct RunErrorDetail {
    /// Controller error code.
    pub code: String,
    /// Human-readable error message.
    pub message: String,
    /// Stage where the error occurred.
    pub stage: Option<String>,
}

/// Terminal evidence for one run, artifact paths included.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct RunResultResponse {
    /// Run UUID string.
    pub run_id: String,
    /// Terminal pipeline stage.
    pub state: String,
    /// Input `.psd` path.
    pub input_path: String,
    /// Output MP4 path when completed.
    pub video_path: Option<String>,
    /// Scripting manifest path when completed.
    pub scripting_manifest_path: Option<String>,
    /// Animator manifest path when completed.
    pub animator_manifest_path: Option<String>,
    /// Total rendered frames.
    pub total_frames: u64,
    /// Output frame rate.
    pub fps: f64,
    /// Structured error when failed or cancelled.
    pub error: Option<RunErrorDetail>,
}

/// One polled view of a run: where it is and what it produced.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct RunViewResponse {
    /// Run UUID string.
    pub run_id: String,
    /// Current or terminal stage.
    pub stage: String,
    /// Monotonic progress percentage.
    pub progress: f64,
    /// Output MP4 path (`null` until completed).
    pub output_path: Option<String>,
    /// Structured error (`null` until stopped with one).
    pub error: Option<RunErrorDetail>,
}

/// One terminal run in the listing response.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct ListRunsItemResponse {
    /// Run UUID string.
    pub run_id: String,
    /// Run stage/state string.
    pub state: String,
    /// Input `.psd` path.
    pub input_path: String,
    /// Elapsed duration in seconds.
    pub duration_s: Option<f64>,
}

/// Completed/terminal runs, newest first.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct RunListResponse {
    /// Listed run items.
    pub items: Vec<ListRunsItemResponse>,
}

/// Download availability for one run's output artifact.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct OutputMetaResponse {
    /// True when the MP4 exists on disk for a completed run.
    pub available: bool,
    /// Declared video path when completed.
    pub video_path: Option<String>,
    /// File size in bytes when available on disk.
    pub size_bytes: Option<u64>,
    /// Run state string.
    pub state: String,
}

/// Canvas bounds for an inspected layer.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct InspectBoundsResponse {
    /// Left coordinate.
    pub x: f64,
    /// Top coordinate.
    pub y: f64,
    /// Width in pixels.
    pub width: f64,
    /// Height in pixels.
    pub height: f64,
}

/// One inspected layer with its classification and canvas bounds.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct InspectLayerResponse {
    /// Layer display name.
    pub name: String,
    /// Classification category.
    pub classification: String,
    /// Reveal style (`"none"`, `"brush"`, `"drag"`).
    pub reveal_style: String,
    /// Canvas bounds.
    pub bounds: InspectBoundsResponse,
    /// PSD visibility toggle.
    pub visible: bool,
}

/// Document-level summary from PSD inspection.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct InspectSummaryResponse {
    /// Whether the PSD contains at least one layer.
    pub has_layers: bool,
    /// Canvas width in pixels.
    pub width: i64,
    /// Canvas height in pixels.
    pub height: i64,
    /// Total layer count.
    pub layer_count: usize,
    /// Top-level layer count.
    pub top_level_count: usize,
}

/// Scripting's verdict on a local PSD, without starting a render.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, ToSchema)]
pub struct InspectResponse {
    /// Always `true` when inspection succeeded.
    pub valid: bool,
    /// Document summary.
    pub summary: InspectSummaryResponse,
    /// Number of inspected layers.
    pub layer_count: usize,
    /// Inspected layer list.
    pub layers: Vec<InspectLayerResponse>,
}

/// Server-side path of the uploaded PSD.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, ToSchema)]
pub struct UploadResponse {
    /// Workspace-relative upload path (`uploads/<uuid>.psd`), usable verbatim
    /// as `input_path` on the next `start_render` / `inspect` call.
    pub path: String,
}

/// Marker schema for `multipart/form-data` request body in `POST /api/upload`.
/// The actual field is `file` (PSD file, max 500 MiB).
#[derive(Debug, Clone, Serialize, Deserialize, ToSchema)]
pub struct MultipartUploadRequest;
