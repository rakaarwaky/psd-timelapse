//! Passive response rendering for the local PSD Timelapse API surface.
//!
//! Builds transport payloads and the unified error envelope consumed by the
//! Admin Dashboard contract (`{"error": {"code", "message", "stage"}}`).
//! Maps values only; owns no pipeline behavior.

use std::fmt;
use std::path::Path;

use axum::Json;
use axum::extract::{FromRequest, Multipart, multipart::MultipartRejection};
use axum::http::StatusCode;
use axum::response::{IntoResponse, Response};
use serde_json::{Value, json};

use psd_scripting::taxonomy_scripting_vo::{LayerClassificationVO, LayerVO, PsdInfoVO};
use psd_shared::taxonomy_common_vo::Uuid;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::taxonomy_system_error::{
    SystemControllerError, SystemDomainError, SystemErrorCode,
};
use psd_system::taxonomy_system_vo::{
    ProgressSnapshotVO, RunHandleVO, RunResultVO, SystemConfigVO,
};

use crate::surface_api_schema_view::{
    ConfigResponse, ErrorDetail, ErrorResponse, InspectBoundsResponse, InspectLayerResponse,
    InspectResponse, InspectSummaryResponse, OutputMetaResponse, ProgressResponse, RunErrorDetail,
    RunHandleResponse, RunResultResponse,
};

/// Transport-level error identifiers that the System taxonomy does not own.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum ApiErrorCode {
    /// Malformed request, bad run UUID, or invalid output path.
    RequestInvalid,
    /// Run identifier is unknown to the controller.
    RunNotFound,
    /// Unexpected controller or internal error.
    ControllerError,
}

impl ApiErrorCode {
    /// Return the canonical `SCREAMING_SNAKE_CASE` string identifier.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::RequestInvalid => "REQUEST_INVALID",
            Self::RunNotFound => "RUN_NOT_FOUND",
            Self::ControllerError => "CONTROLLER_ERROR",
        }
    }
}

impl fmt::Display for ApiErrorCode {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Structured API transport error rendered into the JSON error envelope.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ApiTransportError {
    /// HTTP status code.
    pub status_code: StatusCode,
    /// Machine-readable error code.
    pub code: String,
    /// Human-readable diagnostic message.
    pub message: String,
    /// Pipeline stage when known.
    pub stage: Option<PipelineStage>,
}

impl ApiTransportError {
    /// Construct a new `ApiTransportError`.
    #[must_use]
    pub fn new(
        status_code: StatusCode,
        code: impl Into<String>,
        message: impl Into<String>,
        stage: Option<PipelineStage>,
    ) -> Self {
        Self {
            status_code,
            code: code.into(),
            message: message.into(),
            stage,
        }
    }
}

impl fmt::Display for ApiTransportError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.message)
    }
}

impl std::error::Error for ApiTransportError {}

impl IntoResponse for ApiTransportError {
    fn into_response(self) -> Response {
        let envelope = error_envelope(&self.code, &self.message, self.stage);
        (self.status_code, Json(envelope)).into_response()
    }
}

/// Multipart extractor that maps missing-boundary/wrong-content-type failures
/// to the unified `REQUEST_INVALID` error envelope (mirrors `ApiJson`).
pub struct ApiMultipart(pub Multipart);

#[axum::async_trait]
impl<S> FromRequest<S> for ApiMultipart
where
    S: Send + Sync,
{
    type Rejection = ApiTransportError;

    async fn from_request(req: axum::extract::Request, state: &S) -> Result<Self, Self::Rejection> {
        match Multipart::from_request(req, state).await {
            Ok(multipart) => Ok(Self(multipart)),
            Err(rejection) => Err(map_multipart_rejection(&rejection)),
        }
    }
}

fn map_multipart_rejection(rejection: &MultipartRejection) -> ApiTransportError {
    // `MultipartRejection` only carries InvalidBoundary in axum 0.7; map via
    // its Display text rather than a status query to stay version-tolerant.
    let _ = rejection;
    ApiTransportError::new(
        StatusCode::BAD_REQUEST,
        ApiErrorCode::RequestInvalid.as_str(),
        "Malformed multipart upload: invalid boundary",
        None,
    )
}

/// Map a `SystemErrorCode` to its HTTP status code.
#[must_use]
pub const fn status_for_code(code: SystemErrorCode) -> StatusCode {
    match code {
        SystemErrorCode::ActiveJobConflict | SystemErrorCode::OutputUnavailable => {
            StatusCode::CONFLICT
        }
        SystemErrorCode::InputMissing
        | SystemErrorCode::InputUnsupported
        | SystemErrorCode::ConfigInvalid
        | SystemErrorCode::ValidationFailed => StatusCode::BAD_REQUEST,
        SystemErrorCode::PlanningFailed
        | SystemErrorCode::AnimationFailed
        | SystemErrorCode::CompositingFailed
        | SystemErrorCode::EncodingFailed
        | SystemErrorCode::CanceledByCaller
        | SystemErrorCode::CleanupFailed => StatusCode::INTERNAL_SERVER_ERROR,
    }
}

/// Serialize one failure into the dashboard error contract.
#[must_use]
pub fn error_envelope(code: &str, message: &str, stage: Option<PipelineStage>) -> ErrorResponse {
    ErrorResponse {
        error: ErrorDetail {
            code: code.to_owned(),
            message: message.to_owned(),
            stage: stage.map(|s| s.as_str().to_owned()),
        },
    }
}

/// Derive a stable error envelope for framework-generated HTTP failures.
#[must_use]
pub fn error_envelope_for_status(status: StatusCode, message: &str) -> ErrorResponse {
    let code = if status == StatusCode::NOT_FOUND {
        ApiErrorCode::RunNotFound.as_str()
    } else if status.is_client_error() {
        ApiErrorCode::RequestInvalid.as_str()
    } else {
        ApiErrorCode::ControllerError.as_str()
    };
    error_envelope(code, message, None)
}

/// Return the text an unmapped failure may show a client (hiding internals when hosted).
#[must_use]
pub fn unexpected_error_message(detail: &str, hosted: bool, request_id: &str) -> String {
    if !hosted {
        return detail.to_owned();
    }
    let id = if request_id.is_empty() {
        "no-request-id"
    } else {
        request_id
    };
    format!("Internal error {id}")
}

/// Project a `SystemControllerError` onto the transport error contract.
#[must_use]
pub fn transport_error_from_controller(err: &SystemControllerError) -> ApiTransportError {
    ApiTransportError::new(
        status_for_code(err.code),
        err.code.as_str(),
        err.message.value.clone(),
        Some(err.stage),
    )
}

/// Project any `SystemDomainError` onto the transport error contract.
#[must_use]
pub fn transport_error(err: &SystemDomainError) -> ApiTransportError {
    match err {
        SystemDomainError::Controller(ctrl) => transport_error_from_controller(ctrl),
        SystemDomainError::UnknownRun(run_id) => run_not_found(run_id),
        other => {
            let code = other.error_code();
            ApiTransportError::new(
                status_for_code(code),
                code.as_str(),
                other.to_string(),
                None,
            )
        }
    }
}

/// Return the not-found failure for an unknown run identifier.
#[must_use]
pub fn run_not_found(run_id: &str) -> ApiTransportError {
    ApiTransportError::new(
        StatusCode::NOT_FOUND,
        ApiErrorCode::RunNotFound.as_str(),
        format!("No run result for {run_id}"),
        None,
    )
}

/// Project an optional run-error VO onto the transport `RunErrorDetail` view.
#[must_use]
pub fn run_error_detail(result: &RunResultVO) -> Option<RunErrorDetail> {
    result.error.as_ref().map(|err| RunErrorDetail {
        code: err.code.as_str().to_owned(),
        message: err.message.value.clone(),
        stage: Some(err.stage.as_str().to_owned()),
    })
}

/// Return the bad-input failure for a malformed run identifier.
#[must_use]
pub fn invalid_run_id(run_id: &str) -> ApiTransportError {
    ApiTransportError::new(
        StatusCode::BAD_REQUEST,
        ApiErrorCode::RequestInvalid.as_str(),
        format!("invalid run id: {run_id}"),
        None,
    )
}

/// Parse one path identifier into a run `Uuid` value object.
#[must_use]
pub fn parse_run_id(value: &str) -> Option<Uuid> {
    uuid::Uuid::parse_str(value).ok().map(Uuid::from_uuid)
}

/// Validate a PSD `input_path` for render submission: reject `..` traversal
/// and non-`.psd` suffix. File existence is deferred to the System pipeline
/// (Python parity), so a not-yet-created path fails later with a pipeline error
/// rather than at the transport gate.
///
/// # Errors
///
/// Returns `ApiTransportError` (400) when any check fails.
pub fn validate_input_path(input_path: &str) -> Result<(), ApiTransportError> {
    if psd_shared::utility_common_auth::has_parent_traversal(input_path) {
        return Err(ApiTransportError::new(
            StatusCode::BAD_REQUEST,
            SystemErrorCode::InputUnsupported.as_str(),
            "input_path must not contain '..' parent-directory segments",
            None,
        ));
    }
    let path = Path::new(input_path);
    let is_psd = path
        .extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| ext.eq_ignore_ascii_case("psd"));
    if !is_psd {
        return Err(ApiTransportError::new(
            StatusCode::BAD_REQUEST,
            SystemErrorCode::InputUnsupported.as_str(),
            format!("Only .psd input is supported: {}", path.display()),
            None,
        ));
    }
    Ok(())
}

/// Serialize local System configuration.
#[must_use]
pub fn config_payload(config: &SystemConfigVO) -> ConfigResponse {
    ConfigResponse {
        width: config.output_size.width,
        height: config.output_size.height,
        fps: config.frame_rate.fps,
        codec: config.codec.value.clone(),
        crf: config.crf.value,
        preset: config.preset.value.clone(),
        pixel_format: config.pixel_format.value.clone(),
        output_dir: config.output_dir.value.clone(),
        workspace_dir: config.workspace_dir.value.clone(),
        cleanup_on_failure: config.cleanup_on_failure,
    }
}

/// Serialize one accepted run handle.
#[must_use]
pub fn run_handle_payload(handle: &RunHandleVO) -> RunHandleResponse {
    RunHandleResponse {
        run_id: handle.run_id.value.to_string(),
        state: handle.state.as_str().to_owned(),
        input_path: handle.input_path.value.clone(),
    }
}

/// Serialize one controller progress snapshot.
#[must_use]
pub fn progress_payload(snapshot: &ProgressSnapshotVO) -> ProgressResponse {
    ProgressResponse {
        run_id: snapshot.run_id.value.to_string(),
        stage: snapshot.progress.stage.as_str().to_owned(),
        current: snapshot.progress.current,
        total: snapshot.progress.total,
        percent: snapshot.percent(),
        message: snapshot.message.value.clone(),
    }
}

/// Serialize terminal run evidence.
#[must_use]
pub fn run_result_payload(result: &RunResultVO) -> RunResultResponse {
    RunResultResponse {
        run_id: result.run_id.value.to_string(),
        state: result.state.as_str().to_owned(),
        input_path: result.input_path.value.clone(),
        video_path: result.video_path.as_ref().map(|p| p.value.clone()),
        scripting_manifest_path: result
            .scripting_manifest_path
            .as_ref()
            .map(|p| p.value.clone()),
        animator_manifest_path: result
            .animator_manifest_path
            .as_ref()
            .map(|p| p.value.clone()),
        total_frames: result.total_frames.value,
        fps: result.frame_rate.fps,
        error: run_error_detail(result),
    }
}

/// Serialize the controller's current state for the SSE `state` event.
///
/// For non-terminal events the JSON includes both `state` and `stage` fields
/// for historical dashboard compatibility; consumers should prefer `state`.
#[must_use]
pub fn state_payload(stage: PipelineStage, run_id: Uuid, terminal: bool) -> Value {
    json!({
        "run_id": run_id.value.to_string(),
        "state": stage.as_str(),
        "stage": if terminal { Value::Null } else { Value::String(stage.as_str().to_owned()) },
    })
}

/// Serialize one Scripting validation result for the frontend.
///
/// # Errors
///
/// Returns `ApiTransportError` if `layers` and `classifications` lengths differ.
pub fn inspect_payload(
    info: &PsdInfoVO,
    layers: &[LayerVO],
    classifications: &[LayerClassificationVO],
) -> Result<InspectResponse, ApiTransportError> {
    if layers.len() != classifications.len() {
        return Err(ApiTransportError::new(
            StatusCode::INTERNAL_SERVER_ERROR,
            ApiErrorCode::ControllerError.as_str(),
            "Scripting inspect returned mismatched layers and classifications counts",
            Some(PipelineStage::Validating),
        ));
    }

    let mapped_layers = layers
        .iter()
        .zip(classifications.iter())
        .map(|(layer, classification)| InspectLayerResponse {
            name: layer.display_name().to_owned(),
            classification: classification.category.clone(),
            reveal_style: classification.reveal_style.as_str().to_owned(),
            bounds: InspectBoundsResponse {
                x: layer.bounds.x,
                y: layer.bounds.y,
                width: layer.bounds.width,
                height: layer.bounds.height,
            },
            visible: layer.is_visible,
        })
        .collect();

    Ok(InspectResponse {
        valid: true,
        summary: InspectSummaryResponse {
            has_layers: info.has_layers,
            width: info.width,
            height: info.height,
            layer_count: info.layer_count,
            top_level_count: info.top_level_count,
        },
        layer_count: layers.len(),
        layers: mapped_layers,
    })
}

/// Serialize output availability so the dashboard can gate download.
#[must_use]
pub fn output_meta_payload(
    state: PipelineStage,
    video_path: Option<String>,
    size_bytes: Option<u64>,
) -> OutputMetaResponse {
    let available = video_path.is_some() && size_bytes.is_some();
    OutputMetaResponse {
        available,
        video_path,
        size_bytes,
        state: state.as_str().to_owned(),
    }
}
