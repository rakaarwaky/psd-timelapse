//! Network policy helpers for the API boundary (utility layer).
//!
//! Preemptively relocated from `modules/api/src/` to `crates/shared/src/` per
//! AES703 (surface folders may not hold `utility_*` files).

use std::collections::HashMap;
use std::env;

use crate::taxonomy_transport_constant::{
    API_CORS_ORIGINS_ENV_VAR, HOSTED_PROFILE_ENV_VAR, LOOPBACK_API_HOSTS, TRUTHY_ENV_VALUES,
    WILDCARD_HOSTS,
};

/// Return `true` when binding `host` keeps the API reachable locally only.
#[must_use]
pub fn is_loopback_host(host: &str) -> bool {
    let normalized = host.trim().to_ascii_lowercase();
    if WILDCARD_HOSTS.contains(&normalized.as_str()) {
        return false;
    }
    LOOPBACK_API_HOSTS.contains(&normalized.as_str()) || normalized.starts_with("127.")
}

/// Parse extra browser CORS origins from an explicit environment map, dropping `*`.
#[must_use]
pub fn extra_cors_origins_from_map(env_map: &HashMap<String, String>) -> Vec<String> {
    let raw = env_map
        .get(API_CORS_ORIGINS_ENV_VAR)
        .map(String::as_str)
        .unwrap_or_default();
    parse_cors_origins(raw)
}

/// Return the operator-added browser origins from `PSD_API_CORS_ORIGINS`, never `*`.
#[must_use]
pub fn extra_cors_origins() -> Vec<String> {
    let raw = env::var(API_CORS_ORIGINS_ENV_VAR).unwrap_or_default();
    parse_cors_origins(&raw)
}

fn parse_cors_origins(raw: &str) -> Vec<String> {
    raw.split(',')
        .map(str::trim)
        .filter(|origin| !origin.is_empty() && *origin != "*")
        .map(str::to_owned)
        .collect()
}

/// Return `true` when the hosted profile flag is enabled in `env_map`.
#[must_use]
pub fn hosted_profile_enabled_from_map(env_map: &HashMap<String, String>) -> bool {
    let raw = env_map
        .get(HOSTED_PROFILE_ENV_VAR)
        .map(String::as_str)
        .unwrap_or_default();
    let normalized = raw.trim().to_ascii_lowercase();
    TRUTHY_ENV_VALUES.contains(&normalized.as_str())
}

/// Return `true` when the operator approved serving beyond loopback (`PSD_TIMELAPSE_HOSTED`).
#[must_use]
pub fn hosted_profile_enabled() -> bool {
    let raw = env::var(HOSTED_PROFILE_ENV_VAR).unwrap_or_default();
    let normalized = raw.trim().to_ascii_lowercase();
    TRUTHY_ENV_VALUES.contains(&normalized.as_str())
}
