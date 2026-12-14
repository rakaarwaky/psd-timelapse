//! Upload operation of the local PSD Timelapse API surface.
//!
//! Accepts a multipart PSD file, validates its `.psd` extension, bounded size
//! (500 MiB), and `8BPS` magic bytes, then saves it to the workspace `uploads`
//! directory and returns the server-side path.

use std::path::PathBuf;
use std::sync::Arc;

use axum::Json;
use axum::extract::State;
use axum::http::{HeaderMap, StatusCode};

use psd_shared::taxonomy_logging_constant::LOGGER_NAME;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::SystemErrorCode;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;

use crate::surface_api_auth_controller::authorize_mutating_request;
use crate::surface_api_response_view::{ApiMultipart, ApiTransportError};
use crate::surface_api_schema_view::UploadResponse;

/// Hard cap on the bytes the server will read while streaming an upload (500 MiB).
pub const MAX_UPLOAD_BYTES: usize = 500 * 1024 * 1024;

const PSD_MAGIC: &[u8; 4] = b"8BPS";

/// Expose PSD upload as one transport operation.
#[derive(Clone)]
pub struct UploadController {
    orchestrator: Arc<dyn ISystemAggregate>,
}

impl UploadController {
    /// Construct an `UploadController` backed by `ISystemAggregate`.
    #[must_use]
    pub fn new(orchestrator: Arc<dyn ISystemAggregate>) -> Self {
        Self { orchestrator }
    }

    /// Validate and store an uploaded PSD buffer in the configured workspace.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` on invalid suffix, oversized payload, invalid
    /// `8BPS` magic header, missing configuration, or I/O failure.
    pub fn store_upload(
        &self,
        filename: &str,
        bytes: &[u8],
    ) -> Result<UploadResponse, ApiTransportError> {
        validate_psd_filename(filename)?;
        if bytes.len() > MAX_UPLOAD_BYTES {
            return Err(oversized_upload_error(filename, MAX_UPLOAD_BYTES));
        }
        if bytes.len() < PSD_MAGIC.len() || &bytes[..4] != PSD_MAGIC {
            return Err(ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::ValidationFailed.as_str(),
                format!("File {filename} is not a valid PSD — expected magic bytes 8BPS"),
                Some(PipelineStage::Validating),
            ));
        }

        let config_response = self
            .orchestrator
            .execute(SystemRequestVO::load_config())
            .map_err(|err| {
                ApiTransportError::new(
                    StatusCode::INTERNAL_SERVER_ERROR,
                    SystemErrorCode::ValidationFailed.as_str(),
                    format!("Configuration not available for upload: {err}"),
                    Some(PipelineStage::Validating),
                )
            })?;
        let config = config_response.config.ok_or_else(|| {
            ApiTransportError::new(
                StatusCode::INTERNAL_SERVER_ERROR,
                SystemErrorCode::ValidationFailed.as_str(),
                "Configuration not available for upload",
                Some(PipelineStage::Validating),
            )
        })?;

        let upload_dir = PathBuf::from(&config.workspace_dir.value).join("uploads");
        std::fs::create_dir_all(&upload_dir).map_err(|err| {
            ApiTransportError::new(
                StatusCode::INTERNAL_SERVER_ERROR,
                SystemErrorCode::OutputUnavailable.as_str(),
                format!("Failed to create upload directory: {err}"),
                Some(PipelineStage::Validating),
            )
        })?;

        let saved_name = format!("{}.psd", uuid::Uuid::new_v4());
        let saved_path = upload_dir.join(&saved_name);
        std::fs::write(&saved_path, bytes).map_err(|err| {
            ApiTransportError::new(
                StatusCode::INTERNAL_SERVER_ERROR,
                SystemErrorCode::OutputUnavailable.as_str(),
                format!("Failed to save uploaded PSD: {err}"),
                Some(PipelineStage::Validating),
            )
        })?;

        let canonical = saved_path
            .canonicalize()
            .unwrap_or_else(|_| saved_path.clone());
        tracing::info!(
            target: LOGGER_NAME,
            "upload-received: filename={} saved={} size={}",
            filename,
            canonical.display(),
            bytes.len(),
        );
        // Return only the saved basename, not the absolute canonical path, so the
        // response does not leak the server's filesystem layout.
        Ok(UploadResponse { path: saved_name })
    }
}

/// Validate that `filename` ends with `.psd`.
///
/// # Errors
///
/// Returns `ApiTransportError` (400) when the suffix is not `.psd`.
fn validate_psd_filename(filename: &str) -> Result<(), ApiTransportError> {
    if !filename.to_ascii_lowercase().ends_with(".psd") {
        return Err(ApiTransportError::new(
            StatusCode::BAD_REQUEST,
            SystemErrorCode::InputUnsupported.as_str(),
            format!("Only .psd files can be uploaded: {filename}"),
            Some(PipelineStage::Validating),
        ));
    }
    Ok(())
}

fn oversized_upload_error(filename: &str, max_bytes: usize) -> ApiTransportError {
    ApiTransportError::new(
        StatusCode::BAD_REQUEST,
        SystemErrorCode::ValidationFailed.as_str(),
        format!(
            "PSD file is too large (max {} MB): {filename}",
            max_bytes / (1024 * 1024)
        ),
        Some(PipelineStage::Validating),
    )
}

/// Axum handler for `POST /api/upload`.
///
/// # Errors
///
/// Returns `ApiTransportError` on auth failure, missing multipart field, or
/// validation/storage failure.
#[utoipa::path(
    post,
    path = "/api/upload",
    request_body = crate::surface_api_schema_view::MultipartUploadRequest,
    responses(
        (status = 200, description = "Uploaded PSD server path", body = UploadResponse),
        (status = 400, description = "Invalid upload", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 401, description = "Unauthorized", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 403, description = "Forbidden (CSRF or cross-origin)", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 500, description = "Unexpected controller failure", body = crate::surface_api_schema_view::ErrorResponse)
    )
)]
pub async fn upload_handler(
    State(controller): State<UploadController>,
    headers: HeaderMap,
    ApiMultipart(mut multipart): ApiMultipart,
) -> Result<Json<UploadResponse>, ApiTransportError> {
    authorize_mutating_request(&headers)?;

    while let Some(mut field) = multipart.next_field().await.map_err(|err| {
        ApiTransportError::new(
            StatusCode::BAD_REQUEST,
            SystemErrorCode::ValidationFailed.as_str(),
            format!("Malformed multipart upload: {err}"),
            Some(PipelineStage::Validating),
        )
    })? {
        if field.name() != Some("file") && field.file_name().is_none() {
            continue;
        }
        let filename = field.file_name().unwrap_or("").to_owned();
        if !filename.to_ascii_lowercase().ends_with(".psd") {
            return Err(ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::InputUnsupported.as_str(),
                format!("Only .psd files can be uploaded: {filename}"),
                Some(PipelineStage::Validating),
            ));
        }

        let mut buffer = Vec::new();
        while let Some(chunk) = field.chunk().await.map_err(|err| {
            ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::ValidationFailed.as_str(),
                format!("Failed reading multipart chunk: {err}"),
                Some(PipelineStage::Validating),
            )
        })? {
            if buffer.len().saturating_add(chunk.len()) > MAX_UPLOAD_BYTES {
                return Err(oversized_upload_error(&filename, MAX_UPLOAD_BYTES));
            }
            buffer.extend_from_slice(&chunk);
        }

        let response =
            tokio::task::spawn_blocking(move || controller.store_upload(&filename, &buffer))
                .await
                .map_err(|err| {
                    ApiTransportError::new(
                        StatusCode::INTERNAL_SERVER_ERROR,
                        SystemErrorCode::OutputUnavailable.as_str(),
                        format!("Upload task failed: {err}"),
                        Some(PipelineStage::Validating),
                    )
                })??;
        return Ok(Json(response));
    }

    Err(ApiTransportError::new(
        StatusCode::BAD_REQUEST,
        SystemErrorCode::ValidationFailed.as_str(),
        "Missing multipart file field",
        Some(PipelineStage::Validating),
    ))
}
