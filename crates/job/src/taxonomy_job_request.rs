//! `psd-job` — Aggregate request payloads for the Job feature.
//!
//! AES707: request enums carry VO payload fields in their variants and
//! expose a named constructor per verb so callers never build the enum by hand.

use crate::taxonomy_job_vo::JobId;
use crate::taxonomy_job_vo::JobOperationVO;

/// Inbound request for a Job aggregate operation.
#[derive(Debug, Clone)]
pub enum JobRequest {
    /// Start a new job run.
    Run {
        /// Input PSD file path.
        input_path: String,
        /// Optional preset name.
        preset: Option<String>,
    },
    /// Render an existing queued job (MP4 or PNG sequence).
    Render {
        /// Job identifier to render.
        job_id: JobId,
        /// Optional render output format (`"mp4"` or `"png-sequence"`).
        render_format: Option<String>,
    },
    /// List all known jobs.
    List,
    /// Query live status for a running job.
    Status {
        /// Job identifier to query.
        job_id: JobId,
    },
    /// Cancel a running or queued job.
    Cancel {
        /// Job identifier to cancel.
        job_id: JobId,
    },
}

impl JobRequest {
    /// Construct a `Run` request.
    #[must_use]
    pub fn run(input_path: impl Into<String>, preset: Option<String>) -> Self {
        Self::Run {
            input_path: input_path.into(),
            preset,
        }
    }

    /// Construct a `Render` request.
    #[must_use]
    pub fn render(job_id: JobId, render_format: Option<String>) -> Self {
        Self::Render {
            job_id,
            render_format,
        }
    }

    /// Construct a `List` request.
    #[must_use]
    pub fn list() -> Self {
        Self::List
    }

    /// Construct a `Status` request.
    #[must_use]
    pub fn status(job_id: JobId) -> Self {
        Self::Status { job_id }
    }

    /// Construct a `Cancel` request.
    #[must_use]
    pub fn cancel(job_id: JobId) -> Self {
        Self::Cancel { job_id }
    }

    /// Return the operation verb for this request.
    #[must_use]
    pub fn operation(&self) -> JobOperationVO {
        match self {
            Self::Run { .. } => JobOperationVO::Run,
            Self::Render { .. } => JobOperationVO::Render,
            Self::List => JobOperationVO::List,
            Self::Status { .. } => JobOperationVO::Status,
            Self::Cancel { .. } => JobOperationVO::Cancel,
        }
    }

    /// Return the job identifier, if this request carries one.
    #[must_use]
    pub fn job_id(&self) -> Option<JobId> {
        match self {
            Self::Render { job_id, .. } | Self::Status { job_id } | Self::Cancel { job_id } => {
                Some(*job_id)
            }
            _ => None,
        }
    }

    /// Return the input path, if this is a `Run` request.
    #[must_use]
    pub fn input_path(&self) -> Option<&str> {
        match self {
            Self::Run { input_path, .. } => Some(input_path),
            _ => None,
        }
    }
}

/// Request for a Job aggregate operation (backward-compatible VO).
#[derive(Debug, Clone)]
pub struct JobRequestVO {
    /// The operation to perform.
    pub operation: JobOperationVO,
    /// Input PSD file path, used for `Run`.
    pub input_path: Option<String>,
    /// Job identifier, used for `Render`, `Status`, and `Cancel`.
    pub job_id: Option<JobId>,
    /// Optional render output format (`"mp4"` or `"png-sequence"`), used for `Render`.
    pub render_format: Option<String>,
    /// Optional single-frame index to render (`--frame N`), used for `Render`.
    ///
    /// When `Some(n)`, only frame `n` is rendered (as a PNG image), forcing the
    /// PNG format regardless of `render_format`.
    pub frame: Option<u32>,
}

impl JobRequestVO {
    /// Construct a run request.
    #[must_use]
    pub fn run(input_path: impl Into<String>) -> Self {
        Self {
            operation: JobOperationVO::Run,
            input_path: Some(input_path.into()),
            job_id: None,
            render_format: None,
            frame: None,
        }
    }

    /// Construct a render request with an optional format (`"mp4"` or `"png-sequence"`).
    #[must_use]
    pub fn render(job_id: JobId, format: Option<String>) -> Self {
        Self {
            operation: JobOperationVO::Render,
            input_path: None,
            job_id: Some(job_id),
            render_format: format,
            frame: None,
        }
    }

    /// Construct a list request.
    #[must_use]
    pub fn list() -> Self {
        Self {
            operation: JobOperationVO::List,
            input_path: None,
            job_id: None,
            render_format: None,
            frame: None,
        }
    }

    /// Construct a status request.
    #[must_use]
    pub fn status(job_id: JobId) -> Self {
        Self {
            operation: JobOperationVO::Status,
            input_path: None,
            job_id: Some(job_id),
            render_format: None,
            frame: None,
        }
    }

    /// Construct a cancel request.
    #[must_use]
    pub fn cancel(job_id: JobId) -> Self {
        Self {
            operation: JobOperationVO::Cancel,
            input_path: None,
            job_id: Some(job_id),
            render_format: None,
            frame: None,
        }
    }

    /// Set the single-frame index to render (`--frame N`).
    ///
    /// Only meaningful for `Render` requests; other verbs ignore the value.
    #[must_use]
    pub fn with_frame(mut self, frame: Option<u32>) -> Self {
        self.frame = frame;
        self
    }
}
