//! Integration tests for `psd-debug` container, CPU rasterizer, and texture registry (AES103).

use image::{Rgba, RgbaImage};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::utility_texture_registry::store_texture;
use psd_debug::{
    DebugAggregate, DebugContainer, DebugCursorFrameRequestVO, DebugFrameRequestVO, DebugRequestVO,
    DebugSubdirVO, IDebugInspectionProtocol,
};
use psd_shared::taxonomy_common_vo::FilePath;
use tempfile::tempdir;

#[test]
fn inspection_composites_scene_layer_through_cpu_rasterizer()
-> Result<(), Box<dyn std::error::Error>> {
    let dir = tempdir()?;
    let container = DebugContainer::new(None, None);
    let out_path = dir.path().join("debug-frame.png");

    let mut layer = SceneLayer::new("rect", "Rect", SceneLayerKind::Design, String::new())?;
    layer.image_data = Some(RgbaImage::from_pixel(80, 80, Rgba([220, 40, 40, 255])));
    layer.transform =
        SceneTransform::new(Vector3::default(), Default::default(), Default::default());

    let mut req = DebugFrameRequestVO::new(
        CameraState::canonical(),
        FilePath::new(out_path.to_string_lossy().into_owned()),
    );
    req.layers = vec![layer];
    req.output_size = (540, 960);
    req.frame_index = 3;

    container.inspection().compose_debug_frame(&req)?;
    let saved = image::open(&out_path)?.to_rgba8();
    assert_eq!(saved.dimensions(), (540, 960));
    assert!(
        saved
            .pixels()
            .any(|p| p[0] > 180 && p[1] < 80 && p[2] < 80 && p[3] == 255),
        "composited debug frame must contain red-dominant pixels from input SceneLayer"
    );
    Ok(())
}

#[test]
fn cursor_frame_resolves_overlay_from_texture_registry_or_missing_gracefully()
-> Result<(), Box<dyn std::error::Error>> {
    let dir = tempdir()?;
    let container = DebugContainer::new(None, None);

    let virtual_cursor = "virtual-debug-cursor-overlay.png";
    let overlay = RgbaImage::from_pixel(32, 32, Rgba([10, 250, 10, 255]));
    store_texture(virtual_cursor, &overlay);

    let out_with_overlay = dir.path().join("cursor-with-overlay.png");
    let mut req = DebugCursorFrameRequestVO::new(FilePath::new(
        out_with_overlay.to_string_lossy().into_owned(),
    ));
    req.cursor_path = Some(FilePath::new(virtual_cursor));
    req.output_size = (256, 256);
    container.inspection().compose_cursor_frame(&req)?;

    let out_missing = dir.path().join("cursor-missing-overlay.png");
    let mut req_missing =
        DebugCursorFrameRequestVO::new(FilePath::new(out_missing.to_string_lossy().into_owned()));
    req_missing.cursor_path = Some(FilePath::new("/nonexistent/cursor-overlay.png"));
    req_missing.output_size = (256, 256);
    container.inspection().compose_cursor_frame(&req_missing)?;

    let img_with = image::open(&out_with_overlay)?.to_rgba8();
    let img_without = image::open(&out_missing)?.to_rgba8();
    assert_ne!(img_with.as_raw(), img_without.as_raw());

    let disk_overlay_path = dir.path().join("disk-cursor-overlay.png");
    RgbaImage::from_pixel(32, 32, Rgba([250, 10, 250, 255])).save(&disk_overlay_path)?;
    let out_disk = dir.path().join("cursor-disk-overlay.png");
    let mut req_disk =
        DebugCursorFrameRequestVO::new(FilePath::new(out_disk.to_string_lossy().into_owned()));
    req_disk.cursor_path = Some(FilePath::new(
        disk_overlay_path.to_string_lossy().into_owned(),
    ));
    req_disk.output_size = (256, 256);
    container.inspection().compose_cursor_frame(&req_disk)?;
    let img_disk = image::open(&out_disk)?.to_rgba8();
    assert_ne!(img_disk.as_raw(), img_without.as_raw());
    Ok(())
}

#[test]
fn explicit_debug_dir_preserves_existing_files() -> Result<(), Box<dyn std::error::Error>> {
    let dir = tempdir()?;
    let marker = dir.path().join("keep-me.txt");
    std::fs::write(&marker, b"keep")?;

    let container = DebugContainer::new(None, None);
    let req = DebugRequestVO::resolve_debug_dir(
        DebugSubdirVO::new("explicit-test")?,
        Some(FilePath::new(dir.path().to_string_lossy().into_owned())),
    );
    let resp = container.orchestrator().execute(&req)?;
    assert_eq!(resp.exit_code, 0);
    assert!(marker.is_file());
    Ok(())
}
