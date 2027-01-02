//! Camera-manifest enforcement failure paths (BE-S3-008): a missing or
//! malformed camera-manifest.json at the enforcement phase fails the run
//! with an error naming the file, instead of silently disabling
//! threeD with motionBlur disabled.

use psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
use psd_compositor::capabilities_compositor_session_drive::CapabilitiesCompositorEffectcraftSessionDrive;
use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionDriveProtocol;
use psd_compositor::taxonomy_compositor_vo::SessionPreparationParams;
use psd_scripting::LayerManifest;
use serde_json::json;

fn manifest_layer() -> LayerManifest {
    LayerManifest {
        id: "layer_1".to_owned(),
        name: "Layer 1".to_owned(),
        bounds: psd_shared::taxonomy_common_vo::Rect2D::default(),
        visible: true,
        sequence_folder: String::new(),
        animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::None,
        motion: String::new(),
        source_direction: String::new(),
        visible_range: (0, 0),
        duration: 0.0,
        clip_duration: 0.0,
        blend_mode: "normal".to_owned(),
        mask_texture_path: None,
    }
}

fn drive_with_camera_manifest(camera_bytes: Option<&[u8]>) -> Result<(), String> {
    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj_path = dir.path().join("out.ecproj");
    let source_path = dir.path().join("in.psd");
    std::fs::write(&source_path, b"fake psd").expect("write source");
    let camera_manifest = dir.path().join("camera-manifest.json");
    if let Some(bytes) = camera_bytes {
        std::fs::write(&camera_manifest, bytes).expect("write camera manifest");
    }
    let brush_manifest = dir.path().join("brush-manifest.json");
    let drag_manifest = dir.path().join("drag-manifest.json");
    let manifest_layers = vec![manifest_layer()];

    let mut session =
        psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession::with_fake_transport();
    let drive = CapabilitiesCompositorEffectcraftSessionDrive::new();
    let mask_reveal = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let camera = CapabilitiesCompositorEffectcraftCamera::new();

    let params = SessionPreparationParams {
        ecproj_path: &ecproj_path,
        source_path: &source_path,
        fps_f64: 30.0,
        duration_sec: 2.0,
        total_frames: 60,
        manifest_layers: &manifest_layers,
        manifest_canvas: None,
        camera_manifest_path: &camera_manifest,
        brush_manifest_path: &brush_manifest,
        drag_manifest_path: &drag_manifest,
    };

    drive
        .drive_session_preparation(
            &mut session,
            &|| Ok(()),
            &mask_reveal,
            &camera,
            psd_compositor::contract_compositor_protocol::EffectcraftManifestApplySeams {
                drag_apply: &psd_compositor::capabilities_compositor_effectcraft_drag_apply::CapabilitiesCompositorEffectcraftDragApply::new(),
                brush_apply: &psd_compositor::capabilities_compositor_effectcraft_brush_apply::CapabilitiesCompositorEffectcraftBrushApply::new(),
            },
            params,
        )
        .map(|_| ())
        .map_err(|err| err.to_string())
}

#[test]
fn truncated_camera_manifest_fails_the_run_naming_the_file() {
    let err = drive_with_camera_manifest(Some(b"{\"camera_keyframes\":"))
        .expect_err("truncated camera manifest must fail the run");
    assert!(
        err.contains("camera manifest") && err.contains("camera-manifest.json"),
        "error must name the camera manifest file: {err}"
    );
}

#[test]
fn missing_camera_manifest_fails_the_run_naming_the_file() {
    let err =
        drive_with_camera_manifest(None).expect_err("missing camera manifest must fail the run");
    assert!(
        err.contains("camera manifest") && err.contains("camera-manifest.json"),
        "error must name the camera manifest file: {err}"
    );
}

#[test]
fn valid_camera_manifest_with_empty_three_d_layers_still_succeeds() {
    let bytes = serde_json::to_vec(&json!({
        "camera_keyframes": [],
        "three_d_layers": []
    }))
    .expect("serialize");
    drive_with_camera_manifest(Some(&bytes)).expect("valid manifest must succeed");
}
