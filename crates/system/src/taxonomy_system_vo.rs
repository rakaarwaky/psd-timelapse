//! System-layer value objects for configuration, runs, and run evidence.

use std::collections::{BTreeMap, HashMap, VecDeque};
use std::fmt;
use std::sync::Arc;
use std::sync::atomic::AtomicBool;
use std::thread::JoinHandle;
use std::time::{Instant, SystemTime, UNIX_EPOCH};

use chrono::{DateTime, Utc};
use psd_shared::taxonomy_common_error::ConfigurationError;
use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use serde::{Deserialize, Serialize};
use serde_json::{Map, Value};

use crate::taxonomy_system_constant::{
    DEFAULT_CODEC, DEFAULT_CRF, DEFAULT_FRAME_RATE, DEFAULT_OUTPUT_HEIGHT, DEFAULT_OUTPUT_WIDTH,
    DEFAULT_PIXEL_FORMAT, DEFAULT_PRESET,
};
use crate::taxonomy_system_error::{SystemDomainError, SystemErrorCode};

/// Mapping returned by workspace initialization describing created links and `.gitignore` updates.
pub type WorkspaceInitResult = BTreeMap<String, String>;

/// Mutable run-lifecycle fields for one `SystemOrchestrator` instance.
#[derive(Debug)]
pub struct RunState {
    /// Currently executing run identity, if any.
    pub active_run_id: Option<Uuid>,
    /// Most recently started run identity.
    pub last_run_id: Option<Uuid>,
    /// Most recent render request.
    pub last_request: Option<RenderRequestVO>,
    /// Most recent prepared run paths.
    pub last_paths: Option<RunPathsVO>,
    /// Most recent terminal run result.
    pub last_result: Option<RunResultVO>,
    /// Most recent monotonic progress snapshot.
    pub last_snapshot: Option<ProgressSnapshotVO>,
    /// Active worker thread handle.
    pub thread: Option<JoinHandle<()>>,
    /// Current pipeline stage.
    pub state: PipelineStage,
    /// Monotonic timestamp when `budget_stage` started.
    pub stage_started_at: Instant,
    /// Stage currently tracked for timeout budgeting.
    pub budget_stage: Option<PipelineStage>,
    /// FIFO queue of waiting render requests.
    pub queue: VecDeque<QueuedJobVO>,
    /// Terminal results indexed by run identity.
    pub results: HashMap<Uuid, RunResultVO>,
}

impl Default for RunState {
    fn default() -> Self {
        Self {
            active_run_id: None,
            last_run_id: None,
            last_request: None,
            last_paths: None,
            last_result: None,
            last_snapshot: None,
            thread: None,
            state: PipelineStage::Idle,
            stage_started_at: Instant::now(),
            budget_stage: None,
            queue: VecDeque::new(),
            results: HashMap::new(),
        }
    }
}

/// Human-readable string message.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct MessageVO {
    /// Underlying message text.
    pub value: String,
}

impl MessageVO {
    /// Construct a `MessageVO` from any string-like value.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
    }
}

impl fmt::Display for MessageVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}

impl From<&str> for MessageVO {
    fn from(value: &str) -> Self {
        Self::new(value)
    }
}

impl From<String> for MessageVO {
    fn from(value: String) -> Self {
        Self::new(value)
    }
}

/// Timestamp representing a point in time with UTC support.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Timestamp {
    /// Seconds since Unix epoch.
    pub epoch_seconds: f64,
}

impl Timestamp {
    /// Return the current UTC wall-clock time.
    #[must_use]
    pub fn now() -> Self {
        let secs = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs_f64())
            .unwrap_or(0.0);
        Self {
            epoch_seconds: secs,
        }
    }

    /// Construct a `Timestamp` from Unix epoch seconds.
    #[must_use]
    pub const fn from_epoch_seconds(epoch_seconds: f64) -> Self {
        Self { epoch_seconds }
    }

    /// Return the timestamp as an aware UTC `DateTime<Utc>`.
    #[must_use]
    pub fn to_utc(&self) -> DateTime<Utc> {
        let secs = self.epoch_seconds.trunc() as i64;
        let nanos = ((self.epoch_seconds.fract().abs()) * 1_000_000_000.0) as u32;
        DateTime::<Utc>::from_timestamp(secs, nanos.min(999_999_999))
            .unwrap_or(DateTime::<Utc>::UNIX_EPOCH)
    }

    /// Format the timestamp as an ISO-8601 UTC string.
    #[must_use]
    pub fn to_iso8601(&self) -> String {
        self.to_utc().to_rfc3339()
    }
}

/// Pixel dimension value.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct PixelDimension {
    /// Width in pixels.
    pub width: u32,
    /// Height in pixels.
    pub height: u32,
}

impl PixelDimension {
    /// Construct a `PixelDimension`.
    #[must_use]
    pub const fn new(width: u32, height: u32) -> Self {
        Self { width, height }
    }
}

/// Validated video codec identifier.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct CodecVO {
    /// Codec identifier string.
    pub value: String,
}

impl CodecVO {
    /// Construct a validated `CodecVO`.
    ///
    /// # Errors
    ///
    /// Returns `ConfigurationError` when `value` is empty or whitespace-only.
    pub fn new(value: impl Into<String>) -> Result<Self, ConfigurationError> {
        let value = value.into();
        if value.trim().is_empty() {
            return Err(ConfigurationError::new("codec is required"));
        }
        Ok(Self { value })
    }
}

impl Default for CodecVO {
    fn default() -> Self {
        Self {
            value: DEFAULT_CODEC.to_owned(),
        }
    }
}

/// Validated constant-rate-factor value.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct CrfVO {
    /// CRF value.
    pub value: u32,
}

impl CrfVO {
    /// Construct a `CrfVO`.
    #[must_use]
    pub const fn new(value: u32) -> Self {
        Self { value }
    }
}

impl Default for CrfVO {
    fn default() -> Self {
        Self { value: DEFAULT_CRF }
    }
}

/// Validated encoder preset identifier.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct PresetVO {
    /// Preset name.
    pub value: String,
}

impl PresetVO {
    /// Construct a validated `PresetVO`.
    ///
    /// # Errors
    ///
    /// Returns `ConfigurationError` when `value` is empty or whitespace-only.
    pub fn new(value: impl Into<String>) -> Result<Self, ConfigurationError> {
        let value = value.into();
        if value.trim().is_empty() {
            return Err(ConfigurationError::new("preset is required"));
        }
        Ok(Self { value })
    }
}

impl Default for PresetVO {
    fn default() -> Self {
        Self {
            value: DEFAULT_PRESET.to_owned(),
        }
    }
}

/// Validated P0 pixel format.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct PixelFormatVO {
    /// Pixel format string.
    pub value: String,
}

impl PixelFormatVO {
    /// Construct a validated `PixelFormatVO` enforcing the P0 `yuv420p` format.
    ///
    /// # Errors
    ///
    /// Returns `ConfigurationError` when `value` is not `yuv420p`.
    pub fn new(value: impl Into<String>) -> Result<Self, ConfigurationError> {
        let value = value.into();
        if value != DEFAULT_PIXEL_FORMAT {
            return Err(ConfigurationError::new(
                "Unsupported pixel format; only yuv420p is supported",
            ));
        }
        Ok(Self { value })
    }
}

impl Default for PixelFormatVO {
    fn default() -> Self {
        Self {
            value: DEFAULT_PIXEL_FORMAT.to_owned(),
        }
    }
}

/// Validated local output and encoding configuration.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SystemConfigVO {
    /// Certified output frame dimensions.
    pub output_size: PixelDimension,
    /// Certified output frame rate.
    pub frame_rate: FrameRate,
    /// Certified video codec.
    pub codec: CodecVO,
    /// Certified constant rate factor.
    pub crf: CrfVO,
    /// Encoder speed preset.
    pub preset: PresetVO,
    /// Certified pixel format.
    pub pixel_format: PixelFormatVO,
    /// Directory where output videos are written.
    pub output_dir: FilePath,
    /// Directory where per-run manifests and workspaces are stored.
    pub workspace_dir: FilePath,
    /// Whether failed or cancelled runs clean up partial outputs.
    pub cleanup_on_failure: bool,
}

impl SystemConfigVO {
    /// Validate output geometry, encoding settings, and directories.
    ///
    /// # Errors
    ///
    /// Returns `ConfigurationError` if dimensions, frame rate, encoding fields, or directories are invalid.
    pub fn validate(&self) -> Result<(), ConfigurationError> {
        if self.output_size.width == 0 || self.output_size.height == 0 {
            return Err(ConfigurationError::new(
                "output dimensions must be positive",
            ));
        }
        if self.frame_rate.fps <= 0.0 {
            return Err(ConfigurationError::new("frame rate must be positive"));
        }
        if self.codec.value.trim().is_empty() || self.preset.value.trim().is_empty() {
            return Err(ConfigurationError::new("encoding configuration is invalid"));
        }
        if self.pixel_format.value != DEFAULT_PIXEL_FORMAT {
            return Err(ConfigurationError::new(
                "Unsupported pixel format; only yuv420p is supported",
            ));
        }
        if self.output_dir.value.trim().is_empty() || self.workspace_dir.value.trim().is_empty() {
            return Err(ConfigurationError::new(
                "output and workspace directories are required",
            ));
        }
        Ok(())
    }
}

impl Default for SystemConfigVO {
    fn default() -> Self {
        let data_dir = XDGPaths::data_dir().to_string_lossy().into_owned();
        Self {
            output_size: PixelDimension::new(DEFAULT_OUTPUT_WIDTH, DEFAULT_OUTPUT_HEIGHT),
            frame_rate: FrameRate::new(DEFAULT_FRAME_RATE),
            codec: CodecVO::default(),
            crf: CrfVO::default(),
            preset: PresetVO::default(),
            pixel_format: PixelFormatVO::default(),
            output_dir: FilePath::new(data_dir.clone()),
            workspace_dir: FilePath::new(data_dir),
            cleanup_on_failure: true,
        }
    }
}

/// Wall-clock budget for each stage of one run.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct SystemStageTimeouts {
    /// Budget for input/config validation.
    pub validating: Duration,
    /// Budget for scripting/planning.
    pub planning: Duration,
    /// Budget for animation keyframe generation.
    pub animating: Duration,
    /// Budget for scene compositing.
    pub compositing: Duration,
    /// Budget for video encoding and muxing.
    pub encoding: Duration,
}

impl SystemStageTimeouts {
    /// Return the budget for one timed stage, or zero for an untimed one.
    #[must_use]
    pub const fn for_stage(&self, stage: PipelineStage) -> Duration {
        match stage {
            PipelineStage::Validating => self.validating,
            PipelineStage::Planning => self.planning,
            PipelineStage::Animating => self.animating,
            PipelineStage::Compositing => self.compositing,
            PipelineStage::Encoding => self.encoding,
            PipelineStage::Idle
            | PipelineStage::Queued
            | PipelineStage::Completed
            | PipelineStage::Failed
            | PipelineStage::Cancelled => Duration::from_seconds(0.0),
        }
    }

    /// Return the whole-run budget: the sum of the five timed stage budgets.
    #[must_use]
    pub fn total(&self) -> Duration {
        Duration::from_seconds(
            self.validating.seconds
                + self.planning.seconds
                + self.animating.seconds
                + self.compositing.seconds
                + self.encoding.seconds,
        )
    }
}

impl Default for SystemStageTimeouts {
    fn default() -> Self {
        Self {
            validating: Duration::from_seconds(300.0),
            planning: Duration::from_seconds(900.0),
            animating: Duration::from_seconds(900.0),
            compositing: Duration::from_seconds(1800.0),
            encoding: Duration::from_seconds(1800.0),
        }
    }
}

/// One local PSD render request.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RenderRequestVO {
    /// Input `.psd` file path.
    pub input_path: PsdFilePathVO,
    /// Optional explicit output MP4 path or PNG sequence directory.
    pub output_path: Option<FilePath>,
    /// Optional explicit workspace directory.
    pub workspace_path: Option<FilePath>,
    /// Whether to write a PNG frame sequence instead of an MP4.
    pub png_sequence: bool,
    /// Optional raster backend override (`"cpu"`, `"gpu"`, `"auto"`).
    pub raster_backend: Option<String>,
    /// Optional background override (`"black"`, `"white"`, `"gray"`).
    pub background: Option<String>,
}

impl RenderRequestVO {
    /// Construct a validated `RenderRequestVO` for `input_path`.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Validation` when `input_path` is empty or does not end in `.psd`.
    pub fn new(input_path: impl Into<PsdFilePathVO>) -> Result<Self, SystemDomainError> {
        let candidate = Self {
            input_path: input_path.into(),
            output_path: None,
            workspace_path: None,
            png_sequence: false,
            raster_backend: None,
            background: None,
        };
        candidate.validate()?;
        Ok(candidate)
    }

    /// Validate input path and optional background selection.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Validation` if the request violates P0 input rules.
    pub fn validate(&self) -> Result<(), SystemDomainError> {
        let trimmed = self.input_path.value.trim();
        if trimmed.is_empty() {
            return Err(SystemDomainError::Validation(
                "PSD input path is required".into(),
            ));
        }
        if !trimmed.to_ascii_lowercase().ends_with(".psd") {
            return Err(SystemDomainError::Validation(
                "Unsupported input format; only .psd files are supported".into(),
            ));
        }
        if let Some(backend) = &self.raster_backend
            && !matches!(backend.as_str(), "cpu" | "gpu" | "auto")
        {
            return Err(SystemDomainError::Validation(format!(
                "Unknown raster backend {backend:?}; expected cpu, gpu, or auto"
            )));
        }
        if let Some(bg) = &self.background
            && !matches!(bg.as_str(), "black" | "white" | "gray")
        {
            return Err(SystemDomainError::Validation(format!(
                "Unknown background {bg:?}; expected black, white, or gray"
            )));
        }
        Ok(())
    }

    /// Attach an explicit output path.
    #[must_use]
    pub fn with_output_path(mut self, output_path: impl Into<FilePath>) -> Self {
        self.output_path = Some(output_path.into());
        self
    }

    /// Attach an explicit workspace path.
    #[must_use]
    pub fn with_workspace_path(mut self, workspace_path: impl Into<FilePath>) -> Self {
        self.workspace_path = Some(workspace_path.into());
        self
    }

    /// Enable or disable PNG sequence output.
    #[must_use]
    pub const fn with_png_sequence(mut self, png_sequence: bool) -> Self {
        self.png_sequence = png_sequence;
        self
    }

    /// Attach an explicit raster backend override.
    #[must_use]
    pub fn with_raster_backend(mut self, raster_backend: impl Into<String>) -> Self {
        self.raster_backend = Some(raster_backend.into());
        self
    }

    /// Attach a validated background override (`"black"`, `"white"`, or `"gray"`).
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Validation` for unknown background names.
    pub fn with_background(
        mut self,
        background: impl Into<String>,
    ) -> Result<Self, SystemDomainError> {
        self.background = Some(background.into());
        self.validate()?;
        Ok(self)
    }
}

/// Run-level progress snapshot with a monotonic percentage.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ProgressSnapshotVO {
    /// Run identity.
    pub run_id: Uuid,
    /// Downstream stage progress.
    pub progress: PipelineProgress,
    /// Human-readable message.
    pub message: MessageVO,
    /// Monotonic overall percentage in `[0.0, 100.0]`.
    pub overall_percent: f64,
}

impl ProgressSnapshotVO {
    /// Return the bounded run-level percentage.
    #[must_use]
    pub const fn percent(&self) -> f64 {
        self.overall_percent
    }
}

/// Successful artifact values returned by the downstream pipeline.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SystemPipelineResultVO {
    /// Path to the encoded MP4 or PNG sequence directory.
    pub video_path: FilePath,
    /// Path to the generated Scripting manifest.
    pub scripting_manifest_path: FilePath,
    /// Path to the generated Animator manifest.
    pub animator_manifest_path: FilePath,
    /// Total rendered frames.
    pub total_frames: FrameCount,
    /// Output frame rate.
    pub frame_rate: FrameRate,
    /// Whether output is a PNG sequence.
    pub png_sequence: bool,
}

/// Concrete local paths owned by one render run.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RunPathsVO {
    /// Run identity.
    pub run_id: Uuid,
    /// Output MP4 path or PNG sequence directory.
    pub output_path: FilePath,
    /// Run manifest workspace directory.
    pub workspace_path: FilePath,
    /// Per-run JSONL evidence file path.
    pub log_path: FilePath,
}

/// Identity and initial state returned when a run is accepted.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RunHandleVO {
    /// Accepted run identity.
    pub run_id: Uuid,
    /// Initial pipeline stage (`Validating` or `Queued`).
    pub state: PipelineStage,
    /// Input `.psd` path.
    pub input_path: PsdFilePathVO,
    /// Whether the job was placed in the queue behind an active run.
    pub queued: bool,
    /// Prepared output path when started immediately.
    pub output_path: Option<FilePath>,
}

/// Structured primary error context retained for a failed or cancelled run.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RunErrorVO {
    /// Machine-readable error code.
    pub code: SystemErrorCode,
    /// Human-readable error message.
    pub message: MessageVO,
    /// Stage at which the error occurred.
    pub stage: PipelineStage,
}

/// Terminal result and local evidence for one render run.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct RunResultVO {
    /// Run identity.
    pub run_id: Uuid,
    /// Terminal pipeline stage.
    pub state: PipelineStage,
    /// Input `.psd` path.
    pub input_path: PsdFilePathVO,
    /// Produced output path, if completed.
    pub video_path: Option<FilePath>,
    /// Produced Scripting manifest path, if completed.
    pub scripting_manifest_path: Option<FilePath>,
    /// Produced Animator manifest path, if completed.
    pub animator_manifest_path: Option<FilePath>,
    /// Total frames rendered.
    pub total_frames: FrameCount,
    /// Output frame rate.
    pub frame_rate: FrameRate,
    /// Elapsed wall-clock duration.
    pub duration: Duration,
    /// Timestamp when the run started.
    pub started_at: Timestamp,
    /// Timestamp when the run reached a terminal state.
    pub ended_at: Option<Timestamp>,
    /// Structured error context on failure or cancellation.
    pub error: Option<RunErrorVO>,
    /// Paths to per-run JSONL evidence files.
    pub evidence_paths: Vec<FilePath>,
    /// Whether output is a PNG sequence.
    pub png_sequence: bool,
}

impl RunResultVO {
    /// Return whether a successful output may be exposed.
    #[must_use]
    pub const fn completed(&self) -> bool {
        matches!(self.state, PipelineStage::Completed) && self.video_path.is_some()
    }
}

/// Spawn parameters for one background render worker thread.
pub(crate) struct RunThreadSpec {
    pub(crate) run_id: Uuid,
    pub(crate) request: RenderRequestVO,
    pub(crate) paths: RunPathsVO,
    pub(crate) config: SystemConfigVO,
    pub(crate) progress_callback: Option<SystemProgressCallback>,
    pub(crate) cancel_token: Arc<AtomicBool>,
    pub(crate) request_id: String,
}

/// Callback invoked for run-level progress snapshots.
pub type SystemProgressCallback = Arc<dyn Fn(ProgressSnapshotVO) + Send + Sync>;

/// A queued render request waiting for the active job to finish.
#[derive(Clone)]
pub struct QueuedJobVO {
    /// Queued run identity.
    pub run_id: Uuid,
    /// Render request payload.
    pub request: RenderRequestVO,
    /// Optional progress callback.
    pub progress_callback: Option<SystemProgressCallback>,
    /// Enqueue timestamp.
    pub queued_at: Timestamp,
}

impl fmt::Debug for QueuedJobVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("QueuedJobVO")
            .field("run_id", &self.run_id)
            .field("request", &self.request)
            .field(
                "progress_callback",
                &self.progress_callback.as_ref().map(|_| "<callback>"),
            )
            .field("queued_at", &self.queued_at)
            .finish()
    }
}

/// Reduced run view for listing endpoints, covering queued, active, and terminal jobs.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ListRunsItemVO {
    /// Run UUID string.
    pub run_id: String,
    /// Lowercase stage/status string.
    pub state: String,
    /// Input `.psd` path or stem label.
    pub input_path: String,
    /// Elapsed duration in seconds when known.
    pub duration_s: Option<f64>,
    /// Run start or file modification timestamp.
    pub started_at: Option<Timestamp>,
}

/// One line of run evidence under the single shared JSONL envelope (DEVOPS-11).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct RunEvidenceRecordVO {
    /// Run identity.
    pub run_id: Uuid,
    /// Record status (`"progress"`, `"completed"`, `"failed"`, `"cancelled"`, or `"error"`).
    pub status: String,
    /// UTC timestamp.
    pub timestamp: Timestamp,
    /// Pipeline stage string, if applicable.
    pub stage: Option<String>,
    /// Machine-readable error code, if applicable.
    pub error_code: Option<String>,
    /// Human-readable error detail, if applicable.
    pub error_detail: Option<String>,
    /// Elapsed seconds since run evidence opened.
    pub duration: Option<f64>,
    /// Optional correlation request id.
    pub request_id: String,
    /// Additional flat fields merged onto the envelope.
    pub details: BTreeMap<String, Value>,
}

impl RunEvidenceRecordVO {
    /// Serialize this evidence record to a flat JSON object matching the DEVOPS-11 envelope.
    #[must_use]
    pub fn to_json_value(&self) -> Value {
        let mut obj = Map::new();
        obj.insert(
            "timestamp".into(),
            Value::String(self.timestamp.to_iso8601()),
        );
        obj.insert("run_id".into(), Value::String(self.run_id.to_string()));
        obj.insert("status".into(), Value::String(self.status.clone()));
        obj.insert(
            "stage".into(),
            self.stage
                .as_ref()
                .map_or(Value::Null, |s| Value::String(s.clone())),
        );
        obj.insert(
            "error_code".into(),
            self.error_code
                .as_ref()
                .map_or(Value::Null, |s| Value::String(s.clone())),
        );
        obj.insert(
            "error_detail".into(),
            self.error_detail
                .as_ref()
                .map_or(Value::Null, |s| Value::String(s.clone())),
        );
        obj.insert(
            "duration".into(),
            self.duration
                .and_then(serde_json::Number::from_f64)
                .map_or(Value::Null, Value::Number),
        );
        if !self.request_id.is_empty() {
            obj.insert("request_id".into(), Value::String(self.request_id.clone()));
        }
        for (k, v) in &self.details {
            obj.insert(k.clone(), v.clone());
        }
        Value::Object(obj)
    }
}
