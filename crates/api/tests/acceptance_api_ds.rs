//! Acceptance tests pinning DS-API-001..DS-API-010 requirements.

use axum::body::Body;
use axum::http::{Request, StatusCode};
use http_body_util::BodyExt;
use psd_api::ApiContainer;
use serde_json::Value;
use tower::ServiceExt;

const DOCUMENTED_ROUTES: &[(&str, &str)] = &[
    ("/api/health", "get"),
    ("/api/config", "get"),
    ("/api/auth/login", "post"),
    ("/api/renders", "get"),
    ("/api/renders", "post"),
    ("/api/renders/{run_id}", "get"),
    ("/api/renders/{run_id}/progress", "get"),
    ("/api/renders/{run_id}/view", "get"),
    ("/api/renders/{run_id}/events", "get"),
    ("/api/renders/{run_id}/cancel", "post"),
    ("/api/renders/{run_id}/retry", "post"),
    ("/api/renders/{run_id}/output", "get"),
    ("/api/renders/{run_id}/output/meta", "get"),
    ("/api/inspect", "post"),
    ("/api/upload", "post"),
];

#[tokio::test]
async fn acceptance_openapi_pins_all_documented_routes_and_error_envelopes() {
    let app = ApiContainer::new(None).router();

    let resp = app
        .clone()
        .oneshot(
            Request::builder()
                .uri("/openapi.json")
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("openapi");
    assert_eq!(resp.status(), StatusCode::OK);
    let body = resp
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    let doc: Value = serde_json::from_slice(&body).expect("json");

    let paths = doc["paths"].as_object().expect("paths object");
    for &(path, method) in DOCUMENTED_ROUTES {
        let entry = paths
            .get(path)
            .unwrap_or_else(|| panic!("missing OpenAPI path {path}"));
        assert!(
            entry.get(method).is_some(),
            "missing method {method} on {path}"
        );
    }

    // Fallback 404 returns structured error envelope
    let not_found = app
        .oneshot(
            Request::builder()
                .uri("/api/does-not-exist")
                .body(Body::empty())
                .expect("req"),
        )
        .await
        .expect("404");
    assert_eq!(not_found.status(), StatusCode::NOT_FOUND);
    let nf_bytes = not_found
        .into_body()
        .collect()
        .await
        .expect("collect")
        .to_bytes();
    let nf_json: Value = serde_json::from_slice(&nf_bytes).expect("json");
    assert_eq!(nf_json["error"]["code"], "RUN_NOT_FOUND");
}
