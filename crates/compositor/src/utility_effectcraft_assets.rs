//! Embedded overlay assets for EffectCraft sessions.
//!
//! `brush.png` / `cursor.png` are compiled into the binary with
//! `include_bytes!` (they are small, checked-in repo assets) so asset
//! lookup no longer depends on the process working directory, executable
//! location, or build-tree paths. Each lookup materializes the bytes to a
//! deterministic file under the OS temp directory and returns that path,
//! because EffectCraft's `file.import` expects a real filesystem path.

use std::path::PathBuf;

use crate::taxonomy_compositor_error::CompositorDomainError;

/// Embedded master brush overlay asset.
const BRUSH_PNG: &[u8] = include_bytes!("../../shared/assets/brush.png");
/// Embedded cursor overlay asset.
const CURSOR_PNG: &[u8] = include_bytes!("../../shared/assets/cursor.png");

/// Materialize embedded asset bytes to a deterministic path under the OS
/// temp directory and return it.
///
/// Existing identical bytes are reused; otherwise the bytes are written to a
/// process-unique temp file and atomically renamed over the target so
/// concurrent readers never observe a partially written file.
fn materialize_asset(file_name: &str, bytes: &[u8]) -> Result<PathBuf, CompositorDomainError> {
    let dir = std::env::temp_dir().join("psd-timelapse-assets");
    std::fs::create_dir_all(&dir).map_err(|error| {
        CompositorDomainError::Io(format!(
            "failed to create asset directory '{}': {error}",
            dir.display()
        ))
    })?;
    let path = dir.join(file_name);
    if std::fs::read(&path).is_ok_and(|existing| existing == bytes) {
        return Ok(path);
    }
    let tmp = dir.join(format!(".{file_name}.{}.tmp", std::process::id()));
    std::fs::write(&tmp, bytes).map_err(|error| {
        CompositorDomainError::Io(format!(
            "failed to materialize embedded asset '{file_name}' at '{}': {error}",
            tmp.display()
        ))
    })?;
    std::fs::rename(&tmp, &path).map_err(|error| {
        let _ = std::fs::remove_file(&tmp);
        CompositorDomainError::Io(format!(
            "failed to place embedded asset '{file_name}' at '{}': {error}",
            path.display()
        ))
    })?;
    Ok(path)
}

/// Locate (materialize) the embedded `brush.png` asset.
pub fn locate_brush_asset() -> Result<PathBuf, CompositorDomainError> {
    materialize_asset("brush.png", BRUSH_PNG)
}

/// Locate (materialize) the embedded `cursor.png` asset.
pub fn locate_cursor_asset() -> Result<PathBuf, CompositorDomainError> {
    materialize_asset("cursor.png", CURSOR_PNG)
}
