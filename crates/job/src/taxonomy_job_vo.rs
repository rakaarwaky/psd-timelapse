//! `psd-job` — Job value objects for the taxonomy layer.
//!
//! AES701: pure value objects, immutable, no I/O.
//! Public/domain fields avoid raw primitives; use other VOs.

use std::fmt;

use serde::{Deserialize, Serialize};

use psd_shared::taxonomy_common_vo::Uuid as SharedUuid;

use crate::taxonomy_job_error::JobError;

/// Identity value object for a job (leaf VO encapsulating a shared `Uuid`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct JobId(SharedUuid);

impl JobId {
    /// Construct a `JobId` from a shared `Uuid`.
    #[must_use]
    pub const fn new(id: SharedUuid) -> Self {
        Self(id)
    }

    /// Generate a fresh random job identifier.
    #[must_use]
    pub fn generate() -> Self {
        Self(SharedUuid::new())
    }

    /// Return the inner shared `Uuid`.
    #[must_use]
    pub const fn as_shared_uuid(self) -> SharedUuid {
        self.0
    }
}

impl fmt::Display for JobId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}

/// Input PSD file path value object.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct InputPathVO(pub String);

impl InputPathVO {
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }
}

/// Output file or directory path value object (e.g. MP4 file or PNG frames directory).
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct OutputPathVO(pub String);

impl OutputPathVO {
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }
}

/// Error detail message value object.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct JobErrorDetailVO(pub String);

impl JobErrorDetailVO {
    #[must_use]
    pub fn new(message: impl Into<String>) -> Self {
        Self(message.into())
    }
}

/// Pipeline stage label for a job's live telemetry.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct JobStageVO(pub String);

impl JobStageVO {
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }
}

impl fmt::Display for JobStageVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

/// Wall-clock duration in seconds.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct JobDurationVO(pub f64);

/// Status of a job at any point in its lifecycle.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum JobStatusVO {
    /// Job is queued, not yet started.
    Queued,
    /// Job is actively running.
    Running,
    /// Job completed successfully.
    Completed,
    /// Job was cancelled before completion.
    Cancelled,
    /// Job failed with an error.
    Failed,
}

impl JobStatusVO {
    /// Returns a human-readable label for the status.
    #[must_use]
    pub fn label(self) -> &'static str {
        match self {
            JobStatusVO::Queued => "queued",
            JobStatusVO::Running => "running",
            JobStatusVO::Completed => "completed",
            JobStatusVO::Cancelled => "cancelled",
            JobStatusVO::Failed => "failed",
        }
    }

    /// True when the status is terminal (`Completed`, `Failed`, `Cancelled`).
    ///
    /// Terminal records are never transitioned back to a non-terminal state by
    /// progress/completion writes (FR-JOB-003 cancellation durability).
    #[must_use]
    pub const fn is_terminal(self) -> bool {
        matches!(self, Self::Completed | Self::Failed | Self::Cancelled)
    }
}

impl fmt::Display for JobStatusVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.label())
    }
}

/// Telemetry snapshot for a running job.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct JobProgressVO {
    /// Job identifier.
    pub job_id: JobId,
    /// Current pipeline stage label.
    pub stage: JobStageVO,
    /// Current progress value (0..=100).
    pub percent: u8,
    /// Human-readable status message.
    pub message: String,
}

impl JobProgressVO {
    #[must_use]
    pub fn new(
        job_id: JobId,
        stage: impl Into<String>,
        percent: u8,
        message: impl Into<String>,
    ) -> Self {
        Self {
            job_id,
            stage: JobStageVO(stage.into()),
            percent,
            message: message.into(),
        }
    }
}

/// A completed or in-flight job record, suitable for the list view.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct JobListItemVO {
    /// Job identifier.
    pub job_id: JobId,
    /// Job status.
    pub status: JobStatusVO,
    /// Input PSD path.
    pub input_path: InputPathVO,
    /// Output MP4 path.
    pub output_path: OutputPathVO,
    /// Wall-clock duration in seconds, if completed.
    pub duration_s: Option<JobDurationVO>,
}

impl JobListItemVO {
    #[must_use]
    pub fn new(
        job_id: JobId,
        status: JobStatusVO,
        input_path: impl Into<String>,
        output_path: impl Into<String>,
    ) -> Self {
        Self {
            job_id,
            status,
            input_path: InputPathVO(input_path.into()),
            output_path: OutputPathVO(output_path.into()),
            duration_s: None,
        }
    }

    /// Set the duration and return self.
    #[must_use]
    pub fn with_duration(mut self, seconds: f64) -> Self {
        self.duration_s = Some(JobDurationVO(seconds));
        self
    }
}

/// The in-memory job record kept while a job is running.
///
/// Persisted as one element of the `jobs.json` array (see `utility_job_persistence`).
/// Optional fields carry `#[serde(default)]` so ledgers written by older releases
/// (which lack them) still deserialize; new fields are additive-only.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct JobRunVO {
    /// Job identifier.
    pub job_id: JobId,
    /// Current status.
    pub status: JobStatusVO,
    /// Input PSD path.
    pub input_path: InputPathVO,
    /// Output MP4 path.
    pub output_path: OutputPathVO,
    /// Progress snapshot, if available.
    #[serde(default)]
    pub progress: Option<JobProgressVO>,
    /// Error message, if failed.
    #[serde(default)]
    pub error: Option<JobErrorDetailVO>,
    /// Wall-clock render duration in seconds, recorded on completion.
    #[serde(default)]
    pub duration_s: Option<JobDurationVO>,
    /// PID of the process that claimed the job for rendering, if running.
    ///
    /// Used on load to reconcile stale `Running` records whose owner died
    /// (crash/quit recovery, BE-S3-006). `None` for legacy records.
    #[serde(default)]
    pub owner_pid: Option<u32>,
}

impl JobRunVO {
    #[must_use]
    pub fn new(
        job_id: JobId,
        status: JobStatusVO,
        input_path: impl Into<String>,
        output_path: impl Into<String>,
        progress: JobProgressVO,
    ) -> Self {
        Self {
            job_id,
            status,
            input_path: InputPathVO(input_path.into()),
            output_path: OutputPathVO(output_path.into()),
            progress: Some(progress),
            error: None,
            duration_s: None,
            owner_pid: None,
        }
    }
}

/// Render output format for `job render` (EffectCraft `--format` mapping).
///
/// Only two formats are supported end-to-end:
/// - [`RenderFormatVO::Mp4`] — single `h264` MP4 file at `<work_dir>/<stem>.mp4`
/// - [`RenderFormatVO::PngSequence`] — PNG frame sequence under `<work_dir>/frames/`
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RenderFormatVO {
    /// MP4 container (EffectCraft `--format h264`).
    Mp4,
    /// PNG frame sequence (EffectCraft `--format png`); the CLI appends
    /// `_00000`, `_00001`, ... to the `--out` stem.
    PngSequence,
}

impl RenderFormatVO {
    /// Parse a user-supplied format string (case-insensitive, trimmed).
    ///
    /// Accepted spellings: `"mp4"`/`"h264"` -> [`RenderFormatVO::Mp4`];
    /// `"png-sequence"`/`"png_sequence"`/`"png"` -> [`RenderFormatVO::PngSequence`].
    /// Any other value is rejected with an actionable error.
    pub fn parse(raw: &str) -> Result<Self, JobError> {
        let normalized = raw.trim().to_ascii_lowercase();
        match normalized.as_str() {
            "mp4" | "h264" => Ok(Self::Mp4),
            "png-sequence" | "png_sequence" | "png" => Ok(Self::PngSequence),
            _ => Err(JobError::invalid_operation(format!(
                "unsupported render format '{raw}'; supported formats: mp4, png-sequence"
            ))),
        }
    }

    /// The `effectcraft-cli --format` value for this render format.
    #[must_use]
    pub const fn effectcraft_format(self) -> &'static str {
        match self {
            Self::Mp4 => "h264",
            Self::PngSequence => "png",
        }
    }

    /// Human-readable CLI label (e.g. for `job render --format` help text).
    #[must_use]
    pub const fn label(self) -> &'static str {
        match self {
            Self::Mp4 => "mp4",
            Self::PngSequence => "png-sequence",
        }
    }
}

/// Configuration for a job run.
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct JobConfigVO {
    /// Optional output directory override.
    pub output_dir: Option<String>,
    /// Optional preset name.
    pub preset: Option<String>,
    /// Optional output format override.
    ///
    /// `"mp4"` (default, EffectCraft `h264`) or `"png-sequence"` (PNG frame
    /// sequence under `<work_dir>/frames/`); parsed via [`RenderFormatVO::parse`].
    pub video_format: Option<String>,
}

/// Operation verbs for the Job feature.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum JobOperationVO {
    /// Run a new job.
    Run,
    /// Render an existing queued job (MP4 or PNG sequence).
    Render,
    /// List all jobs.
    List,
    /// Query live status for a running job.
    Status,
    /// Cancel a running or queued job.
    Cancel,
}

impl fmt::Display for JobOperationVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            JobOperationVO::Run => write!(f, "run"),
            JobOperationVO::Render => write!(f, "render"),
            JobOperationVO::List => write!(f, "list"),
            JobOperationVO::Status => write!(f, "status"),
            JobOperationVO::Cancel => write!(f, "cancel"),
        }
    }
}
