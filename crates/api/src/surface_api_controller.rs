//! Axum HTTP surface for the local PSD Timelapse transport boundary.
//!
//! Delegates every operation to `ISystemAggregate` and `ScriptingAggregate`.
//! Mirrors controller state without duplicating state logic, and answers every
//! failure with the unified dashboard error envelope `{"error": {"code",
//! "message", "stage"}}`.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use axum::Router;
use axum::extract::rejection::JsonRejection;
use axum::extract::{DefaultBodyLimit, FromRequest, Path as AxumPath, Request, State};
use axum::http::{HeaderMap, HeaderValue, Method, StatusCode};
use axum::middleware;
use axum::response::{IntoResponse, Json, Response};
use axum::routing::{get, post};
use serde::de::DeserializeOwned;
use tower_http::cors::{AllowOrigin, Any, CorsLayer};
use utoipa::OpenApi;

use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use psd_shared::utility_common_auth::{
    configured_auth_token, configured_auth_username, configured_password_hash, login_configured,
    verify_password,
};
use psd_shared::utility_common_network::extra_cors_origins;
use psd_shared::utility_common_output_policy::{
    any_output_allowed, resolve_for_write, under_managed_root,
};
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::{SystemControllerError, SystemErrorCode};
use psd_system::taxonomy_system_request_vo::SystemRequestVO;
use psd_system::taxonomy_system_vo::{MessageVO, RenderRequestVO, SystemConfigVO};

use crate::surface_api_auth_controller::{
    authorize_mutating_request, constant_time_str_eq, is_loopback_origin,
};
use crate::surface_api_events_controller::{
    __path_events_handler, EventsController, events_handler,
};
use crate::surface_api_inspect_controller::{
    __path_inspect_handler, InspectController, inspect_handler,
};
use crate::surface_api_output_controller::{
    __path_download_output_handler, __path_output_meta_handler, OutputController,
    download_output_handler, output_meta_handler,
};
use crate::surface_api_request_controller::request_id_middleware;
use crate::surface_api_response_view::{
    ApiErrorCode, ApiTransportError, config_payload, error_envelope_for_status, invalid_run_id,
    parse_run_id, progress_payload, run_handle_payload, run_not_found, run_result_payload,
    transport_error, transport_error_from_controller, validate_input_path,
};
use crate::surface_api_run_controller::{
    __path_get_view_handler, __path_list_runs_handler, RunViewController, get_view_handler,
    list_runs_handler,
};
use crate::surface_api_schema_view::{
    CancelResponse, ConfigResponse, ErrorDetail, ErrorResponse, HealthResponse,
    InspectBoundsResponse, InspectLayerResponse, InspectRequest, InspectResponse,
    InspectSummaryResponse, ListRunsItemResponse, LoginRequest, LoginResponse, OutputMetaResponse,
    ProgressResponse, RunErrorDetail, RunHandleResponse, RunListResponse, RunResultResponse,
    RunViewResponse, StartRenderRequest, UploadResponse,
};
use crate::surface_api_upload_controller::{
    __path_upload_handler, MAX_UPLOAD_BYTES, UploadController, upload_handler,
};
use crate::taxonomy_api_utility_constant::ALLOW_ANY_OUTPUT_ENV_VAR;

/// OpenAPI 3.0 document for the PSD Timelapse API.
#[derive(OpenApi)]
#[openapi(
    info(title = "PSD Timelapse API", version = "0.1.0"),
    paths(
        health_handler,
        config_handler,
        login_handler,
        start_render_handler,
        list_runs_handler,
        get_result_handler,
        get_progress_handler,
        get_view_handler,
        events_handler,
        cancel_render_handler,
        retry_render_handler,
        download_output_handler,
        output_meta_handler,
        inspect_handler,
        upload_handler,
    ),
    components(schemas(
        ErrorDetail,
        ErrorResponse,
        HealthResponse,
        ConfigResponse,
        LoginRequest,
        LoginResponse,
        StartRenderRequest,
        InspectRequest,
        RunHandleResponse,
        CancelResponse,
        ProgressResponse,
        RunErrorDetail,
        RunResultResponse,
        RunViewResponse,
        ListRunsItemResponse,
        RunListResponse,
        OutputMetaResponse,
        InspectBoundsResponse,
        InspectLayerResponse,
        InspectSummaryResponse,
        InspectResponse,
        UploadResponse,
    ))
)]
pub struct ApiOpenApiDoc;

impl ApiOpenApiDoc {
    /// Build the OpenAPI 3.0 document for the PSD Timelapse API.
    #[must_use]
    pub fn document() -> utoipa::openapi::OpenApi {
        Self::openapi()
    }
}

/// JSON extractor that maps malformed payloads to the unified 400 error envelope.
pub struct ApiJson<T>(pub T);

#[axum::async_trait]
impl<S, T> FromRequest<S> for ApiJson<T>
where
    T: DeserializeOwned,
    S: Send + Sync,
{
    type Rejection = ApiTransportError;

    async fn from_request(req: Request, state: &S) -> Result<Self, Self::Rejection> {
        match Json::<T>::from_request(req, state).await {
            Ok(Json(value)) => Ok(Self(value)),
            Err(rejection) => Err(map_json_rejection(&rejection)),
        }
    }
}

fn map_json_rejection(rejection: &JsonRejection) -> ApiTransportError {
    ApiTransportError::new(
        StatusCode::BAD_REQUEST,
        ApiErrorCode::RequestInvalid.as_str(),
        format!("Malformed request payload: {rejection}"),
        None,
    )
}

/// Expose the System and Scripting aggregates as a local HTTP transport boundary.
#[derive(Clone)]
pub struct ApiController {
    orchestrator: Arc<dyn ISystemAggregate>,
    scripting: Arc<dyn ScriptingAggregate>,
}

impl ApiController {
    /// Construct an `ApiController` wired onto `ISystemAggregate` and `ScriptingAggregate`.
    #[must_use]
    pub fn new(
        orchestrator: Arc<dyn ISystemAggregate>,
        scripting: Arc<dyn ScriptingAggregate>,
    ) -> Self {
        Self {
            orchestrator,
            scripting,
        }
    }

    /// Build the Axum `Router` with all `/api` routes, `/openapi.json`, CORS, and correlation middleware.
    pub fn router(&self) -> Router {
        let inspect_ctrl =
            InspectController::new(Arc::clone(&self.scripting), Arc::clone(&self.orchestrator));
        let output_ctrl = OutputController::new(Arc::clone(&self.orchestrator));
        let run_ctrl = RunViewController::new(Arc::clone(&self.orchestrator));
        let events_ctrl = EventsController::new(Arc::clone(&self.orchestrator));
        let upload_ctrl = UploadController::new(Arc::clone(&self.orchestrator));

        let core_routes = Router::new()
            .route("/api/health", get(health_handler))
            .route("/api/config", get(config_handler))
            .route("/api/auth/login", post(login_handler))
            .route("/api/renders", post(start_render_handler))
            .route("/api/renders/:run_id", get(get_result_handler))
            .route("/api/renders/:run_id/progress", get(get_progress_handler))
            .route("/api/renders/:run_id/cancel", post(cancel_render_handler))
            .route("/api/renders/:run_id/retry", post(retry_render_handler))
            .with_state(self.clone());

        let inspect_routes = Router::new()
            .route("/api/inspect", post(inspect_handler))
            .with_state(inspect_ctrl);

        let output_routes = Router::new()
            .route("/api/renders/:run_id/output", get(download_output_handler))
            .route("/api/renders/:run_id/output/meta", get(output_meta_handler))
            .with_state(output_ctrl);

        let run_routes = Router::new()
            .route("/api/renders", get(list_runs_handler))
            .route("/api/renders/:run_id/view", get(get_view_handler))
            .with_state(run_ctrl);

        let events_routes = Router::new()
            .route("/api/renders/:run_id/events", get(events_handler))
            .with_state(events_ctrl);

        let upload_routes = Router::new()
            .route("/api/upload", post(upload_handler))
            .layer(DefaultBodyLimit::max(MAX_UPLOAD_BYTES + 1024 * 1024))
            .with_state(upload_ctrl);

        let extra_origins = extra_cors_origins();
        let cors = CorsLayer::new()
            .allow_origin(AllowOrigin::predicate(
                move |origin: &HeaderValue, _parts| {
                    origin.to_str().is_ok_and(|value| {
                        is_loopback_origin(value)
                            || extra_origins.iter().any(|allowed| allowed == value)
                    })
                },
            ))
            .allow_methods([Method::GET, Method::POST, Method::OPTIONS])
            .allow_headers(Any);

        Router::new()
            .route("/openapi.json", get(openapi_handler))
            .merge(core_routes)
            .merge(inspect_routes)
            .merge(output_routes)
            .merge(run_routes)
            .merge(events_routes)
            .merge(upload_routes)
            .fallback(fallback_handler)
            .layer(cors)
            .layer(middleware::from_fn(request_id_middleware))
    }

    /// Service liveness and current controller state.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` if the System aggregate fails.
    pub fn health(&self) -> Result<HealthResponse, ApiTransportError> {
        let response = self
            .orchestrator
            .execute(SystemRequestVO::get_state(None))
            .map_err(|err| transport_error(&err))?;
        let state = response.state.unwrap_or(PipelineStage::Idle);
        Ok(HealthResponse {
            status: "ok".to_owned(),
            state: state.as_str().to_owned(),
        })
    }

    /// Validate username + password and return the configured bearer token.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` (400 if login unconfigured, 401 on invalid credentials).
    pub fn login(&self, request: &LoginRequest) -> Result<LoginResponse, ApiTransportError> {
        if !login_configured() {
            return Err(ApiTransportError::new(
                StatusCode::BAD_REQUEST,
                ApiErrorCode::RequestInvalid.as_str(),
                "Login is not configured (PSD_AUTH_USERNAME / PSD_AUTH_PASSWORD_HASH)",
                None,
            ));
        }
        let expected_user = configured_auth_username();
        let stored_hash = configured_password_hash();
        let token = configured_auth_token();
        verify_login_with(request, &expected_user, &stored_hash, &token)
    }

    /// Return validated local System configuration.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` if configuration cannot be loaded.
    pub fn get_config(&self) -> Result<ConfigResponse, ApiTransportError> {
        let response = self
            .orchestrator
            .execute(SystemRequestVO::load_config())
            .map_err(|err| transport_error(&err))?;
        let config = response.config.ok_or_else(|| {
            transport_error_from_controller(&SystemControllerError::new(
                SystemErrorCode::ConfigInvalid,
                MessageVO::new("Configuration not available"),
                PipelineStage::Failed,
            ))
        })?;
        Ok(config_payload(&config))
    }

    /// Start one render and return its handle.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` on auth failure, invalid output path, or
    /// controller error.
    ///
    /// Relative `input_path` values (e.g. the workspace-relative
    /// `uploads/<uuid>.psd` returned by `POST /api/upload`) are resolved
    /// against the configured workspace directory; a relative path cannot be
    /// resolved when the system configuration is unavailable (500).
    pub fn start_render(
        &self,
        headers: &HeaderMap,
        request: &StartRenderRequest,
    ) -> Result<RunHandleResponse, ApiTransportError> {
        authorize_mutating_request(headers)?;
        // Load the config once and derive both the managed output dirs and
        // the resolved input path from that single snapshot.
        let config = load_config_optional(&self.orchestrator);
        let managed_dirs = managed_output_dirs_from(config.as_ref());
        let output_path = validated_output_path(request.output_path.as_deref(), &managed_dirs)?;
        validate_input_path(&request.input_path)?;

        let resolved_input = resolve_workspace_input(config.as_ref(), &request.input_path)?;
        let mut render_req = RenderRequestVO::new(PsdFilePathVO::new(resolved_input))
            .map_err(|err| transport_error(&err))?;
        render_req.output_path = output_path;

        let response = self
            .orchestrator
            .execute(SystemRequestVO::start_render(render_req, None))
            .map_err(|err| transport_error(&err))?;
        let handle = response.handle.ok_or_else(|| {
            transport_error_from_controller(&SystemControllerError::new(
                SystemErrorCode::ValidationFailed,
                MessageVO::new("Render did not return a handle"),
                PipelineStage::Failed,
            ))
        })?;
        Ok(run_handle_payload(&handle))
    }

    /// Return one run's progress snapshot.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` on invalid or unknown `run_id`.
    pub fn get_progress(&self, run_id: &str) -> Result<ProgressResponse, ApiTransportError> {
        let identifier = parse_run_id(run_id).ok_or_else(|| invalid_run_id(run_id))?;
        let response = self
            .orchestrator
            .execute(SystemRequestVO::get_progress(Some(identifier)))
            .map_err(|err| transport_error(&err))?;
        let snapshot = response.progress.ok_or_else(|| run_not_found(run_id))?;
        Ok(progress_payload(&snapshot))
    }

    /// Return terminal run evidence, or 404 if not available.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` on invalid or unknown `run_id`.
    pub fn get_result(&self, run_id: &str) -> Result<RunResultResponse, ApiTransportError> {
        let identifier = parse_run_id(run_id).ok_or_else(|| invalid_run_id(run_id))?;
        let response = self
            .orchestrator
            .execute(SystemRequestVO::get_run_result(Some(identifier)))
            .map_err(|err| transport_error(&err))?;
        let result = response.result.ok_or_else(|| run_not_found(run_id))?;
        Ok(run_result_payload(&result))
    }

    /// Request cancellation of one run.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` on auth failure, invalid `run_id`, unknown
    /// run (404), or controller failure.
    pub fn cancel_render(
        &self,
        headers: &HeaderMap,
        run_id: &str,
    ) -> Result<CancelResponse, ApiTransportError> {
        authorize_mutating_request(headers)?;
        let identifier = parse_run_id(run_id).ok_or_else(|| invalid_run_id(run_id))?;
        // The system layer returns `cancelled: false` when nothing matches.
        // Pre-check with `run_known` so we still return 404 for genuinely
        // unknown run ids (per DS-API-006), while allowing queued runs to
        // cancel through (B3 regression).
        if !self.run_known(identifier) {
            return Err(run_not_found(run_id));
        }
        let response = self
            .orchestrator
            .execute(SystemRequestVO::cancel_render(Some(identifier)))
            .map_err(|err| transport_error(&err))?;
        Ok(CancelResponse {
            cancelled: response.cancelled,
        })
    }

    /// Return `true` when the system layer knows this run in any state
    /// (queued, active, or terminal).
    fn run_known(&self, run_id: Uuid) -> bool {
        let id_str = run_id.value.to_string();
        let Ok(response) = self.orchestrator.execute(SystemRequestVO::list_runs()) else {
            return false;
        };
        let list = response.runs_list.unwrap_or_default();
        list.iter().any(|item| item.run_id == id_str)
    }

    /// Retry one terminal run and return its new handle.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` on auth failure, invalid/unknown `run_id` or active job conflict.
    pub fn retry_render(
        &self,
        headers: &HeaderMap,
        run_id: &str,
    ) -> Result<RunHandleResponse, ApiTransportError> {
        authorize_mutating_request(headers)?;
        let identifier = parse_run_id(run_id).ok_or_else(|| invalid_run_id(run_id))?;
        let response = self
            .orchestrator
            .execute(SystemRequestVO::retry_render(Some(identifier), None))
            .map_err(|err| transport_error(&err))?;
        let handle = response.handle.ok_or_else(|| run_not_found(run_id))?;
        Ok(run_handle_payload(&handle))
    }
}

/// Verify login credentials against explicit expected username, password hash, and bearer token.
///
/// # Errors
///
/// Returns `ApiTransportError` (401) on invalid credentials.
pub fn verify_login_with(
    request: &LoginRequest,
    expected_user: &str,
    stored_hash: &str,
    auth_token: &str,
) -> Result<LoginResponse, ApiTransportError> {
    let password_ok = verify_password(&request.password, stored_hash);
    let username_ok = constant_time_str_eq(expected_user, &request.username);
    if !(username_ok && password_ok) {
        return Err(ApiTransportError::new(
            StatusCode::UNAUTHORIZED,
            ApiErrorCode::RequestInvalid.as_str(),
            "Invalid credentials",
            None,
        ));
    }
    Ok(LoginResponse {
        token: auth_token.to_owned(),
        token_type: "bearer".to_owned(),
    })
}

/// Validate `output_path` against managed output directories unless overridden.
///
/// # Errors
///
/// Returns `ApiTransportError` (400 `REQUEST_INVALID`) when the path has a
/// non-`.mp4` suffix, points to a directory, or resolves outside `managed_dirs`.
pub fn validated_output_path(
    raw: Option<&str>,
    managed_dirs: &[PathBuf],
) -> Result<Option<FilePath>, ApiTransportError> {
    validated_output_path_with(raw, managed_dirs, any_output_allowed())
}

/// Validate `output_path` against `managed_dirs` with an explicit override flag.
///
/// # Errors
///
/// Returns `ApiTransportError` (400 `REQUEST_INVALID`) when the path has a
/// non-`.mp4` suffix, points to a directory, or resolves outside `managed_dirs`
/// while `allow_any_output` is `false`.
pub fn validated_output_path_with(
    raw: Option<&str>,
    managed_dirs: &[PathBuf],
    allow_any_output: bool,
) -> Result<Option<FilePath>, ApiTransportError> {
    let Some(raw_str) = raw else {
        return Ok(None);
    };
    let candidate = Path::new(raw_str);
    let is_mp4 = candidate
        .extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| ext.eq_ignore_ascii_case("mp4"));
    if !is_mp4 {
        return Err(rejected_output_path(raw_str, "must point to an .mp4 file"));
    }
    let resolved = resolve_for_write(candidate);
    if resolved.as_os_str().is_empty() {
        return Err(rejected_output_path(
            raw_str,
            "could not be safely resolved",
        ));
    }
    if resolved.is_dir() || candidate.is_dir() {
        return Err(rejected_output_path(raw_str, "must not be a directory"));
    }
    if allow_any_output || under_managed_root(&resolved, managed_dirs).is_some() {
        return Ok(Some(FilePath::new(resolved.to_string_lossy().into_owned())));
    }
    let names = managed_dirs
        .iter()
        .map(|dir| dir.display().to_string())
        .collect::<Vec<_>>()
        .join(", ");
    Err(ApiTransportError::new(
        StatusCode::BAD_REQUEST,
        ApiErrorCode::RequestInvalid.as_str(),
        format!(
            "output_path resolves outside the managed output directories: {raw_str} -> {} (allowed under: {names}; set {ALLOW_ANY_OUTPUT_ENV_VAR}=1 to override)",
            resolved.display()
        ),
        None,
    ))
}

fn rejected_output_path(raw: &str, reason: &str) -> ApiTransportError {
    ApiTransportError::new(
        StatusCode::BAD_REQUEST,
        ApiErrorCode::RequestInvalid.as_str(),
        format!("output_path {reason}: {raw}"),
        None,
    )
}

/// Load the system configuration once per request, returning `None` when the
/// aggregate cannot load a config so callers can decide whether to fall back
/// (output confinement) or fail fast (path resolution).
#[must_use]
pub fn load_config_optional(orchestrator: &Arc<dyn ISystemAggregate>) -> Option<SystemConfigVO> {
    orchestrator
        .execute(SystemRequestVO::load_config())
        .ok()
        .and_then(|response| response.config)
}

/// Derive the managed output directories from a config snapshot, falling back
/// to the XDG data dir when the config is unavailable.
#[must_use]
pub fn managed_output_dirs_from(config: Option<&SystemConfigVO>) -> Vec<PathBuf> {
    match config {
        Some(config) => vec![
            PathBuf::from(&config.output_dir.value),
            PathBuf::from(&config.workspace_dir.value),
            XDGPaths::data_dir(),
        ],
        None => vec![XDGPaths::data_dir()],
    }
}

/// Resolve `input_path` against the configured workspace directory when it is
/// relative, so an upload response (`uploads/<uuid>.psd`) works verbatim.
///
/// # Errors
///
/// Returns `ApiTransportError` (`500` `CONTROLLER_ERROR`) when a relative
/// path is given but no config snapshot is available to resolve it against.
/// Absolute paths are returned unchanged without consulting the config.
pub fn resolve_workspace_input(
    config: Option<&SystemConfigVO>,
    input_path: &str,
) -> Result<String, ApiTransportError> {
    let candidate = Path::new(input_path);
    if candidate.is_absolute() {
        return Ok(input_path.to_owned());
    }
    let Some(config) = config else {
        return Err(ApiTransportError::new(
            StatusCode::INTERNAL_SERVER_ERROR,
            ApiErrorCode::ControllerError.as_str(),
            "Failed to load configuration for path resolution",
            None,
        ));
    };
    Ok(PathBuf::from(&config.workspace_dir.value)
        .join(candidate)
        .to_string_lossy()
        .into_owned())
}

async fn openapi_handler() -> Json<utoipa::openapi::OpenApi> {
    Json(ApiOpenApiDoc::document())
}

async fn fallback_handler() -> Response {
    let envelope = error_envelope_for_status(StatusCode::NOT_FOUND, "Not Found");
    (StatusCode::NOT_FOUND, Json(envelope)).into_response()
}

/// Axum handler for `GET /api/health`.
#[utoipa::path(
    get,
    path = "/api/health",
    responses(
        (status = 200, description = "Service liveness and controller state", body = HealthResponse),
        (status = 500, description = "Unexpected controller failure", body = ErrorResponse)
    )
)]
pub async fn health_handler(
    State(controller): State<ApiController>,
) -> Result<Json<HealthResponse>, ApiTransportError> {
    controller.health().map(Json)
}

/// Axum handler for `GET /api/config`.
#[utoipa::path(
    get,
    path = "/api/config",
    responses(
        (status = 200, description = "Validated local configuration", body = ConfigResponse),
        (status = 400, description = "Invalid configuration", body = ErrorResponse),
        (status = 500, description = "Unexpected controller failure", body = ErrorResponse)
    )
)]
pub async fn config_handler(
    State(controller): State<ApiController>,
) -> Result<Json<ConfigResponse>, ApiTransportError> {
    controller.get_config().map(Json)
}

/// Axum handler for `POST /api/auth/login`.
#[utoipa::path(
    post,
    path = "/api/auth/login",
    request_body = LoginRequest,
    responses(
        (status = 200, description = "Authenticated bearer token", body = LoginResponse),
        (status = 400, description = "Login not configured or malformed payload", body = ErrorResponse),
        (status = 401, description = "Invalid credentials", body = ErrorResponse)
    )
)]
pub async fn login_handler(
    State(controller): State<ApiController>,
    ApiJson(request): ApiJson<LoginRequest>,
) -> Result<Json<LoginResponse>, ApiTransportError> {
    controller.login(&request).map(Json)
}

/// Axum handler for `POST /api/renders`.
#[utoipa::path(
    post,
    path = "/api/renders",
    request_body = StartRenderRequest,
    responses(
        (status = 200, description = "Accepted render handle", body = RunHandleResponse),
        (status = 400, description = "Malformed request or disallowed output path", body = ErrorResponse),
        (status = 401, description = "Unauthorized", body = ErrorResponse),
        (status = 403, description = "Forbidden (CSRF or cross-origin)", body = ErrorResponse),
        (status = 409, description = "Active job conflict", body = ErrorResponse),
        (status = 500, description = "Unexpected controller failure", body = ErrorResponse)
    )
)]
pub async fn start_render_handler(
    State(controller): State<ApiController>,
    headers: HeaderMap,
    ApiJson(request): ApiJson<StartRenderRequest>,
) -> Result<Json<RunHandleResponse>, ApiTransportError> {
    controller.start_render(&headers, &request).map(Json)
}

/// Axum handler for `GET /api/renders/{run_id}`.
#[utoipa::path(
    get,
    path = "/api/renders/{run_id}",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "Terminal run evidence", body = RunResultResponse),
        (status = 400, description = "Malformed run id", body = ErrorResponse),
        (status = 404, description = "Unknown run", body = ErrorResponse),
        (status = 500, description = "Unexpected controller failure", body = ErrorResponse)
    )
)]
pub async fn get_result_handler(
    State(controller): State<ApiController>,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Json<RunResultResponse>, ApiTransportError> {
    controller.get_result(&run_id).map(Json)
}

/// Axum handler for `GET /api/renders/{run_id}/progress`.
#[utoipa::path(
    get,
    path = "/api/renders/{run_id}/progress",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "Monotonic progress snapshot", body = ProgressResponse),
        (status = 400, description = "Malformed run id", body = ErrorResponse),
        (status = 404, description = "Unknown run", body = ErrorResponse),
        (status = 500, description = "Unexpected controller failure", body = ErrorResponse)
    )
)]
pub async fn get_progress_handler(
    State(controller): State<ApiController>,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Json<ProgressResponse>, ApiTransportError> {
    controller.get_progress(&run_id).map(Json)
}

/// Axum handler for `POST /api/renders/{run_id}/cancel`.
#[utoipa::path(
    post,
    path = "/api/renders/{run_id}/cancel",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "Cancellation status", body = CancelResponse),
        (status = 400, description = "Malformed run id", body = ErrorResponse),
        (status = 401, description = "Unauthorized", body = ErrorResponse),
        (status = 403, description = "Forbidden (CSRF or cross-origin)", body = ErrorResponse),
        (status = 404, description = "Unknown run", body = ErrorResponse)
    )
)]
pub async fn cancel_render_handler(
    State(controller): State<ApiController>,
    headers: HeaderMap,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Json<CancelResponse>, ApiTransportError> {
    controller.cancel_render(&headers, &run_id).map(Json)
}

/// Axum handler for `POST /api/renders/{run_id}/retry`.
#[utoipa::path(
    post,
    path = "/api/renders/{run_id}/retry",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "Retried render handle", body = RunHandleResponse),
        (status = 400, description = "Malformed run id", body = ErrorResponse),
        (status = 401, description = "Unauthorized", body = ErrorResponse),
        (status = 403, description = "Forbidden (CSRF or cross-origin)", body = ErrorResponse),
        (status = 404, description = "Unknown run", body = ErrorResponse),
        (status = 409, description = "Active job conflict", body = ErrorResponse)
    )
)]
pub async fn retry_render_handler(
    State(controller): State<ApiController>,
    headers: HeaderMap,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Json<RunHandleResponse>, ApiTransportError> {
    controller.retry_render(&headers, &run_id).map(Json)
}
