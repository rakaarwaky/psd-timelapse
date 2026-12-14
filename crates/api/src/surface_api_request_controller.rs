//! Request correlation middleware for the local PSD Timelapse API surface.
//!
//! Binds the shared request identifier for the lifetime of one HTTP call so the
//! app log, per-run evidence, and hosted error envelopes carry the same value.
//! Reads `X-Request-ID` when supplied by the caller or generates a fresh UUID
//! token, and echoes it back on the HTTP response.

use axum::extract::Request;
use axum::http::{HeaderName, HeaderValue};
use axum::middleware::Next;
use axum::response::Response;

use psd_shared::utility_common_request_context::{
    current_request_id, new_request_id, scope_request_id,
};

use crate::taxonomy_api_utility_constant::REQUEST_ID_HEADER;

tokio::task_local! {
    static ASYNC_REQUEST_ID: String;
}

/// Return the active async or thread-local request identifier, or `""` if none.
#[must_use]
pub fn current_async_request_id() -> String {
    if let Ok(id) = ASYNC_REQUEST_ID.try_with(Clone::clone)
        && !id.is_empty()
    {
        return id;
    }
    current_request_id()
}

/// Axum middleware that binds `X-Request-ID` for the request lifetime and echoes it.
pub async fn request_id_middleware(request: Request, next: Next) -> Response {
    let incoming = request
        .headers()
        .get(REQUEST_ID_HEADER)
        .and_then(|v| v.to_str().ok())
        .map(str::trim)
        .unwrap_or("");

    let request_id = if incoming.is_empty() {
        new_request_id()
    } else {
        incoming.to_owned()
    };

    let scoped_id = request_id.clone();
    let mut response = ASYNC_REQUEST_ID
        .scope(request_id.clone(), async move {
            let _guard = scope_request_id(&scoped_id);
            next.run(request).await
        })
        .await;

    // Echo the bound id back; cap at 256 bytes so a hostile caller value does
    // not bloat the response header (a longer value is silently dropped).
    let echoed = request_id.chars().take(256).collect::<String>();
    if let (Ok(name), Ok(value)) = (
        HeaderName::from_bytes(REQUEST_ID_HEADER.as_bytes()),
        HeaderValue::from_str(&echoed),
    ) {
        response.headers_mut().insert(name, value);
    }

    response
}
