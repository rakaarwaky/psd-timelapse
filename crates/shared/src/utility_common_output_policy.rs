//! Filesystem confinement for output destinations the transport may write.
//!
//! Preemptively relocated from `modules/api/src/` to `crates/shared/src/` per
//! AES703 (surface folders may not hold `utility_*` files). Symlinks are
//! resolved before checking containment so a link planted inside a managed
//! root cannot escape outside it.

use std::collections::{HashMap, VecDeque};
use std::env;
use std::ffi::OsString;
use std::fs;
use std::path::{Component, Path, PathBuf};

use crate::taxonomy_logging_constant::LOGGER_NAME;
use crate::taxonomy_transport_constant::{
    ALLOW_ANY_OUTPUT_ENV_VAR, HOSTED_PROFILE_ENV_VAR, TRUTHY_ENV_VALUES,
};

fn is_truthy(raw: &str) -> bool {
    let normalized = raw.trim().to_ascii_lowercase();
    TRUTHY_ENV_VALUES.contains(&normalized.as_str())
}

/// Return `true` when output confinement is lifted.
///
/// `env_map` is an optional explicit environment map; when `None`, the current
/// process environment is read. Only exact `"1"` for `PSD_TL_ALLOW_ANY_OUTPUT`
/// enables the override; any truthy `PSD_TIMELAPSE_HOSTED` blocks it.
#[must_use]
pub fn any_output_allowed(env_map: Option<&HashMap<String, String>>) -> bool {
    let owned;
    let (allow_raw, hosted_raw) = match env_map {
        Some(map) => (
            map.get(ALLOW_ANY_OUTPUT_ENV_VAR)
                .map(String::as_str)
                .unwrap_or_default(),
            map.get(HOSTED_PROFILE_ENV_VAR)
                .map(String::as_str)
                .unwrap_or_default(),
        ),
        None => {
            owned = (
                env::var(ALLOW_ANY_OUTPUT_ENV_VAR).unwrap_or_default(),
                env::var(HOSTED_PROFILE_ENV_VAR).unwrap_or_default(),
            );
            (owned.0.trim(), owned.1.trim())
        }
    };
    if allow_raw.trim() != "1" {
        return false;
    }
    if is_truthy(hosted_raw) {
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

const MAX_SYMLINK_HOPS: usize = 40;
const PART_PREFIX: u8 = 0;
const PART_ROOT: u8 = 1;
const PART_CUR: u8 = 2;
const PART_PARENT: u8 = 3;
const PART_NORMAL: u8 = 4;

fn push_components_front(queue: &mut VecDeque<(u8, OsString)>, path: &Path) {
    let parts: Vec<(u8, OsString)> = path
        .components()
        .map(|component| match component {
            Component::Prefix(prefix) => (PART_PREFIX, prefix.as_os_str().to_os_string()),
            Component::RootDir => (PART_ROOT, OsString::new()),
            Component::CurDir => (PART_CUR, OsString::new()),
            Component::ParentDir => (PART_PARENT, OsString::new()),
            Component::Normal(name) => (PART_NORMAL, name.to_os_string()),
        })
        .collect();
    for part in parts.into_iter().rev() {
        queue.push_front(part);
    }
}

/// Resolve `candidate` with symlinks expanded even when the final leaf does not yet exist.
///
/// Normalizes `.` and `..` segments explicitly and expands existing or dangling
/// symlinks up to `MAX_SYMLINK_HOPS` so confinement checks cannot be bypassed.
/// Fails closed by returning an empty `PathBuf` when `MAX_SYMLINK_HOPS` is
/// exceeded or a symlink target cannot be read.
#[must_use]
pub fn resolve_for_write(candidate: &Path) -> PathBuf {
    let mut queue = VecDeque::new();
    push_components_front(&mut queue, candidate);
    if !candidate.is_absolute()
        && let Ok(cwd) = env::current_dir()
    {
        push_components_front(&mut queue, &cwd);
    }

    let mut resolved = PathBuf::new();
    let mut hops = 0usize;

    while let Some((kind, value)) = queue.pop_front() {
        match kind {
            PART_PREFIX => resolved.push(value),
            PART_ROOT => resolved.push(Component::RootDir.as_os_str()),
            PART_CUR => {}
            PART_PARENT => {
                resolved.pop();
            }
            PART_NORMAL => {
                resolved.push(&value);
                if let Ok(meta) = fs::symlink_metadata(&resolved)
                    && meta.file_type().is_symlink()
                {
                    if hops >= MAX_SYMLINK_HOPS {
                        return PathBuf::new();
                    }
                    let Ok(target) = fs::read_link(&resolved) else {
                        return PathBuf::new();
                    };
                    hops += 1;
                    resolved.pop();
                    if target.is_absolute() {
                        resolved.clear();
                    }
                    push_components_front(&mut queue, &target);
                }
            }
            _ => {}
        }
    }

    resolved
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
