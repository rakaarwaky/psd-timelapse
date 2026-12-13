//! Filesystem confinement for output destinations the transport may write.
//!
//! Preemptively relocated from `modules/api/src/` to `crates/shared/src/` per
//! AES703 (surface folders may not hold `utility_*` files). Symlinks are
//! resolved before checking containment so a link planted inside a managed
//! root cannot escape outside it.

use std::collections::HashMap;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

use crate::taxonomy_logging_constant::LOGGER_NAME;
use crate::taxonomy_transport_constant::{
    ALLOW_ANY_OUTPUT_ENV_VAR, HOSTED_PROFILE_ENV_VAR, TRUTHY_ENV_VALUES,
};

fn is_truthy(raw: &str) -> bool {
    let normalized = raw.trim().to_ascii_lowercase();
    TRUTHY_ENV_VALUES.contains(&normalized.as_str())
}

/// Evaluate whether output confinement is lifted using an explicit environment map.
#[must_use]
pub fn any_output_allowed_from_map(env_map: &HashMap<String, String>) -> bool {
    let override_val = env_map
        .get(ALLOW_ANY_OUTPUT_ENV_VAR)
        .map(|v| v.trim())
        .unwrap_or_default();
    if override_val != "1" {
        return false;
    }
    let hosted = env_map
        .get(HOSTED_PROFILE_ENV_VAR)
        .map(String::as_str)
        .unwrap_or_default();
    if is_truthy(hosted) {
        tracing::warn!(
            target: LOGGER_NAME,
            "audit: {} ignored under {}=1; output confinement stays on",
            ALLOW_ANY_OUTPUT_ENV_VAR,
            HOSTED_PROFILE_ENV_VAR,
        );
        return false;
    }
    tracing::warn!(
        target: LOGGER_NAME,
        "audit: output confinement lifted for this request by {}=1",
        ALLOW_ANY_OUTPUT_ENV_VAR,
    );
    true
}

/// Return `true` when the operator overrode output confinement via `PSD_TL_ALLOW_ANY_OUTPUT=1`.
///
/// Always returns `false` when `PSD_TIMELAPSE_HOSTED` is truthy.
#[must_use]
pub fn any_output_allowed() -> bool {
    let mut env_map = HashMap::new();
    if let Ok(value) = env::var(ALLOW_ANY_OUTPUT_ENV_VAR) {
        env_map.insert(ALLOW_ANY_OUTPUT_ENV_VAR.to_owned(), value);
    }
    if let Ok(value) = env::var(HOSTED_PROFILE_ENV_VAR) {
        env_map.insert(HOSTED_PROFILE_ENV_VAR.to_owned(), value);
    }
    any_output_allowed_from_map(&env_map)
}

/// Resolve `candidate` with symlinks expanded even when the final leaf does not yet exist.
#[must_use]
pub fn resolve_for_write(candidate: &Path) -> PathBuf {
    if let Ok(canonical) = fs::canonicalize(candidate) {
        return canonical;
    }
    let mut missing_tail = Vec::new();
    let mut cursor = candidate;
    loop {
        if let Ok(canonical) = fs::canonicalize(cursor) {
            let mut resolved = canonical;
            for part in missing_tail.into_iter().rev() {
                resolved.push(part);
            }
            return resolved;
        }
        let Some(name) = cursor.file_name() else {
            return candidate.to_path_buf();
        };
        missing_tail.push(name.to_os_string());
        let Some(parent) = cursor.parent() else {
            return candidate.to_path_buf();
        };
        if parent.as_os_str().is_empty() {
            let base = env::current_dir()
                .ok()
                .and_then(|cwd| fs::canonicalize(cwd).ok())
                .unwrap_or_else(|| PathBuf::from("."));
            let mut resolved = base;
            for part in missing_tail.into_iter().rev() {
                resolved.push(part);
            }
            return resolved;
        }
        cursor = parent;
    }
}

/// Return the first canonicalized managed root that contains `resolved`, or `None`.
#[must_use]
pub fn under_managed_root(resolved: &Path, roots: &[PathBuf]) -> Option<PathBuf> {
    for root in roots {
        let Ok(anchor) = fs::canonicalize(root) else {
            continue;
        };
        if resolved.starts_with(&anchor) {
            return Some(anchor);
        }
    }
    None
}
