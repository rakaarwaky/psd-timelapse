//! Authorization constant vocabulary for the API boundary (taxonomy layer).
//!
//! Names the environment variables and HTTP headers the opt-in bearer/CSRF auth
//! check reads. Concern-local rename of Python's `taxonomy_system_auth_constant` so
//! AES101 concern naming (`api`) stays accurate.

pub use psd_shared::taxonomy_auth_constant::{
    AUTH_PASSWORD_HASH_ENV_VAR, AUTH_TOKEN_ENV_VAR, AUTH_USERNAME_ENV_VAR, AUTHORIZATION_HEADER,
    BEARER_PREFIX, CSRF_HEADER, CSRF_TOKEN_ENV_VAR,
};
