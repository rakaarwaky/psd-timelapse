//! Network policy helpers for the API boundary (utility layer).
//!
//! Preemptively relocated from `modules/api/src/` to `crates/shared/src/` per
//! AES703 (surface folders may not hold `utility_*` files).

use std::collections::HashMap;
use std::env;
use std::net::IpAddr;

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
    if LOOPBACK_API_HOSTS.contains(&normalized.as_str()) {
        return true;
    }
    let unbracketed = normalized
        .strip_prefix('[')
        .and_then(|s| s.strip_suffix(']'))
        .unwrap_or(normalized.as_str());
    unbracketed
        .parse::<IpAddr>()
        .is_ok_and(|ip| ip.is_loopback())
}

/// Return `true` when `raw` matches a truthy environment value (case-insensitive).
fn is_truthy(raw: &str) -> bool {
    let normalized = raw.trim().to_ascii_lowercase();
    TRUTHY_ENV_VALUES.contains(&normalized.as_str())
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

/// Return `true` when the operator approved serving beyond loopback (`PSD_TIMELAPSE_HOSTED`).
///
/// `env_map` is an optional explicit environment map; when `None`, the current
/// process environment is read.
#[must_use]
pub fn hosted_profile_enabled(env_map: Option<&HashMap<String, String>>) -> bool {
    let raw = match env_map {
        Some(map) => map
            .get(HOSTED_PROFILE_ENV_VAR)
            .map(String::as_str)
            .unwrap_or_default(),
        None => return is_truthy(&env::var(HOSTED_PROFILE_ENV_VAR).unwrap_or_default()),
    };
    is_truthy(raw)
}
