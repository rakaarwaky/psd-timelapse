//! Local transport policy vocabulary for the API boundary (taxonomy layer).
//!
//! Concern-local rename of Python's `taxonomy_system_utility_vo` so AES101
//! concern naming (`api`) stays accurate. Compile-time constants and value
//! objects only; environment predicates live in `psd_shared::utility_common_network`.

pub use psd_shared::taxonomy_transport_constant::{
    ALLOW_ANY_OUTPUT_ENV_VAR, API_CORS_ORIGINS_ENV_VAR, API_HOST_ENV_VAR, API_PORT_ENV_VAR,
    DEFAULT_API_HOST, DEFAULT_API_PORT, HOSTED_PROFILE_ENV_VAR, LOOPBACK_API_HOSTS,
    LOOPBACK_ORIGIN_REGEX, MAX_API_PORT, MIN_API_PORT, REQUEST_ID_ENV_VAR, REQUEST_ID_HEADER,
    TRUTHY_ENV_VALUES, WILDCARD_HOSTS,
};

/// Namespace type grouping the local API transport constants.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct ApiTransportVocabulary;

impl ApiTransportVocabulary {
    /// Default bind host (loopback IPv4).
    pub const DEFAULT_HOST: &'static str = DEFAULT_API_HOST;
    /// Default bind port.
    pub const DEFAULT_PORT: u16 = DEFAULT_API_PORT;
    /// Minimum valid TCP port.
    pub const MIN_PORT: u16 = MIN_API_PORT;
    /// Maximum valid TCP port.
    pub const MAX_PORT: u16 = MAX_API_PORT;
    /// Environment variable enabling hosted (non-loopback) profile.
    pub const HOSTED_ENV: &'static str = HOSTED_PROFILE_ENV_VAR;
}
