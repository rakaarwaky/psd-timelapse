//! Output retrieval of the local PSD Timelapse API surface.
//!
//! Exposes completed run artifacts as local download metadata and one MP4
//! download, never a fabricated link, per FRD §FR-006.

use std::fs;
use std::path::PathBuf;
use std::sync::Arc;

use axum::Json;
use axum::body::Body;
use axum::extract::{Path as AxumPath, State};
use axum::http::{HeaderValue, StatusCode, header};
use axum::response::{IntoResponse, Response};

use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::SystemErrorCode;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;
use psd_system::taxonomy_system_vo::RunResultVO;

use crate::surface_api_response_view::{
    ApiTransportError, invalid_run_id, output_meta_payload, parse_run_id, run_not_found,
    transport_error,
};
use crate::surface_api_schema_view::OutputMetaResponse;

/// Expose one run's rendered MP4 through the local transport.
#[derive(Clone)]
pub struct OutputController {
    orchestrator: Arc<dyn ISystemAggregate>,
}

impl OutputController {
    /// Construct an `OutputController` backed by `ISystemAggregate`.
    #[must_use]
    pub fn new(orchestrator: Arc<dyn ISystemAggregate>) -> Self {
        Self { orchestrator }
    }

    /// Report whether one run's output can be downloaded yet.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` when `run_id` is invalid (400) or unknown (404).
    pub fn output_meta(&self, run_id: &str) -> Result<OutputMetaResponse, ApiTransportError> {
        let result = self.result_for(run_id)?;
        let ready = ready_output(&result);
        let declared = result.video_path.as_ref().map(|p| p.value.clone());
        let size_bytes = ready
            .as_ref()
            .and_then(|path| fs::metadata(path).ok().map(|meta| meta.len()));
        Ok(output_meta_payload(
            result.state,
            if result.completed() { declared } else { None },
            size_bytes,
        ))
    }

    /// Load the completed run's MP4 path, or fail with a structured error.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` with `409` for non-completed runs or `404` for
    /// unknown runs or deleted files.
    pub fn resolve_download(&self, run_id: &str) -> Result<PathBuf, ApiTransportError> {
        let result = self.result_for(run_id)?;
        ready_output(&result).ok_or_else(|| unavailable(&result))
    }

    fn result_for(&self, run_id: &str) -> Result<RunResultVO, ApiTransportError> {
        let identifier = parse_run_id(run_id).ok_or_else(|| invalid_run_id(run_id))?;
        let response = self
            .orchestrator
            .execute(SystemRequestVO::get_run_result(Some(identifier)))
            .map_err(|err| transport_error(&err))?;
        response.result.ok_or_else(|| run_not_found(run_id))
    }
}

fn ready_output(result: &RunResultVO) -> Option<PathBuf> {
    if !result.completed() {
        return None;
    }
    let path = PathBuf::from(&result.video_path.as_ref()?.value);
    if path.is_file() { Some(path) } else { None }
}

fn unavailable(result: &RunResultVO) -> ApiTransportError {
    if !result.completed() {
        return ApiTransportError::new(
            StatusCode::CONFLICT,
            SystemErrorCode::OutputUnavailable.as_str(),
            format!(
                "Output is available only for completed runs; this run is {}",
                result.state.as_str()
            ),
            Some(result.state),
        );
    }
    let declared = result
        .video_path
        .as_ref()
        .map_or("", |path| path.value.as_str());
    ApiTransportError::new(
        StatusCode::NOT_FOUND,
        SystemErrorCode::OutputUnavailable.as_str(),
        format!("Completed output file is missing: {declared}"),
        Some(result.state),
    )
}

/// Axum handler for `GET /api/renders/{run_id}/output/meta`.
///
/// # Errors
///
/// Returns `ApiTransportError` on invalid or unknown `run_id`.
#[utoipa::path(
    get,
    path = "/api/renders/{run_id}/output/meta",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "Output availability metadata", body = OutputMetaResponse),
        (status = 400, description = "Malformed run id", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 404, description = "Unknown run", body = crate::surface_api_schema_view::ErrorResponse)
    )
)]
pub async fn output_meta_handler(
    State(controller): State<OutputController>,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Json<OutputMetaResponse>, ApiTransportError> {
    let meta = controller.output_meta(&run_id)?;
    Ok(Json(meta))
}

/// Axum handler for `GET /api/renders/{run_id}/output`.
///
/// # Errors
///
/// Returns `ApiTransportError` on invalid run id, unknown run, or unavailable output.
#[utoipa::path(
    get,
    path = "/api/renders/{run_id}/output",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "The rendered MP4", content_type = "video/mp4"),
        (status = 400, description = "Malformed run id", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 404, description = "Unknown run or missing file", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 409, description = "Output not available yet", body = crate::surface_api_schema_view::ErrorResponse)
    )
)]
pub async fn download_output_handler(
    State(controller): State<OutputController>,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Response, ApiTransportError> {
    let path = controller.resolve_download(&run_id)?;
    let file = tokio::fs::File::open(&path).await.map_err(|err| {
        ApiTransportError::new(
            StatusCode::NOT_FOUND,
            SystemErrorCode::OutputUnavailable.as_str(),
            format!("Completed output file could not be read: {err}"),
            None,
        )
    })?;
    let filename = path
        .file_name()
        .and_then(|name| name.to_str())
        .unwrap_or("output.mp4");

    // Query the size from the opened file descriptor so Content-Length always
    // matches the stream we actually serve, even if the file on disk is
    // replaced or removed between the open and this read.
    let size = file.metadata().await.map(|meta| meta.len()).ok();

    use futures_util::stream::Stream;
    use std::pin::Pin;
    type StreamType = Pin<Box<dyn Stream<Item = Result<axum::body::Bytes, std::io::Error>> + Send>>;
    let stream: StreamType = Box::pin(async_stream::try_stream! {
        use tokio::io::AsyncReadExt;
        let mut reader = tokio::io::BufReader::new(file);
        loop {
            let mut buf = vec![0u8; 64 * 1024];
            let n = reader.read(&mut buf).await?;
            if n == 0 {
                break;
            }
            buf.truncate(n);
            yield axum::body::Bytes::from(buf);
        }
    });
    let body = Body::from_stream(stream);
    let mut response = (StatusCode::OK, body).into_response();
    response
        .headers_mut()
        .insert(header::CONTENT_TYPE, HeaderValue::from_static("video/mp4"));
    if let Some(size) = size {
        response
            .headers_mut()
            .insert(header::CONTENT_LENGTH, HeaderValue::from(size));
    }
    if let Ok(disposition) = HeaderValue::from_str(&format!("attachment; filename=\"{filename}\""))
    {
        response
            .headers_mut()
            .insert(header::CONTENT_DISPOSITION, disposition);
    }
    Ok(response)
}
