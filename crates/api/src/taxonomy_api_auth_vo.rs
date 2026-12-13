//! Authorization vocabulary for the API boundary (taxonomy layer).
//!
//! Names the environment variables and HTTP headers the opt-in bearer/CSRF auth
//! check reads. Concern-local rename of Python's `taxonomy_system_auth_vo` so
//! AES101 concern naming (`api`) stays accurate.

pub use psd_shared::taxonomy_auth_constant::{
    AUTH_PASSWORD_HASH_ENV_VAR, AUTH_TOKEN_ENV_VAR, AUTH_USERNAME_ENV_VAR, AUTHORIZATION_HEADER,
    BEARER_PREFIX, CSRF_HEADER, CSRF_TOKEN_ENV_VAR,
};

/// Namespace type grouping the opt-in API authorization vocabulary.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct ApiAuthVocabulary;

impl ApiAuthVocabulary {
    /// Environment variable holding the bearer token every mutating call must send.
    pub const AUTH_TOKEN_ENV: &'static str = AUTH_TOKEN_ENV_VAR;
    /// Environment variable holding the CSRF token (optional second factor).
    pub const CSRF_TOKEN_ENV: &'static str = CSRF_TOKEN_ENV_VAR;
    /// Environment variable holding the login username.
    pub const AUTH_USERNAME_ENV: &'static str = AUTH_USERNAME_ENV_VAR;
    /// Environment variable holding the hashed login password.
    pub const AUTH_PASSWORD_HASH_ENV: &'static str = AUTH_PASSWORD_HASH_ENV_VAR;
    /// HTTP header carrying the bearer token.
    pub const AUTHORIZATION: &'static str = AUTHORIZATION_HEADER;
    /// HTTP header carrying the CSRF token.
    pub const CSRF: &'static str = CSRF_HEADER;
}
