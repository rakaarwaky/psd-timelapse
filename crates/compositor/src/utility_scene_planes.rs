//! Stateless construction of static workspace background and document canvas planes.
//
//! Mirrors `modules/compositor/src/utility_scene_planes.py`.

use std::path::Path;

use image::{Rgba, RgbaImage};

use crate::taxonomy_compositor_constant::{
    BACKGROUND_COLOR_BLACK, BACKGROUND_COLOR_GRAY, BACKGROUND_COLOR_WHITE, PANEL_COLOR,
};
use crate::taxonomy_compositor_scene_vo::{
    Scale3, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};

/// Resolve a named background preset to its RGBA fill color.
#[must_use]
pub fn resolve_background_color(background: Option<&str>) -> [u8; 4] {
    match background.map(str::to_ascii_lowercase).as_deref() {
        Some("black") => BACKGROUND_COLOR_BLACK,
        Some("white") => BACKGROUND_COLOR_WHITE,
        Some("gray") => BACKGROUND_COLOR_GRAY,
        _ => PANEL_COLOR,
    }
}

/// Build the opaque workspace background plane at z=-200.
pub fn build_workspace_background_plane(
    texture_dir: &Path,
    output_size: (u32, u32),
    background_color: [u8; 4],
) -> SceneLayer {
    let image = RgbaImage::from_fn(output_size.0, output_size.1, move |_, _| {
        Rgba([
            background_color[0],
            background_color[1],
            background_color[2],
            background_color[3],
        ])
    });
    let texture_path = texture_dir.join("workspace-background.png");
    image.save(&texture_path).ok();
    let mut layer = SceneLayer::new(
        "workspace-background",
        "Workspace Background",
        SceneLayerKind::Canvas,
        texture_path.to_string_lossy(),
    )
    .unwrap_or_else(|_| SceneLayer::default());
    layer.transform = SceneTransform::new(
        Vector3::new(0.0, 0.0, -200.0),
        Default::default(),
        Scale3::new(1.0, 1.0, 1.0),
    );
    layer.image_data = Some(image);
    layer.visible = true;
    layer
}

/// Build the document canvas plane at z=-100.
pub fn build_document_canvas_plane(
    texture_dir: &Path,
    output_size: (u32, u32),
    canvas_scale: f32,
    background_color: [u8; 4],
) -> SceneLayer {
    let image = RgbaImage::from_fn(output_size.0, output_size.1, move |_, _| {
        Rgba([
            background_color[0],
            background_color[1],
            background_color[2],
            background_color[3],
        ])
    });
    let texture_path = texture_dir.join("document-canvas.png");
    image.save(&texture_path).ok();
    let mut layer = SceneLayer::new(
        "document-canvas",
        "Document Canvas",
        SceneLayerKind::Canvas,
        texture_path.to_string_lossy(),
    )
    .unwrap_or_else(|_| SceneLayer::default());
    layer.transform = SceneTransform::new(
        Vector3::new(0.0, 0.0, -100.0),
        Default::default(),
        Scale3::new(canvas_scale, canvas_scale, 1.0),
    );
    layer.image_data = Some(image);
    layer.visible = true;
    layer
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::taxonomy_compositor_constant::CANVAS_COLOR;
    use tempfile::tempdir;

    #[test]
    fn workspace_background_has_correct_depth() {
        let dir = tempdir().unwrap();
        let layer = build_workspace_background_plane(dir.path(), (100, 100), PANEL_COLOR);
        assert_eq!(layer.transform.position.z, -200.0);
        assert_eq!(layer.transform.scale.x, 1.0);
    }

    #[test]
    fn document_canvas_has_correct_depth_and_scale() {
        let dir = tempdir().unwrap();
        let layer = build_document_canvas_plane(dir.path(), (100, 100), 0.5, CANVAS_COLOR);
        assert_eq!(layer.transform.position.z, -100.0);
        assert_eq!(layer.transform.scale.x, 0.5);
    }

    #[test]
    fn resolve_background_color_falls_back_to_panel() {
        assert_eq!(resolve_background_color(Some("unknown")), PANEL_COLOR);
        assert_eq!(resolve_background_color(None), PANEL_COLOR);
    }
}
