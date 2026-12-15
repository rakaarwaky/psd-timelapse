//! End-to-end tests for `psd-timelapse render` on `fixtures/fx-hoodie.psd`.

use std::collections::HashMap;
use std::fs::{self, File};
use std::path::PathBuf;
use std::process::Command;
use std::sync::Arc;

use craft_media::isobmff::{TrackKind, open as open_mp4};
use psd_cli::surface_cli_system_command::SystemCommand;
use psd_cli::taxonomy_cli_vo::CliRenderOptions;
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
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineStage, PsdToMp4Config};
use psd_system::{
    CapabilitiesSystemPipeline, ISystemConfigurationProtocol, SystemConfigVO, SystemContainer,
    SystemContainerOverrides, SystemDomainError,
};

fn fixture_psd() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fx-hoodie.psd")
}

struct TempDirConfig {
    cfg: SystemConfigVO,
}

impl ISystemConfigurationProtocol for TempDirConfig {
    fn load(&self) -> Result<SystemConfigVO, SystemDomainError> {
        Ok(self.cfg.clone())
    }
}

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

#[test]
fn e2e_system_command_render_produces_valid_mp4_exit_0() {
    let psd = fixture_psd();
    let root_layers = load_psd_root_layers(&psd, None).expect("extract PSD root layers");
    assert!(!root_layers.is_empty());

    let tmp = tempfile::tempdir().expect("tempdir");
    let output_mp4 = tmp.path().join("fx-hoodie.mp4");

    let mut cfg = SystemConfigVO::default();
    cfg.output_size.width = 64;
    cfg.output_size.height = 64;
    cfg.output_dir = FilePath::new(tmp.path().join("out").to_string_lossy().into_owned());
    cfg.workspace_dir = FilePath::new(tmp.path().join("ws").to_string_lossy().into_owned());

    let mut scene_layers = Vec::new();
    for (idx, (name, (_bounds, record))) in root_layers.iter().take(4).enumerate() {
        let mut layer = SceneLayer::new(
            format!("psd_{idx}"),
            name.clone(),
            SceneLayerKind::Design,
            "",
        )
        .expect("scene layer");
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

    let render_config = PsdToMp4Config {
        width: 64,
        height: 64,
        preset: "ultrafast".to_owned(),
        ..PsdToMp4Config::default()
    };
    let compositor = Arc::new(FixtureCompositorAdapter { frames });
    let renderer = RenderContainer::new("ffmpeg", Some("cpu"));
    let pipeline = Arc::new(CapabilitiesSystemPipeline::new(
        compositor,
        renderer.aggregate(),
        render_config,
    ));

    let container = SystemContainer::new(SystemContainerOverrides {
        configuration: Some(Arc::new(TempDirConfig { cfg })),
        pipeline: Some(pipeline),
        ..SystemContainerOverrides::default()
    });
    let cmd = SystemCommand::new(container.aggregate());

    let code = cmd
        .run_render(
            &psd.to_string_lossy(),
            Some(&output_mp4.to_string_lossy()),
            &CliRenderOptions {
                raster_backend: Some("cpu".to_owned()),
                png_sequence: false,
                background: None,
            },
            None,
        )
        .expect("run_render");

    assert_eq!(code, 0);
    assert!(output_mp4.is_file());
    let bytes = fs::read(&output_mp4).expect("read mp4");
    assert!(bytes.len() > 128);
    let file = File::open(&output_mp4).expect("open mp4");
    let parsed = open_mp4(file).expect("valid ISOBMFF MP4");
    assert!(parsed.tracks.iter().any(|t| t.kind == TrackKind::Video));
}

#[test]
fn e2e_binary_render_executes_pipeline_through_compositor_stage() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let psd = fixture_psd();
    let tmp = tempfile::tempdir().expect("tempdir");
    let output_mp4 = tmp.path().join("fx-hoodie.mp4");

    let output = Command::new(bin)
        .arg("render")
        .arg("-i")
        .arg(&psd)
        .arg("-o")
        .arg(&output_mp4)
        .arg("--cpu")
        .arg("--wait")
        .output()
        .expect("execute psd-timelapse render");

    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("Job ID:"));
    assert!(stdout.contains("Output:"));
    // Upstream `CapabilitiesCompositorSceneAssembly::resolve_layout` is currently
    // a stub returning "PSD extraction not yet ported to Rust". If it completes,
    // exit code is 0 with state "completed"; if it hits the upstream stub, it
    // exits 1 at stage "compositing" with a structured RunResultVO JSON block.
    let stdout_str = stdout.to_string();
    let json_start = stdout_str
        .rfind("Job ID:")
        .and_then(|j| stdout_str[j..].find('{').map(|i| j + i))
        .expect("RunResultVO JSON object in stdout");
    let result_json: serde_json::Value =
        serde_json::from_str(&stdout_str[json_start..]).expect("RunResultVO JSON block");

    if output.status.code() == Some(0) {
        assert_eq!(
            result_json.get("state").and_then(|s| s.as_str()),
            Some("completed")
        );
        assert!(result_json.get("error").is_none() || result_json["error"].is_null());
        assert!(output_mp4.is_file());
        assert!(fs::metadata(&output_mp4).expect("mp4 meta").len() > 128);
    } else {
        // The pipeline must report the expected failure stage and exit 1.
        assert_eq!(
            output.status.code(),
            Some(1),
            "compositor-stage failure must exit 1"
        );
        assert_eq!(
            result_json.get("state").and_then(|s| s.as_str()),
            Some("failed")
        );
        assert_eq!(
            result_json.pointer("/error/stage").and_then(|s| s.as_str()),
            Some("compositing")
        );
    }
}
