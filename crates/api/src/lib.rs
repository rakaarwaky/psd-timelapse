//! L3 API surface member for `psd-timelapse`.
//!
//! Exposes the local System and Scripting aggregates over an Axum HTTP/SSE
//! boundary with OpenAPI 3.0 schema generation (`utoipa`), request correlation
//! (`X-Request-ID`), loopback CORS, output-path confinement, multipart PSD
//! upload, and opt-in bearer/CSRF authorization.

#![forbid(unsafe_code)]

pub mod root_api_container;
pub mod surface_api_auth_controller;
pub mod surface_api_controller;
pub mod surface_api_events_controller;
pub mod surface_api_inspect_controller;
pub mod surface_api_output_controller;
pub mod surface_api_request_controller;
pub mod surface_api_response_view;
pub mod surface_api_run_controller;
pub mod surface_api_schema_view;
pub mod surface_api_upload_controller;
pub mod taxonomy_api_auth_vo;
pub mod taxonomy_api_utility_vo;

pub use root_api_container::{ApiContainer, build_api_feature};
pub use surface_api_auth_controller::{
    SessionClaims, authorize_mutating_request, constant_time_str_eq, issue_session_jwt,
    verify_session_jwt,
};
pub use surface_api_controller::{ApiController, ApiOpenApiDoc, validated_output_path};
pub use surface_api_events_controller::EventsController;
pub use surface_api_inspect_controller::InspectController;
pub use surface_api_output_controller::OutputController;
pub use surface_api_request_controller::{
    RequestController, current_async_request_id, request_id_middleware,
};
pub use surface_api_response_view::{
    ApiErrorCode, ApiTransportError, config_payload, error_envelope, error_envelope_for_status,
    inspect_payload, invalid_run_id, output_meta_payload, parse_run_id, progress_payload,
    run_handle_payload, run_not_found, run_result_payload, state_payload, status_for_code,
    transport_error, unexpected_error_message,
};
pub use surface_api_run_controller::{RunViewController, run_view_payload};
pub use surface_api_schema_view::{
    CancelResponse, ConfigResponse, ErrorDetail, ErrorResponse, HealthResponse,
    InspectBoundsResponse, InspectLayerResponse, InspectRequest, InspectResponse,
    InspectSummaryResponse, ListRunsItemResponse, LoginRequest, LoginResponse, OutputMetaResponse,
    ProgressResponse, RunErrorDetail, RunHandleResponse, RunListResponse, RunResultResponse,
    RunViewResponse, StartRenderRequest, UploadResponse,
};
pub use surface_api_upload_controller::{MAX_UPLOAD_BYTES, UploadController};
pub use taxonomy_api_auth_vo::ApiAuthVocabulary;
pub use taxonomy_api_utility_vo::ApiTransportVocabulary;
