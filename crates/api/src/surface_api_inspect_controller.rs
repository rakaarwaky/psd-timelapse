//! Inspect operation of the local PSD Timelapse API surface.
//!
//! Transports Scripting validation without starting a render or touching
//! controller state, per FRD §FR-002.

use axum::Json;
use axum::extract::State;
use axum::http::{HeaderMap, StatusCode};
use std::path::Path;
use std::sync::Arc;

use psd_system::contract_system_aggregate::ISystemAggregate;

use crate::surface_api_auth_controller::authorize_mutating_request;
use crate::surface_api_controller::ApiJson;
use crate::surface_api_response_view::{ApiTransportError, inspect_payload};
use crate::surface_api_schema_view::{InspectRequest, InspectResponse};
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_error::ScriptingError;
use psd_scripting::taxonomy_scripting_request::{ScriptingOperationVO, ScriptingRequestVO};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_shared::utility_common_auth::has_parent_traversal;
use psd_system::taxonomy_system_error::SystemErrorCode;

/// Expose Scripting input validation as one transport operation.
#[derive(Clone)]
pub struct InspectController {
    scripting: Arc<dyn ScriptingAggregate>,
    orchestrator: Arc<dyn ISystemAggregate>,
}

impl InspectController {
    /// Construct an `InspectController` backed by `ScriptingAggregate` and
    /// `ISystemAggregate` (the latter resolves workspace-relative
    /// `input_path` values against the configured workspace directory).
    #[must_use]
    pub fn new(
        scripting: Arc<dyn ScriptingAggregate>,
        orchestrator: Arc<dyn ISystemAggregate>,
    ) -> Self {
        Self {
            scripting,
            orchestrator,
        }
    }

    /// Validate one local PSD and transport the Scripting result.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` on auth failure, path traversal, non-`.psd`
    /// suffix, missing file, script validation failure, or a `500` when the
    /// system configuration cannot be loaded for path resolution.
    ///
    /// Relative `input_path` values (e.g. the workspace-relative
    /// `uploads/<uuid>.psd` returned by `POST /api/upload`) are resolved
    /// against the configured workspace directory, symmetrically with
    /// `POST /api/renders`. Absolute `.psd` paths outside managed roots are
    /// accepted under the local-trust profile (loopback binding);
    /// `PSD_AUTH_TOKEN` is the hosted-mode mitigation, per DESIGN
    /// DS-API-003 `inspect.trust`.
    pub fn inspect_input(
        &self,
        headers: &HeaderMap,
        request: &InspectRequest,
    ) -> Result<InspectResponse, ApiTransportError> {
        authorize_mutating_request(headers)?;
        if has_parent_traversal(&request.input_path) {
            return Err(ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::InputUnsupported.as_str(),
                "input_path must not contain '..' parent-directory segments",
                Some(PipelineStage::Validating),
            ));
        }
        let config = crate::surface_api_controller::load_config_optional(&self.orchestrator);
        let resolved = crate::surface_api_controller::resolve_workspace_input(
            config.as_ref(),
            &request.input_path,
        )?;
        let path = Path::new(&resolved);
        let is_psd = path
            .extension()
            .and_then(|ext| ext.to_str())
            .is_some_and(|ext| ext.eq_ignore_ascii_case("psd"));
        if !is_psd {
            return Err(ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::InputUnsupported.as_str(),
                format!("Only .psd input is supported: {}", path.display()),
                Some(PipelineStage::Validating),
            ));
        }
        if !path.is_file() {
            return Err(ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::InputMissing.as_str(),
                format!("PSD file not found: {}", path.display()),
                Some(PipelineStage::Validating),
            ));
        }

        let source = PsdFilePathVO::new(resolved.clone());
        let info_resp = self
            .scripting
            .execute(ScriptingRequestVO::validate_psd(source.clone()))
            .map_err(map_scripting_error)?;
        let layers_resp = self
            .scripting
            .execute(ScriptingRequestVO {
                operation: ScriptingOperationVO::ParsePsd,
                psd_path: Some(source),
                ..ScriptingRequestVO::default()
            })
            .map_err(map_scripting_error)?;
        let layers = layers_resp.layers.ok_or_else(|| {
            ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::ValidationFailed.as_str(),
                "Scripting inspect returned no layers",
                Some(PipelineStage::Validating),
            )
        })?;
        let classifications_resp = self
            .scripting
            .execute(ScriptingRequestVO {
                operation: ScriptingOperationVO::ClassifyLayers,
                layers: Some(layers.clone()),
                ..ScriptingRequestVO::default()
            })
            .map_err(map_scripting_error)?;

        let info = info_resp.psd_info.ok_or_else(|| {
            ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::ValidationFailed.as_str(),
                "Scripting inspect returned an incomplete result",
                Some(PipelineStage::Validating),
            )
        })?;
        let classifications = classifications_resp.classifications.ok_or_else(|| {
            ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                SystemErrorCode::ValidationFailed.as_str(),
                "Scripting inspect returned an incomplete result",
                Some(PipelineStage::Validating),
            )
        })?;

        inspect_payload(&info, &layers, &classifications)
    }
}

fn map_scripting_error(err: ScriptingError) -> ApiTransportError {
    match err {
        ScriptingError::FileNotFound(msg) => ApiTransportError::new(
            StatusCode::BAD_REQUEST,
            SystemErrorCode::InputMissing.as_str(),
            msg.to_string(),
            Some(PipelineStage::Validating),
        ),
        other => ApiTransportError::new(
            StatusCode::BAD_REQUEST,
            SystemErrorCode::ValidationFailed.as_str(),
            other.to_string(),
            Some(PipelineStage::Validating),
        ),
    }
}

/// Axum handler for `POST /api/inspect`.
///
/// # Errors
///
/// Returns `ApiTransportError` on validation or auth failure.
#[utoipa::path(
    post,
    path = "/api/inspect",
    request_body = InspectRequest,
    responses(
        (status = 200, description = "Validated PSD inspection summary", body = InspectResponse),
        (status = 400, description = "Invalid or missing PSD", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 401, description = "Unauthorized", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 403, description = "Forbidden (CSRF or cross-origin)", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 500, description = "Unexpected controller failure", body = crate::surface_api_schema_view::ErrorResponse)
    )
)]
pub async fn inspect_handler(
    State(controller): State<InspectController>,
    headers: HeaderMap,
    ApiJson(request): ApiJson<InspectRequest>,
) -> Result<Json<InspectResponse>, ApiTransportError> {
    let response =
        tokio::task::spawn_blocking(move || controller.inspect_input(&headers, &request))
            .await
            .map_err(|err| {
                ApiTransportError::new(
                    StatusCode::INTERNAL_SERVER_ERROR,
                    SystemErrorCode::ValidationFailed.as_str(),
                    format!("Inspect task failed: {err}"),
                    Some(PipelineStage::Validating),
                )
            })??;
    Ok(Json(response))
}
