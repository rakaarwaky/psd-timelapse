//! Auth-policy tests for the api crate.
//!
//! These exercise the pure auth helpers (`authorize_mutating_request_with` and
//! `verify_login_with`) that the mutating-route and login handlers delegate to.
//! The workspace forbids unsafe code (`-F unsafe_code`), so these tests use the
//! pure `_with` variants that accept explicit credentials instead of the
//! env-reading wrappers.

use axum::http::{HeaderMap, HeaderValue, StatusCode};
use psd_api::surface_api_auth_controller::authorize_mutating_request_with;
use psd_api::surface_api_controller::verify_login_with;
use psd_api::surface_api_schema_view::LoginRequest;
use psd_shared::utility_common_auth::hash_password;

const TOKEN: &str = "test-token-123";
const CSRF: &str = "test-csrf-456";

fn headers_with(token: Option<&str>, csrf: Option<&str>) -> HeaderMap {
    let mut h = HeaderMap::new();
    if let Some(t) = token {
        h.insert(
            "authorization",
            HeaderValue::from_str(&format!("Bearer {t}")).expect("bearer"),
        );
    }
    if let Some(c) = csrf {
        h.insert("x-csrf-token", HeaderValue::from_str(c).expect("csrf"));
    }
    h
}

#[test]
fn mutating_without_bearer_token_is_401() {
    let err = authorize_mutating_request_with(&HeaderMap::new(), TOKEN, CSRF)
        .expect_err("should require bearer");
    assert_eq!(err.status_code, StatusCode::UNAUTHORIZED);
    assert_eq!(err.code, "REQUEST_INVALID");
}

#[test]
fn mutating_with_valid_bearer_and_csrf_is_ok() {
    let h = headers_with(Some(TOKEN), Some(CSRF));
    authorize_mutating_request_with(&h, TOKEN, CSRF).expect("should authorize");
}

#[test]
fn mutating_with_bearer_but_missing_csrf_is_403() {
    let h = headers_with(Some(TOKEN), None);
    let err = authorize_mutating_request_with(&h, TOKEN, CSRF).expect_err("should require csrf");
    assert_eq!(err.status_code, StatusCode::FORBIDDEN);
    assert_eq!(err.code, "REQUEST_INVALID");
}

#[test]
fn mutating_with_empty_credentials_is_ok() {
    authorize_mutating_request_with(&HeaderMap::new(), "", "").expect("no auth configured");
}

#[test]
fn mutating_with_wrong_bearer_token_is_401() {
    let h = headers_with(Some("wrong"), Some(CSRF));
    let err = authorize_mutating_request_with(&h, TOKEN, CSRF).expect_err("bad token");
    assert_eq!(err.status_code, StatusCode::UNAUTHORIZED);
}

#[test]
fn login_username_mismatch_is_401() {
    let hash = hash_password("pass123").expect("hash");
    let req = LoginRequest {
        username: "wronguser".to_owned(),
        password: "pass123".to_owned(),
    };
    let err = verify_login_with(&req, "admin", &hash, "tok").expect_err("mismatch");
    assert_eq!(err.status_code, StatusCode::UNAUTHORIZED);
}

#[test]
fn login_wrong_password_is_401() {
    let hash = hash_password("pass123").expect("hash");
    let req = LoginRequest {
        username: "admin".to_owned(),
        password: "wrongpass".to_owned(),
    };
    let err = verify_login_with(&req, "admin", &hash, "tok").expect_err("bad password");
    assert_eq!(err.status_code, StatusCode::UNAUTHORIZED);
}

#[test]
fn login_valid_credentials_returns_bearer_token() {
    let hash = hash_password("pass123").expect("hash");
    let req = LoginRequest {
        username: "admin".to_owned(),
        password: "pass123".to_owned(),
    };
    let resp = verify_login_with(&req, "admin", &hash, "tok").expect("login ok");
    assert_eq!(resp.token, "tok");
    assert_eq!(resp.token_type, "bearer");
}
