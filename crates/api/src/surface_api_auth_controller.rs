//! Authorization guard for mutating API routes (surface layer).
//!
//! Enforces the opt-in bearer/CSRF auth policy on routes that mutate server
//! state or read arbitrary server files: inspect, upload, and render. When no
//! token is configured (the local loopback default), the guard is a no-op.
//! Once a token is set, missing/wrong credentials or cross-origin browser
//! requests are answered with the unified error envelope.

use std::sync::LazyLock;

use axum::http::{HeaderMap, StatusCode};
use jsonwebtoken::{Algorithm, DecodingKey, EncodingKey, Header, Validation, decode, encode};
use regex::Regex;
use ring::hmac;
use serde::{Deserialize, Serialize};

use psd_shared::utility_common_auth::{
    bearer_token_valid, configured_auth_token, configured_csrf_token, csrf_token_valid,
};
use psd_shared::utility_common_network::hosted_profile_enabled;

use crate::surface_api_request_controller::current_async_request_id;
use crate::surface_api_response_view::{ApiErrorCode, ApiTransportError};
use crate::taxonomy_api_auth_vo::{AUTHORIZATION_HEADER, CSRF_HEADER};
use crate::taxonomy_api_utility_vo::LOOPBACK_ORIGIN_REGEX;

static LOOPBACK_ORIGIN: LazyLock<Option<Regex>> =
    LazyLock::new(|| Regex::new(&format!("^(?:{LOOPBACK_ORIGIN_REGEX})$")).ok());

/// Claims payload for optional HS256 session JWTs.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct SessionClaims {
    /// Subject username.
    pub sub: String,
    /// Expiration timestamp (Unix seconds).
    pub exp: usize,
}

/// Constant-time string comparison backed by `ring::hmac`.
#[must_use]
pub fn constant_time_str_eq(expected: &str, provided: &str) -> bool {
    let key = hmac::Key::new(hmac::HMAC_SHA256, b"psd-api-constant-time-eq");
    let tag = hmac::sign(&key, expected.as_bytes());
    hmac::verify(&key, provided.as_bytes(), tag.as_ref()).is_ok()
}

/// Mint a signed HS256 session JWT for `username` using `secret`.
///
/// # Errors
///
/// Returns `ApiTransportError` if JWT encoding fails.
pub fn issue_session_jwt(
    username: &str,
    secret: &str,
    exp_unix: usize,
) -> Result<String, ApiTransportError> {
    let claims = SessionClaims {
        sub: username.to_owned(),
        exp: exp_unix,
    };
    encode(
        &Header::new(Algorithm::HS256),
        &claims,
        &EncodingKey::from_secret(secret.as_bytes()),
    )
    .map_err(|err| {
        ApiTransportError::new(
            StatusCode::INTERNAL_SERVER_ERROR,
            ApiErrorCode::ControllerError.as_str(),
            format!("Failed to issue session token: {err}"),
            None,
        )
    })
}

/// Verify an HS256 session JWT and return its claims.
///
/// # Errors
///
/// Returns `ApiTransportError` (401) if the token is invalid or expired.
pub fn verify_session_jwt(token: &str, secret: &str) -> Result<SessionClaims, ApiTransportError> {
    decode::<SessionClaims>(
        token,
        &DecodingKey::from_secret(secret.as_bytes()),
        &Validation::new(Algorithm::HS256),
    )
    .map(|data| data.claims)
    .map_err(|_| {
        ApiTransportError::new(
            StatusCode::UNAUTHORIZED,
            ApiErrorCode::RequestInvalid.as_str(),
            "Invalid or expired session token",
            None,
        )
    })
}

fn header_str<'a>(headers: &'a HeaderMap, name: &str) -> &'a str {
    headers
        .get(name)
        .and_then(|value| value.to_str().ok())
        .unwrap_or("")
}

fn loopback_origin_ok(headers: &HeaderMap) -> bool {
    let origin = header_str(headers, "Origin");
    let candidate = if origin.is_empty() {
        let referer = header_str(headers, "Referer");
        if referer.is_empty() {
            return true;
        }
        referer
    } else {
        origin
    };

    LOOPBACK_ORIGIN
        .as_ref()
        .is_some_and(|re| re.is_match(candidate))
}

fn unauthorized_message(reason: &str, request_id: &str) -> String {
    if hosted_profile_enabled() {
        let id = if request_id.is_empty() {
            "no-request-id"
        } else {
            request_id
        };
        return format!("Unauthorized {id}");
    }
    format!("Unauthorized: {reason}")
}

/// Reject a mutating call that lacks a valid token when auth is configured.
///
/// # Errors
///
/// Returns `ApiTransportError` with `401` for a missing/invalid bearer token,
/// `403` for a missing/invalid CSRF token, and `403` for a cross-origin
/// `Origin`/`Referer`.
pub fn authorize_mutating_request(headers: &HeaderMap) -> Result<(), ApiTransportError> {
    let expected_token = configured_auth_token();
    let expected_csrf = configured_csrf_token();
    authorize_mutating_request_with(headers, &expected_token, &expected_csrf)
}

/// Pure policy check for mutating requests against explicit `expected_token` and `expected_csrf`.
///
/// # Errors
///
/// Returns `ApiTransportError` with `401` for a missing/invalid bearer token,
/// `403` for a missing/invalid CSRF token, and `403` for a cross-origin
/// `Origin`/`Referer`.
pub fn authorize_mutating_request_with(
    headers: &HeaderMap,
    expected_token: &str,
    expected_csrf: &str,
) -> Result<(), ApiTransportError> {
    if expected_token.is_empty() && expected_csrf.is_empty() {
        return Ok(());
    }

    let request_id = current_async_request_id();
    if !bearer_token_valid(header_str(headers, AUTHORIZATION_HEADER), expected_token) {
        return Err(ApiTransportError::new(
            StatusCode::UNAUTHORIZED,
            ApiErrorCode::RequestInvalid.as_str(),
            unauthorized_message("missing or invalid bearer token", &request_id),
            None,
        ));
    }
    if !csrf_token_valid(header_str(headers, CSRF_HEADER), expected_csrf) {
        return Err(ApiTransportError::new(
            StatusCode::FORBIDDEN,
            ApiErrorCode::RequestInvalid.as_str(),
            unauthorized_message("missing or invalid CSRF token", &request_id),
            None,
        ));
    }
    if !loopback_origin_ok(headers) {
        return Err(ApiTransportError::new(
            StatusCode::FORBIDDEN,
            ApiErrorCode::RequestInvalid.as_str(),
            unauthorized_message("cross-origin request rejected", &request_id),
            None,
        ));
    }

    Ok(())
}
