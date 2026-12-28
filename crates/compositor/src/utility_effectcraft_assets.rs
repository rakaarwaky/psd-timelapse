//! Shared overlay asset lookup for EffectCraft sessions.
//!
//! Resolves the canonical filesystem path of `brush.png` / `cursor.png`.

use crate::taxonomy_compositor_error::CompositorDomainError;

/// Locate a shared asset file in `crates/shared/assets`.
///
/// Searches CWD-relative repo paths, the executable's directory tree, and the
/// build-tree `CARGO_MANIFEST_DIR` fallback; returns the canonicalized path
/// of the first existing candidate.
fn locate_shared_asset(file_name: &str) -> Result<std::path::PathBuf, CompositorDomainError> {
    let mut candidates: Vec<std::path::PathBuf> = [
        format!("crates/shared/assets/{file_name}"),
        format!("../../shared/assets/{file_name}"),
        format!("../shared/assets/{file_name}"),
        format!("./crates/shared/assets/{file_name}"),
    ]
    .into_iter()
    .map(std::path::PathBuf::from)
    .collect();
    if let Ok(exe) = std::env::current_exe()
        && let Some(dir) = exe.parent()
    {
        candidates.push(dir.join("crates/shared/assets").join(file_name));
        candidates.push(dir.join("assets").join(file_name));
    }
    candidates.push(
        std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../shared/assets")
            .join(file_name),
    );

    for candidate in &candidates {
        if candidate.exists() {
            return candidate
                .canonicalize()
                .map_err(|e| CompositorDomainError::Io(e.to_string()));
        }
    }

    let searched = candidates
        .iter()
        .map(|p| p.display().to_string())
        .collect::<Vec<_>>()
        .join(", ");
    Err(CompositorDomainError::Validation(format!(
        "{file_name} not found in shared assets (searched: {searched}; place {file_name} in <exe_dir>/assets/{file_name} or crates/shared/assets/{file_name})"
    )))
}

/// Locate `brush.png` in shared assets.
pub fn locate_brush_asset() -> Result<std::path::PathBuf, CompositorDomainError> {
    locate_shared_asset("brush.png")
}

/// Locate `cursor.png` in shared assets.
pub fn locate_cursor_asset() -> Result<std::path::PathBuf, CompositorDomainError> {
    locate_shared_asset("cursor.png")
}
