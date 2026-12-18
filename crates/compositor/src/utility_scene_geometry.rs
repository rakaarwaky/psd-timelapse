//! Scene geometry for the full-frame document viewport and safe area.
//!
//! Mirrors `modules/compositor/src/utility_scene_geometry.py`.

use crate::taxonomy_compositor_error::CompositorDomainError;

/// Return the full-frame document viewport for the given output size.
pub fn document_viewport_rect(
    output_size: (u32, u32),
) -> Result<(u32, u32, u32, u32), CompositorDomainError> {
    let (width, height) = output_size;
    if width == 0 || height == 0 {
        return Err(CompositorDomainError::Validation(
            "Output size must be positive".to_owned(),
        ));
    }
    Ok((0, 0, width, height))
}
