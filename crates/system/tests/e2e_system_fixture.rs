//! End-to-end test: run `SystemContainer` on real `fixtures/fx-hoodie.psd` -> MP4 + JSONL evidence.

use std::collections::HashMap;
use std::fs::File;
use std::path::Path;
use std::sync::Arc;

use craft_media::isobmff::{TrackKind, open as open_mp4};
use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_compositor::load_psd_root_layers;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_compositor::taxonomy_compositor_preparation_vo::{
    CompositorOperationVO, CompositorRequestVO, CompositorResponseVO,
};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_compositor::taxonomy_compositor_vo::{
    CanvasMapping, CanvasRect, CompositedSceneVO, ScreenSpaceTransform,
};
use psd_render::root_render_container::RenderContainer;
use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineStage, PsdToMp4Config};
use psd_system::{
    CapabilitiesSystemPipeline, ISystemConfigurationProtocol, RenderRequestVO, SystemConfigVO,
    SystemContainer, SystemContainerOverrides, SystemDomainError, SystemErrorCode,
};
use serde_json::Value;

struct TempDirConfig {
    cfg: SystemConfigVO,
}

impl ISystemConfigurationProtocol for TempDirConfig {
    fn load(&self) -> Result<SystemConfigVO, SystemDomainError> {
        Ok(self.cfg.clone())
    }
}

/// Test `CompositorAggregate` that extracts real layers from `fixtures/fx-hoodie.psd`
/// via `load_psd_root_layers` and yields `SceneFrame`s for `CapabilitiesSystemPipeline`.
struct FixtureCompositorAdapter {
    frames: Vec<SceneFrame>,
}

impl CompositorAggregate for FixtureCompositorAdapter {
    fn execute(
        &self,
        request: CompositorRequestVO,
    ) -> Result<CompositorResponseVO, CompositorDomainError> {
        match request.operation {
            CompositorOperationVO::PrepareScene => {
                let psd_path = request.psd_path.unwrap_or_default();
                let work_dir = request.work_dir.unwrap_or_default();
                let bg = SceneLayer::new("bg", "Background", SceneLayerKind::Canvas, "")
                    .map_err(|e| CompositorDomainError::Validation(e.to_string()))?;
                let canvas = SceneLayer::new("canvas", "Canvas", SceneLayerKind::Canvas, "")
                    .map_err(|e| CompositorDomainError::Validation(e.to_string()))?;
                let scene = CompositedSceneVO {
                    source_path: psd_path,
                    scripting_manifest_path: work_dir.join("scripting_manifest.json"),
                    animator_manifest_path: work_dir.join("animator_manifest.json"),
                    total_frames: self.frames.len() as u32,
                    fps: 30.0,
                    output_size: (64, 64),
                    scene_tex_dir: work_dir.join("scene-textures"),
                    manifest_layers: Vec::new(),
                    animator_layers: HashMap::new(),
                    layer_images: HashMap::new(),
                    canvas_size: (64, 64),
                    scene_origin: (0, 0),
                    design_mockup_layers: Vec::new(),
                    background_plane: bg,
                    canvas_plane: canvas,
                    runtime_document_rect: (0, 0, 64, 64),
                    doc_canvas_rect: CanvasRect::default(),
                    screen_transform: ScreenSpaceTransform::from_source_bounds(
                        (0.0, 0.0, 64.0, 64.0),
                        (0.0, 0.0, 64.0, 64.0),
                        1.0,
                    )
                    .map_err(CompositorDomainError::Validation)?,
                    mapping: CanvasMapping::from_scene_bounds((64, 64), (64, 64), (0, 0), None),
                    camera_distance: 100.0,
                    scene_fit_scale: 1.0,
                    ui_scale: 1.0,
                };
                Ok(
                    CompositorResponseVO::new(CompositorOperationVO::PrepareScene)
                        .with_scene(scene),
                )
            }
            CompositorOperationVO::IterFrames => {
                Ok(CompositorResponseVO::new(CompositorOperationVO::IterFrames)
                    .with_frames(self.frames.clone()))
            }
            CompositorOperationVO::BuildFrame => {
                let idx = request.frame_index.unwrap_or(0);
                let frame = self.frames.get(idx).cloned().ok_or_else(|| {
                    CompositorDomainError::Validation(format!("frame {idx} out of range"))
                })?;
                Ok(CompositorResponseVO::new(CompositorOperationVO::BuildFrame).with_frame(frame))
            }
            CompositorOperationVO::SetProgressCallback => Ok(CompositorResponseVO::new(
                CompositorOperationVO::SetProgressCallback,
            )),
            CompositorOperationVO::Cancel => {
                Ok(CompositorResponseVO::new(CompositorOperationVO::Cancel))
            }
            CompositorOperationVO::GetActive => {
                Ok(CompositorResponseVO::new(CompositorOperationVO::GetActive).with_active(false))
            }
            CompositorOperationVO::GetStage => {
                Ok(CompositorResponseVO::new(CompositorOperationVO::GetStage)
                    .with_stage(PipelineStage::Idle))
            }
        }
    }
}

/// E2E test for `CapabilitiesSystemPipeline` + `RenderContainer` using `fixtures/fx-hoodie.psd`.
///
/// Injects `FixtureCompositorAdapter` to rasterize the PSD layers into frames while
/// `CompositorContainer` support for `fx-hoodie.psd` is tracked separately (see
/// `e2e_default_deferred_pipeline_records_structured_compositor_error` and the ignored
/// `e2e_deferred_pipeline_full_fx_hoodie_psd` test below).
#[test]
fn e2e_real_psd_fixture_produces_valid_mp4_and_evidence_jsonl() {
    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fx-hoodie.psd");
    assert!(fixture.is_file(), "missing fixture: {}", fixture.display());

    let root_layers = load_psd_root_layers(&fixture, None).expect("load fx-hoodie.psd");
    assert!(!root_layers.is_empty(), "fixture should have layers");

    let mut scene_layers = Vec::new();
    for (idx, (name, (_bounds, record))) in root_layers.iter().take(4).enumerate() {
        let mut layer = SceneLayer::new(
            format!("psd_{idx}"),
            name.clone(),
            SceneLayerKind::Design,
            "",
        )
        .expect("layer");
        layer.image_data = Some(record.image.clone());
        scene_layers.push(layer);
    }
    let frames: Vec<SceneFrame> = (0..2u32)
        .map(|frame_index| SceneFrame {
            layers: scene_layers.clone(),
            camera: CameraState::default(),
            output_size: (64, 64),
            frame_index,
        })
        .collect();

    let dir = tempfile::tempdir().expect("tempdir");
    let cfg = SystemConfigVO {
        output_dir: FilePath::from(dir.path().join("out")),
        workspace_dir: FilePath::from(dir.path().join("ws")),
        ..SystemConfigVO::default()
    };

    let render_cfg = PsdToMp4Config {
        width: 64,
        height: 64,
        ..Default::default()
    };
    let compositor_agg: Arc<dyn CompositorAggregate> =
        Arc::new(FixtureCompositorAdapter { frames });
    let renderer = RenderContainer::new("ffmpeg", Some("cpu"));
    let pipeline = Arc::new(CapabilitiesSystemPipeline::new(
        compositor_agg,
        renderer.aggregate(),
        render_cfg,
    ));

    let container = SystemContainer::new(SystemContainerOverrides {
        configuration: Some(Arc::new(TempDirConfig { cfg })),
        pipeline: Some(pipeline),
        ..SystemContainerOverrides::default()
    });

    let req = RenderRequestVO::new(fixture).expect("valid render request");
    let handle = container
        .orchestrator
        .start_render(req, None)
        .expect("start_render");
    assert!(!handle.queued);

    let result = container
        .orchestrator
        .wait_for_completion(handle.run_id, Some(Duration::from_seconds(120.0)))
        .expect("wait_for_completion");

    assert_eq!(
        result.state,
        PipelineStage::Completed,
        "expected completed run: {result:?}"
    );
    assert!(result.completed(), "expected completed run: {result:?}");
    assert_eq!(result.total_frames, FrameCount::new(2));
    assert!(result.frame_rate.fps > 0.0 && result.frame_rate.fps.is_finite());

    let video_path = result.video_path.as_ref().expect("video_path");
    let mp4_file = Path::new(&video_path.value);
    assert!(
        mp4_file.is_file(),
        "missing MP4 output: {}",
        mp4_file.display()
    );

    let file = File::open(mp4_file).expect("open mp4");
    let info = open_mp4(file).expect("parse MP4 container");
    assert!(
        info.tracks.iter().any(|t| t.kind == TrackKind::Video),
        "MP4 should contain a video track"
    );

    assert_eq!(result.evidence_paths.len(), 1);
    let evidence_file = Path::new(&result.evidence_paths[0].value);
    assert!(
        evidence_file.is_file(),
        "missing evidence JSONL: {}",
        evidence_file.display()
    );
    let raw_jsonl = std::fs::read_to_string(evidence_file).expect("read evidence jsonl");
    let records: Vec<Value> = raw_jsonl
        .lines()
        .filter(|l| !l.trim().is_empty())
        .map(|l| serde_json::from_str(l).expect("valid jsonl record"))
        .collect();
    assert!(!records.is_empty(), "evidence JSONL must not be empty");
    let run_id_str = handle.run_id.to_string();
    assert!(
        records.iter().all(|r| r["run_id"] == run_id_str),
        "all evidence records must carry run_id {run_id_str}"
    );
    let stages: Vec<&str> = records.iter().filter_map(|r| r["stage"].as_str()).collect();
    assert!(
        stages.contains(&"validating"),
        "missing validating stage in {stages:?}"
    );
    assert!(
        stages.contains(&"compositing") || stages.contains(&"encoding"),
        "missing intermediate compositing/encoding stage in {stages:?}"
    );
    let last = records.last().expect("last record");
    assert_eq!(last["status"], "completed");
}

#[test]
#[ignore = "tracked until CompositorContainer supports fixtures/fx-hoodie.psd"]
fn e2e_deferred_pipeline_full_fx_hoodie_psd() {
    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fx-hoodie.psd");
    let dir = tempfile::tempdir().expect("tempdir");
    let cfg = SystemConfigVO {
        output_dir: FilePath::from(dir.path().join("out")),
        workspace_dir: FilePath::from(dir.path().join("ws")),
        ..SystemConfigVO::default()
    };
    let container = SystemContainer::new(SystemContainerOverrides {
        configuration: Some(Arc::new(TempDirConfig { cfg })),
        raster_backend: Some("cpu".to_owned()),
        ..SystemContainerOverrides::default()
    });
    let req = RenderRequestVO::new(fixture).expect("valid render request");
    let handle = container
        .orchestrator
        .start_render(req, None)
        .expect("start_render");
    let result = container
        .orchestrator
        .wait_for_completion(handle.run_id, Some(Duration::from_seconds(120.0)))
        .expect("wait_for_completion");
    assert!(result.completed(), "expected completed run: {result:?}");
}

#[test]
fn e2e_default_deferred_pipeline_records_structured_compositor_error() {
    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fx-hoodie.psd");
    assert!(fixture.is_file(), "missing fixture: {}", fixture.display());

    let dir = tempfile::tempdir().expect("tempdir");
    let cfg = SystemConfigVO {
        output_dir: FilePath::from(dir.path().join("out")),
        workspace_dir: FilePath::from(dir.path().join("ws")),
        ..SystemConfigVO::default()
    };

    let container = SystemContainer::new(SystemContainerOverrides {
        configuration: Some(Arc::new(TempDirConfig { cfg })),
        raster_backend: Some("cpu".to_owned()),
        ..SystemContainerOverrides::default()
    });

    let req = RenderRequestVO::new(fixture).expect("valid render request");
    let handle = container
        .orchestrator
        .start_render(req, None)
        .expect("start_render");
    let result = container
        .orchestrator
        .wait_for_completion(handle.run_id, Some(Duration::from_seconds(30.0)))
        .expect("wait_for_completion");

    assert_eq!(result.state, PipelineStage::Failed);
    let err = result.error.as_ref().expect("structured error");
    assert_eq!(err.code, SystemErrorCode::CompositingFailed);
    assert_eq!(result.evidence_paths.len(), 1);
    let raw_jsonl =
        std::fs::read_to_string(&result.evidence_paths[0].value).expect("read evidence jsonl");
    assert!(raw_jsonl.contains("\"error\""));
    assert!(raw_jsonl.contains("\"failed\""));
}
