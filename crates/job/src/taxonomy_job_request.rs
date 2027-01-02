//! `psd-job` — Aggregate request payloads for the Job feature.
//!
//! AES707: request enums carry VO payload fields in their variants and
//! expose a named constructor per verb so callers never build the enum by hand.

use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

use crate::taxonomy_job_vo::JobId;
use crate::taxonomy_job_vo::JobOperationVO;

/// Request for a Job aggregate operation.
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
    /// Optional EffectCraft transport override for the `Render` auto-prepare step.
    ///
    /// The TUI passes its session transport so auto-prepare uses the same
    /// transport the operator selected; CLI callers leave it `None` (env/default).
    pub transport: Option<EffectcraftTransportConfig>,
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
            transport: None,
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
            transport: None,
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
            transport: None,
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
            transport: None,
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
            transport: None,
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

    /// Set the EffectCraft transport override for the `Render` auto-prepare step.
    #[must_use]
    pub fn with_transport(mut self, transport: Option<EffectcraftTransportConfig>) -> Self {
        self.transport = transport;
        self
    }
}
