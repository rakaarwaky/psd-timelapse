//! Dogfood tests exercising `ApiContainer` with real `SystemContainer` + `ScriptingContainer`.

use std::path::PathBuf;

use axum::body::Body;
use axum::http::{Request, StatusCode};
use http_body_util::BodyExt;
use psd_api::ApiContainer;
use serde_json::Value;
use tower::ServiceExt;

fn fixture_psd() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .and_then(|p| p.parent())
        .expect("repo root")
        .join("fixtures/fx-hoodie.psd")
}

#[tokio::test]
async fn dogfood_real_container_health_config_and_inspect() {
    let container = ApiContainer::new(None);
    let app = container.router();

    let health_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri("/api/health")
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("health");
    assert_eq!(health_resp.status(), StatusCode::OK);
    let body = health_resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    let json: Value = serde_json::from_slice(&body).expect("json");
    assert_eq!(json["status"], "ok");

    let config_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri("/api/config")
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("config");
    assert_eq!(config_resp.status(), StatusCode::OK);

    let psd = fixture_psd();
    assert!(psd.is_file(), "fixture PSD must exist: {psd:?}");
    let canonical = psd.canonicalize().expect("canonicalize fixture");
    let payload = serde_json::json!({ "input_path": canonical.to_string_lossy() });
    let inspect_resp = app
        .clone()
        .oneshot(
            Request::builder()
                .method("POST")
                .uri("/api/inspect")
                .header("content-type", "application/json")
                .body(Body::from(payload.to_string()))
                .expect("req"),
        )
        .await
        .expect("inspect");
    assert_eq!(inspect_resp.status(), StatusCode::OK);
    let inspect_bytes = inspect_resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    let inspect_json: Value = serde_json::from_slice(&inspect_bytes).expect("json");
    assert_eq!(inspect_json["valid"], true);
    assert!(inspect_json["layer_count"].as_u64().unwrap_or(0) > 0);

    // Traversal in input_path is rejected with 400 REQUEST_INVALID / INPUT_UNSUPPORTED.
    let bad = serde_json::json!({ "input_path": "../escape.psd" });
    let bad_resp = app
        .oneshot(
            Request::builder()
                .method("POST")
                .uri("/api/inspect")
                .header("content-type", "application/json")
                .body(Body::from(bad.to_string()))
                .expect("req"),
        )
        .await
        .expect("inspect-bad");
    assert_eq!(bad_resp.status(), StatusCode::BAD_REQUEST);
}
