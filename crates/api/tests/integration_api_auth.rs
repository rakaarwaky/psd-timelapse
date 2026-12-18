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

// ---------------------------------------------------------------------------
// S5: Router-level auth enforcement via subprocess (psd-api binary).
// The env-reading guard (`authorize_mutating_request`) cannot be tested
// in-process because `std::env::set_var` is unsafe under Rust 2024 and
// `#![forbid(unsafe_code)]`. This test spawns the real binary with env vars,
// then hits a mutating endpoint through TCP.
// ---------------------------------------------------------------------------

use std::io::{Read, Write};
use std::net::TcpStream;
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};

use psd_api::taxonomy_api_auth_constant::{AUTH_TOKEN_ENV_VAR, CSRF_TOKEN_ENV_VAR};

struct ChildGuard(Child);

impl Drop for ChildGuard {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

fn free_port() -> u16 {
    std::net::TcpListener::bind("127.0.0.1:0")
        .expect("bind ephemeral")
        .local_addr()
        .expect("addr")
        .port()
}

fn wait_for_port(port: u16, timeout: Duration) -> bool {
    let deadline = Instant::now() + timeout;
    while Instant::now() < deadline {
        if TcpStream::connect(("127.0.0.1", port)).is_ok() {
            return true;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    false
}

fn http_status(
    port: u16,
    method: &str,
    path: &str,
    body: &str,
    extra_headers: &[(&str, &str)],
) -> u16 {
    let mut req = format!(
        "{method} {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n",
        body.len()
    );
    for (k, v) in extra_headers {
        req.push_str(&format!("{k}: {v}\r\n"));
    }
    req.push_str("\r\n");
    req.push_str(body);

    let mut stream = TcpStream::connect(("127.0.0.1", port)).expect("connect");
    stream
        .set_read_timeout(Some(Duration::from_secs(5)))
        .expect("read timeout");
    stream.write_all(req.as_bytes()).expect("write request");
    let mut resp = String::new();
    let _ = stream.read_to_string(&mut resp);
    resp.split_whitespace()
        .nth(1)
        .and_then(|s| s.parse::<u16>().ok())
        .unwrap_or(0)
}

fn spawn_api(port: u16) -> ChildGuard {
    let bin = env!("CARGO_BIN_EXE_psd-api");
    let child = Command::new(bin)
        .arg("--port")
        .arg(port.to_string())
        .env(AUTH_TOKEN_ENV_VAR, "secret-token")
        .env(CSRF_TOKEN_ENV_VAR, "csrf-token")
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .expect("spawn psd-api");
    ChildGuard(child)
}

#[test]
fn router_auth_enforcement_via_subprocess() {
    let port = free_port();
    let _child = spawn_api(port);
    assert!(
        wait_for_port(port, Duration::from_secs(10)),
        "server did not start"
    );

    let body = r#"{"input_path":"/tmp/x.psd"}"#;

    // No credentials → 401 on POST /api/renders and POST /api/inspect
    assert_eq!(
        http_status(port, "POST", "/api/renders", body, &[]),
        401,
        "missing bearer on /api/renders should be 401"
    );
    assert_eq!(
        http_status(port, "POST", "/api/inspect", body, &[]),
        401,
        "missing bearer on /api/inspect should be 401"
    );

    // Bearer without CSRF → 403
    assert_eq!(
        http_status(
            port,
            "POST",
            "/api/renders",
            body,
            &[("Authorization", "Bearer secret-token")],
        ),
        403,
        "missing CSRF should be 403"
    );

    // Valid credentials → passes auth guard (not 401/403)
    let status = http_status(
        port,
        "POST",
        "/api/renders",
        body,
        &[
            ("Authorization", "Bearer secret-token"),
            ("X-CSRF-Token", "csrf-token"),
        ],
    );
    assert_ne!(status, 401, "valid bearer must not be 401");
    assert_ne!(status, 403, "valid credentials must not be 403");
}
