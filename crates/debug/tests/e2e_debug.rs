//! End-to-end tests: staged manifests + `CompositedSceneVO` -> `DebugContainer` `FromScene` verbs (AES103).

use std::collections::HashMap;
use std::path::PathBuf;

use psd_animator::taxonomy_animator_vo::AnimatorRequestVO;
use psd_compositor::root_compositor_container::CompositorContainer;
use psd_compositor::taxonomy_compositor_scene_vo::{SceneLayer, SceneLayerKind};
use psd_compositor::taxonomy_compositor_vo::{
    CanvasMapping, CanvasRect, CompositedSceneVO, ScreenSpaceTransform,
};
use psd_compositor::taxonomy_design_mockup_vo::LayerImageMap;
use psd_compositor::utility_psd_loader::load_psd_root_layers;
use psd_debug::{
    DEBUG_OUTPUT_SIZE, DebugAggregate, DebugContainer, DebugDomainError, DebugOperationVO,
    DebugRequestVO, infer_scene_bounds,
};
use psd_scripting::taxonomy_scripting_vo::{ScriptingOperationVO, ScriptingRequestVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use serde_json::Value;
use tempfile::tempdir;

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name)
}

#[test]
fn e2e_run_mockup_and_cursor_from_scene_on_real_fixture() -> Result<(), Box<dyn std::error::Error>>
{
    let psd = fixture_path("sycan-pants.psd");
    let work_dir = tempdir()?;
    let debug_out = tempdir()?;
    let tex_dir = work_dir.path().join("textures");
    std::fs::create_dir_all(&tex_dir)?;

    let compositor = CompositorContainer::new(None, None, None);
    let scripting_path = work_dir.path().join("scripting.json");
    let animator_path = work_dir.path().join("animator.json");

    compositor.scripting().execute(ScriptingRequestVO {
        operation: ScriptingOperationVO::Orchestrate,
        psd_path: Some(PsdFilePathVO::from(psd.as_path())),
        output_path: Some(ManifestPathVO::new(
            scripting_path.to_string_lossy().into_owned(),
        )),
        ..ScriptingRequestVO::default()
    })?;

    compositor.animator().execute(
        AnimatorRequestVO::orchestrate(FilePath::new(scripting_path.to_string_lossy()))
            .with_output_path(FilePath::new(animator_path.to_string_lossy()))
            .with_psd_path(FilePath::new(psd.to_string_lossy())),
    )?;

    let scripting_json: Value = serde_json::from_str(&std::fs::read_to_string(&scripting_path)?)?;
    let animator_json: Value = serde_json::from_str(&std::fs::read_to_string(&animator_path)?)?;
    let manifest_layers = scripting_json["layers"]
        .as_array()
        .cloned()
        .unwrap_or_default();
    let animator_layers: HashMap<String, Value> = animator_json["layers"]
        .as_object()
        .map(|obj| obj.iter().map(|(k, v)| (k.clone(), v.clone())).collect())
        .unwrap_or_default();

    let records = load_psd_root_layers(&psd, None)?;
    let layer_images: LayerImageMap = records
        .into_iter()
        .map(|(k, (bbox, rec))| (k, (bbox, std::sync::Arc::new(rec.image))))
        .collect();
    let (scene_size, scene_origin) = infer_scene_bounds(&layer_images)?;

    let doc_rect = (64, 60, 760, 1920);
    let mapping = CanvasMapping::from_scene_bounds(
        DEBUG_OUTPUT_SIZE,
        scene_size,
        scene_origin,
        Some(CanvasRect {
            left: doc_rect.0 as f32,
            top: doc_rect.1 as f32,
            right: doc_rect.2 as f32,
            bottom: doc_rect.3 as f32,
        }),
    );
    let base_layers = compositor.design_mockup().map_layers(
        &layer_images,
        &manifest_layers,
        scene_size,
        &tex_dir,
        scene_origin,
    );

    let bg = SceneLayer::new("bg", "Background", SceneLayerKind::Canvas, String::new())?;
    let canvas_plane = SceneLayer::new("canvas", "Canvas", SceneLayerKind::Canvas, String::new())?;

    let scene = CompositedSceneVO {
        source_path: psd,
        scripting_manifest_path: scripting_path,
        animator_manifest_path: animator_path,
        total_frames: animator_json["total_frames"].as_u64().unwrap_or(30) as u32,
        fps: animator_json["fps"].as_f64().unwrap_or(30.0) as f32,
        output_size: DEBUG_OUTPUT_SIZE,
        scene_tex_dir: tex_dir,
        manifest_layers,
        animator_layers,
        layer_images,
        canvas_size: scene_size,
        scene_origin,
        design_mockup_layers: base_layers,
        background_plane: bg,
        canvas_plane,
        runtime_document_rect: doc_rect,
        doc_canvas_rect: mapping.document_rect,
        screen_transform: ScreenSpaceTransform::from_source_bounds(
            (
                scene_origin.0 as f32,
                scene_origin.1 as f32,
                (scene_origin.0 + scene_size.0) as f32,
                (scene_origin.1 + scene_size.1) as f32,
            ),
            (
                doc_rect.0 as f32,
                doc_rect.1 as f32,
                doc_rect.2 as f32,
                doc_rect.3 as f32,
            ),
            0.92,
        )?,
        mapping,
        camera_distance: 1800.0,
        scene_fit_scale: 1.0,
        ui_scale: 1.0,
    };

    let debug = DebugContainer::new(
        Some(compositor.scripting().clone()),
        Some(compositor.animator().clone()),
    );
    let out_vo = FilePath::new(debug_out.path().to_string_lossy().into_owned());

    let mockup_req =
        DebugRequestVO::run_mockup_from_scene(scene.clone(), Some(0), Some(out_vo.clone()));
    let mockup_resp = debug.orchestrator().execute(&mockup_req)?;
    assert_eq!(mockup_resp.operation, DebugOperationVO::RunMockupFromScene);
    assert!(mockup_resp.debug_dir.is_some());
    assert_eq!(mockup_resp.rendered_frames.as_ref().map(Vec::len), Some(1));
    assert!(debug_out.path().join("frame-0000.png").is_file());

    let cursor_req =
        DebugRequestVO::run_cursor_from_scene(scene.clone(), Some(0), Some(out_vo.clone()));
    let cursor_resp = debug.orchestrator().execute(&cursor_req)?;
    assert_eq!(cursor_resp.operation, DebugOperationVO::RunCursorFromScene);
    assert!(cursor_resp.debug_dir.is_some());
    assert!(debug_out.path().join("cursor-frame-0000.png").is_file());

    // Zero-frame manifest validation edge case (RunMockupFromScene / RunCursorFromScene).
    let zero_anim_path = work_dir.path().join("animator-zero.json");
    let mut zero_anim = animator_json;
    zero_anim["total_frames"] = serde_json::json!(0);
    std::fs::write(&zero_anim_path, serde_json::to_string(&zero_anim)?)?;
    let mut zero_scene = scene;
    zero_scene.animator_manifest_path = zero_anim_path;
    zero_scene.total_frames = 0;

    let zero_mockup_err = debug
        .orchestrator()
        .execute(&DebugRequestVO::run_mockup_from_scene(
            zero_scene.clone(),
            None,
            Some(out_vo.clone()),
        ))
        .expect_err("zero total_frames must fail RunMockupFromScene");
    assert!(matches!(zero_mockup_err, DebugDomainError::Validation(_)));

    let zero_cursor_err = debug
        .orchestrator()
        .execute(&DebugRequestVO::run_cursor_from_scene(
            zero_scene,
            None,
            Some(out_vo),
        ))
        .expect_err("zero total_frames must fail RunCursorFromScene");
    assert!(matches!(zero_cursor_err, DebugDomainError::Validation(_)));

    Ok(())
}
