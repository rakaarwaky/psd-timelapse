//! Request correlation identity shared by surfaces and the run evidence writer.
//!
//! Thread-local storage carries the identifier of the request currently being
//! served so CLI entry points and per-run evidence records stamp the same value
//! without threading it through every signature.
//!
//! **Sync-only**: `bind_request_id` / `scope_request_id` use `thread_local!`
//! storage and must not be held across `.await` points on multi-threaded async
//! runtimes. Async task-local / `tracing::Span` propagation for the HTTP
//! surface is tracked as a follow-up in `crates/shared/BACKLOG.md` (before PR 9).

use std::cell::RefCell;

use uuid::Uuid;

use crate::taxonomy_common_vo::{RequestIdGuard, RequestIdToken};

thread_local! {
    static REQUEST_ID: RefCell<String> = const { RefCell::new(String::new()) };
}

/// Return a fresh 32-character lowercase hexadecimal correlation identifier.
#[must_use]
pub fn new_request_id() -> String {
    Uuid::new_v4().simple().to_string()
}

/// Return the identifier bound to the current thread context, or an empty string.
#[must_use]
pub fn current_request_id() -> String {
    REQUEST_ID.with(|cell| cell.borrow().clone())
}

/// Bind one identifier to the current context and return its restoration token.
///
/// An empty value generates a fresh identifier so a request arriving without
/// `X-Request-ID` remains traceable. Prefer `scope_request_id` or
/// `with_request_id` when automatic restoration on early return or panic is desired.
#[must_use]
pub fn bind_request_id(value: &str) -> RequestIdToken {
    let next = if value.is_empty() {
        new_request_id()
    } else {
        value.to_owned()
    };
    let previous = REQUEST_ID.with(|cell| {
        let mut slot = cell.borrow_mut();
        std::mem::replace(&mut *slot, next.clone())
    });
    RequestIdToken {
        previous,
        current: next,
    }
}

/// Restore the binding captured by `bind_request_id`.
pub fn reset_request_id(token: RequestIdToken) {
    REQUEST_ID.with(|cell| {
        *cell.borrow_mut() = token.previous;
    });
}

/// Bind one identifier to the current thread context and return an RAII guard
/// that restores the previous binding when dropped.
#[must_use]
pub fn scope_request_id(value: &str) -> RequestIdGuard {
    RequestIdGuard::new(bind_request_id(value), reset_request_id)
}

/// Run `f` with `value` bound as the thread-local request identifier, restoring
/// the previous binding automatically when `f` returns or unwinds.
pub fn with_request_id<T>(value: &str, f: impl FnOnce() -> T) -> T {
    let _guard = scope_request_id(value);
    f()
}
