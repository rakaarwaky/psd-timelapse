//! End-to-end API flow test: POST /api/renders -> SSE -> output meta -> MP4 download.

use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use axum::body::Body;
use axum::http::{Method, Request, StatusCode};
use http_body_util::BodyExt;
use psd_api::ApiContainer;
use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::SystemDomainError;
use psd_system::taxonomy_system_request_vo::{
    SystemOperationVO, SystemRequestVO, SystemResponseVO,
};
use psd_system::taxonomy_system_vo::{
    CodecVO, CrfVO, PixelDimension, PixelFormatVO, PresetVO, RunHandleVO, RunResultVO,
    SystemConfigVO, Timestamp,
};
use serde_json::Value;
use tempfile::tempdir;
use tower::ServiceExt;

struct E2eSystem {
    config: SystemConfigVO,
    runs: Mutex<HashMap<Uuid, RunResultVO>>,
}

impl ISystemAggregate for E2eSystem {
    fn execute(&self, request: SystemRequestVO) -> Result<SystemResponseVO, SystemDomainError> {
        let mut guard = self.runs.lock().expect("lock");
        let mut resp = SystemResponseVO::new(request.operation);
        match request.operation {
            SystemOperationVO::LoadConfig => resp.config = Some(self.config.clone()),
            SystemOperationVO::StartRender => {
                let req = request.request.expect("req");
                let run_id = Uuid::new();
                let out_path = req.output_path.clone().unwrap_or_else(|| {
                    FilePath::new(format!("{}/e2e.mp4", self.config.output_dir.value))
                });
                fs::write(&out_path.value, b"\x00\x00\x00\x18ftypmp42").expect("write mp4");
                resp.handle = Some(RunHandleVO {
                    run_id,
                    state: PipelineStage::Validating,
                    input_path: req.input_path.clone(),
                    queued: false,
                    output_path: Some(out_path.clone()),
                });
                guard.insert(
                    run_id,
                    RunResultVO {
                        run_id,
                        state: PipelineStage::Completed,
                        input_path: req.input_path,
                        video_path: Some(out_path),
                        scripting_manifest_path: None,
                        animator_manifest_path: None,
                        total_frames: FrameCount::new(30),
                        frame_rate: FrameRate::new(30.0),
                        duration: Duration::from_seconds(1.0),
                        started_at: Timestamp::now(),
                        ended_at: Some(Timestamp::now()),
                        error: None,
                        evidence_paths: vec![],
                        png_sequence: false,
                    },
                );
            }
            SystemOperationVO::GetRunResult => {
                if let Some(id) = request.run_id {
                    resp.result = guard.get(&id).cloned();
                }
            }
            _ => {}
        }
        Ok(resp)
    }
}

#[tokio::test]
async fn e2e_post_render_then_sse_then_download_mp4() {
    let dir = tempdir().expect("tempdir");
    let out = dir.path().join("out");
    let ws = dir.path().join("ws");
    fs::create_dir_all(&out).expect("out");
    fs::create_dir_all(&ws).expect("ws");
    let config = SystemConfigVO {
        output_size: PixelDimension::new(1280, 720),
        frame_rate: FrameRate::new(30.0),
        codec: CodecVO::default(),
        crf: CrfVO::default(),
        preset: PresetVO::default(),
        pixel_format: PixelFormatVO::default(),
        output_dir: FilePath::new(out.to_string_lossy().into_owned()),
        workspace_dir: FilePath::new(ws.to_string_lossy().into_owned()),
        cleanup_on_failure: true,
    };

    let system = Arc::new(E2eSystem {
        config,
        runs: Mutex::new(HashMap::new()),
    });
    let scripting = psd_api::root_api_container::default_scripting();
    let app = ApiContainer::with_aggregates(system, scripting).router();

    let start_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .method(Method::POST)
                .uri("/api/renders")
                .header("content-type", "application/json")
                .body(Body::from(
                    serde_json::json!({
                        "input_path": PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                            .parent()
                            .and_then(|p| p.parent())
                            .expect("repo root")
                            .join("fixtures/fx-hoodie.psd")
                            .to_string_lossy()
                    })
                    .to_string(),
                ))
                .expect("req"),
        )
        .await
        .expect("start");
    assert_eq!(start_resp.status(), StatusCode::OK);
    let start_bytes = start_resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    let start_json: Value = serde_json::from_slice(&start_bytes).expect("json");
    let run_id = start_json["run_id"].as_str().expect("run_id");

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
    let sse_bytes = sse_resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    let sse_text = String::from_utf8_lossy(&sse_bytes);
    assert!(sse_text.contains("event: terminal"));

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
    let meta_bytes = meta_resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    let meta_json: Value = serde_json::from_slice(&meta_bytes).expect("json");
    assert_eq!(meta_json["available"], true);
    assert!(meta_json["size_bytes"].as_u64().unwrap_or(0) > 0);

    let dl_resp = app
        .oneshot(
            Request::builder()
                .uri(format!("/api/renders/{run_id}/output"))
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("dl");
    assert_eq!(dl_resp.status(), StatusCode::OK);
    let mp4_bytes = dl_resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    assert!(mp4_bytes.starts_with(b"\x00\x00\x00\x18ftypmp42"));
}
