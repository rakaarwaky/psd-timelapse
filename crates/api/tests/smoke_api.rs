//! Smoke tests for `psd-api` crate wiring and OpenAPI document generation.

use psd_api::{ApiContainer, ApiOpenApiDoc};
use utoipa::OpenApi;

#[test]
fn smoke_api_container_and_openapi() {
    let container = ApiContainer::new(None);
    let _router = container.router();

    let doc = ApiOpenApiDoc::openapi();
    assert_eq!(doc.info.title, "PSD Timelapse API");
    assert!(doc.paths.paths.contains_key("/api/health"));
    assert!(doc.paths.paths.contains_key("/api/renders"));
    assert!(doc.paths.paths.contains_key("/api/inspect"));
    assert!(doc.paths.paths.contains_key("/api/upload"));
}
