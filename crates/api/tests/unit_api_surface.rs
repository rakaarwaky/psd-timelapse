//! Unit tests for API response views, auth helpers, output confinement, and validation.

use std::fs;
use std::path::PathBuf;
use std::sync::Arc;

use axum::http::{HeaderMap, HeaderValue, StatusCode};
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_error::ScriptingError;
use psd_scripting::taxonomy_scripting_vo::{
    LayerClassificationVO, LayerVO, PsdInfoVO, RevealStyleVO, ScriptingRequestVO,
    ScriptingResponseVO,
};
use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::{
    SystemControllerError, SystemDomainError, SystemErrorCode,
};
use psd_system::taxonomy_system_request_vo::{
    SystemOperationVO, SystemRequestVO, SystemResponseVO,
};
use psd_system::taxonomy_system_vo::{
    CodecVO, CrfVO, MessageVO, PixelDimension, PixelFormatVO, PresetVO, ProgressSnapshotVO,
    RunErrorVO, RunResultVO, SystemConfigVO, Timestamp,
};
use tempfile::tempdir;

use psd_api::surface_api_auth_controller::{
    authorize_mutating_request_with, constant_time_str_eq, issue_session_jwt, verify_session_jwt,
};
use psd_api::surface_api_controller::validated_output_path;
use psd_api::surface_api_inspect_controller::InspectController;
use psd_api::surface_api_response_view::{
    ApiErrorCode, ApiTransportError, error_envelope, error_envelope_for_status, inspect_payload,
    invalid_run_id, output_meta_payload, parse_run_id, run_not_found, status_for_code,
    transport_error, unexpected_error_message,
};
use psd_api::surface_api_run_controller::run_view_payload;
use psd_api::surface_api_schema_view::InspectRequest;
use psd_api::surface_api_upload_controller::UploadController;

struct StubSystem {
    config: SystemConfigVO,
}

impl ISystemAggregate for StubSystem {
    fn execute(&self, request: SystemRequestVO) -> Result<SystemResponseVO, SystemDomainError> {
        let mut resp = SystemResponseVO::new(request.operation);
        if request.operation == SystemOperationVO::LoadConfig {
            resp.config = Some(self.config.clone());
        }
        Ok(resp)
    }
}

struct StubScripting;

impl ScriptingAggregate for StubScripting {
    fn execute(&self, request: ScriptingRequestVO) -> Result<ScriptingResponseVO, ScriptingError> {
        Ok(ScriptingResponseVO::new(request.operation))
    }
}

#[test]
fn test_status_mapping_and_error_envelopes() {
    assert_eq!(
        status_for_code(SystemErrorCode::ActiveJobConflict),
        StatusCode::CONFLICT
    );
    assert_eq!(
        status_for_code(SystemErrorCode::OutputUnavailable),
        StatusCode::CONFLICT
    );
    assert_eq!(
        status_for_code(SystemErrorCode::InputMissing),
        StatusCode::BAD_REQUEST
    );
    assert_eq!(
        status_for_code(SystemErrorCode::InputUnsupported),
        StatusCode::BAD_REQUEST
    );
    assert_eq!(
        status_for_code(SystemErrorCode::ConfigInvalid),
        StatusCode::BAD_REQUEST
    );
    assert_eq!(
        status_for_code(SystemErrorCode::ValidationFailed),
        StatusCode::BAD_REQUEST
    );
    assert_eq!(
        status_for_code(SystemErrorCode::EncodingFailed),
        StatusCode::INTERNAL_SERVER_ERROR
    );

    let env_404 = error_envelope_for_status(StatusCode::NOT_FOUND, "missing");
    assert_eq!(env_404.error.code, ApiErrorCode::RunNotFound.as_str());
    assert_eq!(env_404.error.stage, None);

    let env_400 = error_envelope_for_status(StatusCode::BAD_REQUEST, "bad");
    assert_eq!(env_400.error.code, ApiErrorCode::RequestInvalid.as_str());

    let env_500 = error_envelope_for_status(StatusCode::INTERNAL_SERVER_ERROR, "boom");
    assert_eq!(env_500.error.code, ApiErrorCode::ControllerError.as_str());

    let ctrl_err = SystemDomainError::Controller(SystemControllerError::new(
        SystemErrorCode::ActiveJobConflict,
        MessageVO::new("busy"),
        PipelineStage::Compositing,
    ));
    let mapped = transport_error(&ctrl_err);
    assert_eq!(mapped.status_code, StatusCode::CONFLICT);
    assert_eq!(mapped.code, "ACTIVE_JOB_CONFLICT");
    assert_eq!(mapped.stage, Some(PipelineStage::Compositing));

    let env = error_envelope("X", "msg", Some(PipelineStage::Encoding));
    assert_eq!(env.error.stage.as_deref(), Some("encoding"));
}

#[test]
fn test_unexpected_error_message_respects_hosted_flag() {
    assert_eq!(
        unexpected_error_message("/secret/path boom", false, "req-1"),
        "/secret/path boom"
    );
    assert_eq!(
        unexpected_error_message("/secret/path boom", true, "req-1"),
        "Internal error req-1"
    );
    assert_eq!(
        unexpected_error_message("boom", true, ""),
        "Internal error no-request-id"
    );
}

#[test]
fn test_parse_run_id_and_run_helpers() {
    let valid = Uuid::new();
    let parsed = parse_run_id(&valid.value.to_string());
    assert_eq!(parsed, Some(valid));
    assert_eq!(parse_run_id("not-a-uuid"), None);

    let bad = invalid_run_id("xyz");
    assert_eq!(bad.status_code, StatusCode::BAD_REQUEST);
    assert_eq!(bad.code, "REQUEST_INVALID");

    let nf = run_not_found("abc");
    assert_eq!(nf.status_code, StatusCode::NOT_FOUND);
    assert_eq!(nf.code, "RUN_NOT_FOUND");
}

#[test]
fn test_output_path_confinement() {
    let dir = tempdir().expect("tempdir");
    let managed = dir.path().join("managed");
    let outside = dir.path().join("outside");
    fs::create_dir_all(&managed).expect("create managed");
    fs::create_dir_all(&outside).expect("create outside");

    let managed_list = vec![managed.clone()];

    // None passes through as None
    assert_eq!(
        validated_output_path(None, &managed_list).expect("none"),
        None
    );

    // Non-.mp4 rejected
    let err = validated_output_path(
        Some(managed.join("out.mov").to_str().expect("str")),
        &managed_list,
    )
    .expect_err("non-mp4");
    assert_eq!(err.status_code, StatusCode::BAD_REQUEST);

    // Existing directory rejected even if named .mp4
    let dir_mp4 = managed.join("dir.mp4");
    fs::create_dir_all(&dir_mp4).expect("dir.mp4");
    let err_dir = validated_output_path(Some(dir_mp4.to_str().expect("str")), &managed_list)
        .expect_err("dir");
    assert_eq!(err_dir.status_code, StatusCode::BAD_REQUEST);

    // Outside managed dir rejected
    let outside_mp4 = outside.join("escape.mp4");
    let err_out = validated_output_path(Some(outside_mp4.to_str().expect("str")), &managed_list)
        .expect_err("outside");
    assert_eq!(err_out.status_code, StatusCode::BAD_REQUEST);

    // Inside managed dir accepted
    let inside_mp4 = managed.join("ok.mp4");
    let ok = validated_output_path(Some(inside_mp4.to_str().expect("str")), &managed_list)
        .expect("inside");
    assert!(ok.is_some());
}

#[test]
fn test_jwt_and_constant_time_auth_helpers() {
    assert!(constant_time_str_eq("alpha", "alpha"));
    assert!(!constant_time_str_eq("alpha", "beta"));

    let token = issue_session_jwt("alice", "super-secret-key", 4_102_444_800).expect("mint jwt");
    let claims = verify_session_jwt(&token, "super-secret-key").expect("verify jwt");
    assert_eq!(claims.sub, "alice");

    let bad = verify_session_jwt(&token, "wrong-secret").expect_err("wrong secret");
    assert_eq!(bad.status_code, StatusCode::UNAUTHORIZED);
}

#[test]
fn test_authorize_mutating_request_policy() {
    let headers = HeaderMap::new();

    // Local default with no tokens configured is a no-op
    assert!(authorize_mutating_request_with(&headers, "", "").is_ok());

    // Missing bearer -> 401
    let err =
        authorize_mutating_request_with(&headers, "secret-token", "csrf-token").expect_err("401");
    assert_eq!(err.status_code, StatusCode::UNAUTHORIZED);

    // Valid bearer, missing CSRF -> 403
    let mut bearer_only = HeaderMap::new();
    bearer_only.insert(
        "Authorization",
        HeaderValue::from_static("Bearer secret-token"),
    );
    let err_csrf = authorize_mutating_request_with(&bearer_only, "secret-token", "csrf-token")
        .expect_err("403 csrf");
    assert_eq!(err_csrf.status_code, StatusCode::FORBIDDEN);

    // Valid bearer + CSRF + cross-origin -> 403
    let mut cross_origin = bearer_only.clone();
    cross_origin.insert("X-CSRF-Token", HeaderValue::from_static("csrf-token"));
    cross_origin.insert("Origin", HeaderValue::from_static("https://evil.example"));
    let err_origin = authorize_mutating_request_with(&cross_origin, "secret-token", "csrf-token")
        .expect_err("403 origin");
    assert_eq!(err_origin.status_code, StatusCode::FORBIDDEN);

    // Valid bearer + CSRF + loopback origin -> 200
    let mut local_origin = bearer_only;
    local_origin.insert("X-CSRF-Token", HeaderValue::from_static("csrf-token"));
    local_origin.insert("Origin", HeaderValue::from_static("http://127.0.0.1:5173"));
    assert!(authorize_mutating_request_with(&local_origin, "secret-token", "csrf-token").is_ok());
}

#[test]
fn test_inspect_and_upload_validation() {
    let dir = tempdir().expect("tempdir");
    let config = SystemConfigVO {
        output_size: PixelDimension::new(1920, 1080),
        frame_rate: FrameRate::new(30.0),
        codec: CodecVO::default(),
        crf: CrfVO::default(),
        preset: PresetVO::default(),
        pixel_format: PixelFormatVO::default(),
        output_dir: FilePath::new(dir.path().to_string_lossy().into_owned()),
        workspace_dir: FilePath::new(dir.path().to_string_lossy().into_owned()),
        cleanup_on_failure: true,
    };

    let inspect = InspectController::new(Arc::new(StubScripting));
    let headers = HeaderMap::new();

    // Parent traversal rejected
    let err_trav = inspect
        .inspect_input(
            &headers,
            &InspectRequest {
                input_path: "../secret.psd".to_owned(),
            },
        )
        .expect_err("traversal");
    assert_eq!(err_trav.code, "INPUT_UNSUPPORTED");

    // Non-PSD rejected
    let err_ext = inspect
        .inspect_input(
            &headers,
            &InspectRequest {
                input_path: "image.png".to_owned(),
            },
        )
        .expect_err("suffix");
    assert_eq!(err_ext.code, "INPUT_UNSUPPORTED");

    // Missing PSD rejected
    let err_missing = inspect
        .inspect_input(
            &headers,
            &InspectRequest {
                input_path: dir
                    .path()
                    .join("missing.psd")
                    .to_string_lossy()
                    .into_owned(),
            },
        )
        .expect_err("missing");
    assert_eq!(err_missing.code, "INPUT_MISSING");

    let upload = UploadController::new(Arc::new(StubSystem { config }));
    let err_magic = upload
        .store_upload("bad.psd", b"NOT_A_PSD")
        .expect_err("magic");
    assert_eq!(err_magic.code, "VALIDATION_FAILED");

    let ok = upload
        .store_upload("good.psd", b"8BPS\x00\x01\x00\x00")
        .expect("valid upload");
    assert!(PathBuf::from(&ok.path).is_file());
}

#[test]
fn test_run_view_and_inspect_payloads() {
    let run_id = Uuid::new();
    let snap = ProgressSnapshotVO {
        run_id,
        progress: PipelineProgress {
            stage: PipelineStage::Compositing,
            current: 5,
            total: 10,
            message: "half".to_owned(),
        },
        message: MessageVO::new("half"),
        overall_percent: 55.0,
    };
    let view = run_view_payload(run_id, Some(&snap), None).expect("running view");
    assert_eq!(view.stage, "compositing");
    assert_eq!(view.progress, 55.0);
    assert_eq!(view.output_path, None);
    assert_eq!(view.error, None);

    let failed = RunResultVO {
        run_id,
        state: PipelineStage::Failed,
        input_path: "/tmp/in.psd".into(),
        video_path: None,
        scripting_manifest_path: None,
        animator_manifest_path: None,
        total_frames: FrameCount::new(0),
        frame_rate: FrameRate::new(30.0),
        duration: Duration::from_seconds(1.0),
        started_at: Timestamp::now(),
        ended_at: Some(Timestamp::now()),
        error: Some(RunErrorVO {
            code: SystemErrorCode::EncodingFailed,
            message: MessageVO::new("encode failed"),
            stage: PipelineStage::Encoding,
        }),
        evidence_paths: vec![],
        png_sequence: false,
    };
    let view_failed = run_view_payload(run_id, None, Some(&failed)).expect("failed view");
    assert_eq!(view_failed.stage, "failed");
    assert_eq!(view_failed.output_path, None);
    assert!(view_failed.error.is_some());

    let meta = output_meta_payload(PipelineStage::Failed, None, None);
    assert!(!meta.available);

    let info = PsdInfoVO {
        has_layers: true,
        width: 100,
        height: 200,
        layer_count: 1,
        top_level_count: 1,
    };
    let layer = LayerVO::new("l1", "Background");
    let cls = LayerClassificationVO {
        category: "background".to_owned(),
        reveal_style: RevealStyleVO::None,
        ..LayerClassificationVO::default()
    };
    let inspected = inspect_payload(&info, &[layer], &[cls]).expect("inspect payload");
    assert!(inspected.valid);
    assert_eq!(inspected.layer_count, 1);

    let mismatch: Result<_, ApiTransportError> =
        inspect_payload(&info, &[], &[LayerClassificationVO::default()]);
    assert!(mismatch.is_err());
}
