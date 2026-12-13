//! Integration tests for the `psd-api` Axum router via `tower::ServiceExt`.

use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use axum::body::Body;
use axum::http::{Method, Request, StatusCode};
use http_body_util::BodyExt;
use psd_api::ApiContainer;
use psd_api::surface_api_controller::verify_login_with;
use psd_api::surface_api_schema_view::LoginRequest;
use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_shared::utility_common_auth::hash_password;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::{
    SystemControllerError, SystemDomainError, SystemErrorCode,
};
use psd_system::taxonomy_system_request_vo::{
    SystemOperationVO, SystemRequestVO, SystemResponseVO,
};
use psd_system::taxonomy_system_vo::{
    CodecVO, CrfVO, ListRunsItemVO, MessageVO, PixelDimension, PixelFormatVO, PresetVO,
    ProgressSnapshotVO, RunHandleVO, RunResultVO, SystemConfigVO, Timestamp,
};
use serde_json::Value;
use tempfile::tempdir;
use tower::ServiceExt;

#[derive(Default)]
struct MockState {
    config: SystemConfigVO,
    runs: HashMap<Uuid, RunResultVO>,
    progress: HashMap<Uuid, ProgressSnapshotVO>,
    conflict_on_start: bool,
}

struct MockSystem {
    state: Mutex<MockState>,
}

impl MockSystem {
    fn new(config: SystemConfigVO) -> Self {
        Self {
            state: Mutex::new(MockState {
                config,
                ..MockState::default()
            }),
        }
    }
}

impl ISystemAggregate for MockSystem {
    fn execute(&self, request: SystemRequestVO) -> Result<SystemResponseVO, SystemDomainError> {
        let mut guard = self.state.lock().expect("lock");
        let mut resp = SystemResponseVO::new(request.operation);
        match request.operation {
            SystemOperationVO::GetState => {
                resp.state = Some(PipelineStage::Idle);
            }
            SystemOperationVO::LoadConfig => {
                resp.config = Some(guard.config.clone());
            }
            SystemOperationVO::StartRender => {
                if guard.conflict_on_start {
                    return Err(SystemDomainError::Controller(SystemControllerError::new(
                        SystemErrorCode::ActiveJobConflict,
                        MessageVO::new("Render already active"),
                        PipelineStage::Compositing,
                    )));
                }
                let req = request.request.expect("render request");
                let run_id = Uuid::new();
                let handle = RunHandleVO {
                    run_id,
                    state: PipelineStage::Validating,
                    input_path: req.input_path.clone(),
                    queued: false,
                    output_path: req.output_path.clone(),
                };
                let result = RunResultVO {
                    run_id,
                    state: PipelineStage::Completed,
                    input_path: req.input_path,
                    video_path: req.output_path,
                    scripting_manifest_path: None,
                    animator_manifest_path: None,
                    total_frames: FrameCount::new(60),
                    frame_rate: FrameRate::new(30.0),
                    duration: Duration::from_seconds(2.0),
                    started_at: Timestamp::now(),
                    ended_at: Some(Timestamp::now()),
                    error: None,
                    evidence_paths: vec![],
                    png_sequence: false,
                };
                guard.runs.insert(run_id, result);
                guard.progress.insert(
                    run_id,
                    ProgressSnapshotVO {
                        run_id,
                        progress: PipelineProgress {
                            stage: PipelineStage::Completed,
                            current: 60,
                            total: 60,
                            message: "done".to_owned(),
                        },
                        message: MessageVO::new("done"),
                        overall_percent: 100.0,
                    },
                );
                resp.handle = Some(handle);
            }
            SystemOperationVO::GetRunResult => {
                if let Some(id) = request.run_id {
                    resp.result = guard.runs.get(&id).cloned();
                }
            }
            SystemOperationVO::GetProgress => {
                if let Some(id) = request.run_id {
                    resp.progress = guard.progress.get(&id).cloned();
                }
            }
            SystemOperationVO::CancelRender => {
                resp.cancelled = request
                    .run_id
                    .is_some_and(|id| guard.runs.contains_key(&id));
            }
            SystemOperationVO::RetryRender => {
                if let Some(id) = request.run_id
                    && let Some(prev) = guard.runs.get(&id).cloned()
                {
                    let new_id = Uuid::new();
                    resp.handle = Some(RunHandleVO {
                        run_id: new_id,
                        state: PipelineStage::Validating,
                        input_path: prev.input_path,
                        queued: false,
                        output_path: prev.video_path,
                    });
                }
            }
            SystemOperationVO::ListRuns => {
                let items = guard
                    .runs
                    .values()
                    .map(|r| ListRunsItemVO {
                        run_id: r.run_id.value.to_string(),
                        state: r.state.as_str().to_owned(),
                        input_path: r.input_path.value.clone(),
                        duration_s: Some(r.duration.seconds),
                        started_at: Some(r.started_at),
                    })
                    .collect();
                resp.runs_list = Some(items);
            }
            _ => {}
        }
        Ok(resp)
    }
}

fn make_config(root: &std::path::Path) -> SystemConfigVO {
    let out = root.join("outputs");
    let ws = root.join("workspace");
    fs::create_dir_all(&out).expect("out");
    fs::create_dir_all(&ws).expect("ws");
    SystemConfigVO {
        output_size: PixelDimension::new(1920, 1080),
        frame_rate: FrameRate::new(30.0),
        codec: CodecVO::default(),
        crf: CrfVO::default(),
        preset: PresetVO::default(),
        pixel_format: PixelFormatVO::default(),
        output_dir: FilePath::new(out.to_string_lossy().into_owned()),
        workspace_dir: FilePath::new(ws.to_string_lossy().into_owned()),
        cleanup_on_failure: true,
    }
}

async fn json_body(resp: axum::response::Response) -> Value {
    let bytes = resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    serde_json::from_slice(&bytes).expect("json")
}

#[tokio::test]
async fn integration_router_render_lifecycle_and_sse() {
    let dir = tempdir().expect("tempdir");
    let cfg = make_config(dir.path());
    let output_mp4 = PathBuf::from(&cfg.output_dir.value).join("render.mp4");
    fs::write(&output_mp4, b"ftypmp42-fake-mp4").expect("write mp4");

    let system = Arc::new(MockSystem::new(cfg));
    let scripting = ApiContainer::new(None).scripting().clone();
    let container = ApiContainer::with_aggregates(system.clone(), scripting);
    let app = container.router();

    // 1. OpenAPI JSON
    let openapi_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri("/openapi.json")
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("openapi");
    assert_eq!(openapi_resp.status(), StatusCode::OK);
    let openapi_json = json_body(openapi_resp).await;
    assert_eq!(openapi_json["info"]["title"], "PSD Timelapse API");

    // 2. POST /api/renders with valid output_path
    let start_body = serde_json::json!({
        "input_path": "/tmp/sample.psd",
        "output_path": output_mp4.to_string_lossy(),
    });
    let start_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri("/api/renders")
                .header("content-type", "application/json")
                .header("x-request-id", "req-test-123")
                .body(Body::from(start_body.to_string()))
                .expect("req"),
        )
        .await
        .expect("start");
    assert_eq!(start_resp.status(), StatusCode::OK);
    assert_eq!(
        start_resp
            .headers()
            .get("x-request-id")
            .and_then(|v| v.to_str().ok()),
        Some("req-test-123")
    );
    let start_json = json_body(start_resp).await;
    let run_id = start_json["run_id"].as_str().expect("run_id").to_owned();

    // 3. GET /api/renders list & view & progress & result
    let list_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri("/api/renders")
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("list");
    assert_eq!(list_resp.status(), StatusCode::OK);
    let list_json = json_body(list_resp).await;
    assert_eq!(list_json["items"].as_array().map(Vec::len), Some(1));

    let view_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri(format!("/api/renders/{run_id}/view"))
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("view");
    assert_eq!(view_resp.status(), StatusCode::OK);
    let view_json = json_body(view_resp).await;
    assert_eq!(view_json["stage"], "completed");
    assert_eq!(view_json["progress"], 100.0);

    // 4. GET /api/renders/{run_id}/events SSE
    let sse_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri(format!("/api/renders/{run_id}/events"))
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("sse");
    assert_eq!(sse_resp.status(), StatusCode::OK);
    assert_eq!(
        sse_resp
            .headers()
            .get("cache-control")
            .and_then(|v| v.to_str().ok()),
        Some("no-cache")
    );
    let sse_bytes = sse_resp
        .into_body()
        .collect()
        .await
        .expect("collect sse")
        .to_bytes();
    let sse_text = String::from_utf8_lossy(&sse_bytes);
    assert!(sse_text.contains("event: state"));
    assert!(sse_text.contains("event: terminal"));

    // 5. Output meta and download
    let meta_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri(format!("/api/renders/{run_id}/output/meta"))
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("meta");
    assert_eq!(meta_resp.status(), StatusCode::OK);
    let meta_json = json_body(meta_resp).await;
    assert_eq!(meta_json["available"], true);

    let dl_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri(format!("/api/renders/{run_id}/output"))
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("dl");
    assert_eq!(dl_resp.status(), StatusCode::OK);
    assert_eq!(
        dl_resp
            .headers()
            .get("content-type")
            .and_then(|v| v.to_str().ok()),
        Some("video/mp4")
    );

    // 6. Cancel and Retry
    let cancel_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri(format!("/api/renders/{run_id}/cancel"))
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("cancel");
    assert_eq!(cancel_resp.status(), StatusCode::OK);
    let cancel_json = json_body(cancel_resp).await;
    assert_eq!(cancel_json["cancelled"], true);

    let retry_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri(format!("/api/renders/{run_id}/retry"))
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("retry");
    assert_eq!(retry_resp.status(), StatusCode::OK);

    // 7. Malformed JSON returns 400 error envelope
    let bad_json_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri("/api/renders")
                .header("content-type", "application/json")
                .body(Body::from("{not-json"))
                .expect("req"),
        )
        .await
        .expect("bad json");
    assert_eq!(bad_json_resp.status(), StatusCode::BAD_REQUEST);
    let bad_json = json_body(bad_json_resp).await;
    assert_eq!(bad_json["error"]["code"], "REQUEST_INVALID");

    // 8. Active conflict returns 409
    system.state.lock().expect("lock").conflict_on_start = true;
    let conflict_resp = app
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri("/api/renders")
                .header("content-type", "application/json")
                .body(Body::from(
                    serde_json::json!({ "input_path": "/tmp/a.psd" }).to_string(),
                ))
                .expect("req"),
        )
        .await
        .expect("conflict");
    assert_eq!(conflict_resp.status(), StatusCode::CONFLICT);
    let conflict_json = json_body(conflict_resp).await;
    assert_eq!(conflict_json["error"]["code"], "ACTIVE_JOB_CONFLICT");
}

#[tokio::test]
async fn integration_router_upload_and_login_and_cors() {
    let dir = tempdir().expect("tempdir");
    let cfg = make_config(dir.path());
    let system = Arc::new(MockSystem::new(cfg));
    let scripting = ApiContainer::new(None).scripting().clone();
    let app = ApiContainer::with_aggregates(system, scripting).router();

    // Multipart upload
    let boundary = "----boundary123";
    let mut body = Vec::new();
    body.extend_from_slice(format!("--{boundary}\r\n").as_bytes());
    body.extend_from_slice(
        b"Content-Disposition: form-data; name=\"file\"; filename=\"art.psd\"\r\n",
    );
    body.extend_from_slice(b"Content-Type: application/octet-stream\r\n\r\n");
    body.extend_from_slice(b"8BPS\x00\x01\x00\x00\x00\x00");
    body.extend_from_slice(format!("\r\n--{boundary}--\r\n").as_bytes());

    let upload_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri("/api/upload")
                .header(
                    "content-type",
                    format!("multipart/form-data; boundary={boundary}"),
                )
                .body(Body::from(body))
                .expect("req"),
        )
        .await
        .expect("upload");
    assert_eq!(upload_resp.status(), StatusCode::OK);
    let upload_json = json_body(upload_resp).await;
    let saved = upload_json["path"].as_str().expect("path");
    assert!(PathBuf::from(saved).is_file());

    // CORS preflight loopback allowed
    let cors_ok = app
        .clone()
        .oneshot(
            Request::builder()
                .method(Method::OPTIONS)
                .uri("/api/health")
                .header("Origin", "http://localhost:5173")
                .header("Access-Control-Request-Method", "GET")
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("cors");
    assert_eq!(
        cors_ok
            .headers()
            .get("access-control-allow-origin")
            .and_then(|v| v.to_str().ok()),
        Some("http://localhost:5173")
    );

    // Login endpoint when unconfigured returns 400
    let login_unconfigured = app
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri("/api/auth/login")
                .header("content-type", "application/json")
                .body(Body::from(
                    serde_json::json!({ "username": "admin", "password": "pass123" }).to_string(),
                ))
                .expect("req"),
        )
        .await
        .expect("login unconfigured");
    assert_eq!(login_unconfigured.status(), StatusCode::BAD_REQUEST);

    // Pure credential verification with PBKDF2 hash
    let pw_hash = hash_password("pass123").expect("hash");
    let login_ok = verify_login_with(
        &LoginRequest {
            username: "admin".to_owned(),
            password: "pass123".to_owned(),
        },
        "admin",
        &pw_hash,
        "tok-abc",
    )
    .expect("login ok");
    assert_eq!(login_ok.token, "tok-abc");
    assert_eq!(login_ok.token_type, "bearer");

    let login_bad = verify_login_with(
        &LoginRequest {
            username: "admin".to_owned(),
            password: "wrong".to_owned(),
        },
        "admin",
        &pw_hash,
        "tok-abc",
    )
    .expect_err("login bad");
    assert_eq!(login_bad.status_code, StatusCode::UNAUTHORIZED);
}
