//! Debug capability: stage, render, and report visual-debug frames.
//!
//! Mirrors `modules/debug/src/capabilities_debug_composition.py`. Owns manifest
//! staging under an XDG debug dir, texture extraction, mockup and cursor frame
//! rasterization, contact sheets, and the scene-geometry report.

use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use image::{RgbaImage, imageops};
use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::silk_ease;
use psd_animator::taxonomy_animator_vo::AnimatorRequestVO;
use psd_compositor::contract_compositor_protocol::{IDesignMockupProtocol, IInteractionUIProtocol};
use psd_compositor::taxonomy_compositor_constant::{
    DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH, DOCUMENT_SAFE_INSET_PX, INTERACTION_PLANE_Z,
};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneLayer, SceneLayerKind, SceneTransform,
};
use psd_compositor::taxonomy_compositor_vo::{
    CameraFramingConfig, CameraTimeline, CanvasMapping, CanvasRect, CompositedSceneVO,
    InteractionFrameContext, InteractionSpriteVO, ScreenSpaceTransform,
};
use psd_compositor::taxonomy_design_mockup_vo::{DesignMockupFrameRequest, LayerImageMap};
use psd_compositor::utility_camera_framing::{
    compute_frame_camera_state, world_anchor_for_output_point,
};
use psd_compositor::utility_photoshop_chrome::chrome_layout;
use psd_compositor::utility_psd_loader::load_psd_root_layers;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_vo::{ScriptingOperationVO, ScriptingRequestVO};
use psd_shared::taxonomy_common_constant::DEFAULT_FPS;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use serde_json::Value;

use crate::contract_debug_aggregate::DebugAggregate;
use crate::contract_debug_protocol::IDebugInspectionProtocol;
use crate::taxonomy_debug_error::DebugDomainError;
use crate::taxonomy_debug_vo::{
    DEBUG_OUTPUT_SIZE, DebugCursorFrameRequestVO, DebugFrameRequestVO, DebugOperationVO,
    DebugOriginVO, DebugRectReportVO, DebugRequestVO, DebugResponseVO, DebugSceneReportVO,
    DebugSizeVO, DebugSubdirVO,
};
use crate::utility_debug_visualizer::{infer_scene_bounds, render_debug_contact_sheet};

/// Pre-built assets one debug subcommand consumes without re-running stages.
#[derive(Debug, Clone)]
pub struct DebugAssetBundle {
    /// Source PSD path.
    pub psd_path: PathBuf,
    /// Extracted root-layer images keyed by manifest id.
    pub layer_images: LayerImageMap,
    /// Combined scene size `(width, height)`.
    pub scene_size: (u32, u32),
    /// Combined scene origin `(x, y)`.
    pub scene_origin: (u32, u32),
    /// Photoshop document viewport `(left, top, right, bottom)`.
    pub document_rect: (u32, u32, u32, u32),
    /// Shared canvas mapping.
    pub mapping: CanvasMapping,
    /// Safe-zone screen transform.
    pub screen_transform: ScreenSpaceTransform,
    /// Parsed Scripting manifest layers.
    pub manifest_layers: Vec<Value>,
    /// Parsed Animator layers keyed by id.
    pub animator_layers: HashMap<String, Value>,
    /// Texture staging directory.
    pub tex_dir: PathBuf,
    /// Total frame count declared by Animator manifest.
    pub total_frames: usize,
    /// Frame rate declared by Animator manifest.
    pub fps: f32,
    /// Pre-mapped base layers (`None` for cursor-only runs).
    pub base_layers: Option<Vec<SceneLayer>>,
}

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Concrete Debug aggregate implementation wiring Scripting, Animator, and
/// Compositor capabilities.
pub struct DebugAggregateImpl {
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    design_mockup: Arc<dyn IDesignMockupProtocol>,
    interaction_ui: Arc<dyn IInteractionUIProtocol>,
    debug_inspection: Arc<dyn IDebugInspectionProtocol>,
}

impl DebugAggregateImpl {
    /// Construct a new `DebugAggregateImpl` from its five injected collaborators.
    #[must_use]
    pub fn new(
        scripting: Arc<dyn ScriptingAggregate>,
        animator: Arc<dyn AnimatorAggregate>,
        design_mockup: Arc<dyn IDesignMockupProtocol>,
        interaction_ui: Arc<dyn IInteractionUIProtocol>,
        debug_inspection: Arc<dyn IDebugInspectionProtocol>,
    ) -> Self {
        Self {
            scripting,
            animator,
            design_mockup,
            interaction_ui,
            debug_inspection,
        }
    }

    /// Resolve a debug output directory (sweeping default XDG dir, preserving explicit dir).
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError::Io`] if directory creation fails.
    pub fn debug_dir(
        &self,
        subdir: &DebugSubdirVO,
        explicit: Option<&FilePath>,
    ) -> Result<PathBuf, DebugDomainError> {
        resolve_debug_dir(subdir.as_str(), explicit.map(|p| p.value.as_str()))
    }

    /// Render mockup debug frame(s) with safe-area overlays and optional contact sheet.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] on invalid frame index, staging failure, or I/O failure.
    pub fn run_mockup(
        &self,
        file_path: &PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
        contact_sheet: bool,
    ) -> Result<Vec<(usize, RgbaImage)>, DebugDomainError> {
        let (frames, _) =
            self.run_mockup_with_dir(file_path, frame_index, output_dir, contact_sheet)?;
        Ok(frames)
    }

    /// Render mockup debug frames from a pre-built cached scene VO.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] on invalid frame index or I/O failure.
    pub fn run_mockup_from_scene(
        &self,
        scene: &CompositedSceneVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
    ) -> Result<Vec<(usize, RgbaImage)>, DebugDomainError> {
        let (frames, _) = self.run_mockup_from_scene_with_dir(scene, frame_index, output_dir)?;
        Ok(frames)
    }

    /// Render isolated cursor trail and brush ring overlay debug frames.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] on invalid frame index, staging failure, or I/O failure.
    pub fn run_cursor(
        &self,
        file_path: &PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
    ) -> Result<i32, DebugDomainError> {
        let (exit_code, _) = self.run_cursor_with_dir(file_path, frame_index, output_dir)?;
        Ok(exit_code)
    }

    /// Render cursor debug frames from a pre-built cached scene VO.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] on invalid frame index or I/O failure.
    pub fn run_cursor_from_scene(
        &self,
        scene: &CompositedSceneVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
    ) -> Result<(), DebugDomainError> {
        let _ = self.run_cursor_from_scene_with_dir(scene, frame_index, output_dir)?;
        Ok(())
    }

    /// Compute 2.5D scene geometry metrics and safe-zone camera coordinate mapping.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] if PSD loading or bound inference fails.
    pub fn run_inspect(
        &self,
        file_path: &PsdFilePathVO,
        as_json: bool,
    ) -> Result<DebugSceneReportVO, DebugDomainError> {
        let psd_path = Path::new(&file_path.value);
        let layer_images = load_layer_image_map(psd_path)?;
        let (scene_size, scene_origin) = infer_scene_bounds(&layer_images)?;
        let doc_rect = document_viewport_rect(DEBUG_OUTPUT_SIZE);
        let doc_width = doc_rect.2.saturating_sub(doc_rect.0);
        let doc_height = doc_rect.3.saturating_sub(doc_rect.1);
        let report = DebugSceneReportVO {
            file: file_path.value.clone(),
            scene_size: DebugSizeVO {
                width: scene_size.0,
                height: scene_size.1,
            },
            scene_origin: DebugOriginVO {
                x: scene_origin.0,
                y: scene_origin.1,
            },
            document_rect: DebugRectReportVO {
                x: doc_rect.0 as i32,
                y: doc_rect.1 as i32,
                width: doc_width as i32,
                height: doc_height as i32,
            },
            output_size: DebugSizeVO {
                width: DEBUG_OUTPUT_SIZE.0,
                height: DEBUG_OUTPUT_SIZE.1,
            },
        };
        if as_json {
            let serialized = serde_json::to_string_pretty(&report)?;
            println!("{serialized}");
        } else {
            println!("2.5D Scene Geometry for {}:", file_path.value);
            println!("  Scene Size   : {} x {} px", scene_size.0, scene_size.1);
            println!("  Scene Origin : ({}, {})", scene_origin.0, scene_origin.1);
            println!(
                "  Doc Rect     : ({}, {}) {} x {} px",
                doc_rect.0, doc_rect.1, doc_width, doc_height
            );
            println!(
                "  Output Size  : {} x {} px",
                DEBUG_OUTPUT_SIZE.0, DEBUG_OUTPUT_SIZE.1
            );
        }
        Ok(report)
    }
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl DebugAggregate for DebugAggregateImpl {
    fn execute(&self, request: &DebugRequestVO) -> Result<DebugResponseVO, DebugDomainError> {
        match request.operation {
            DebugOperationVO::ResolveDebugDir => {
                let subdir = request.subdir.as_ref().ok_or_else(|| {
                    DebugDomainError::validation("ResolveDebugDir requires a subdir on the request")
                })?;
                let path = self.debug_dir(subdir, request.explicit_dir.as_ref())?;
                let mut resp = DebugResponseVO::ok(request.operation);
                resp.debug_dir = Some(FilePath::new(path.to_string_lossy().into_owned()));
                Ok(resp)
            }
            DebugOperationVO::RunMockup => {
                let file_path = request.file_path.as_ref().ok_or_else(|| {
                    DebugDomainError::validation("RunMockup requires a file_path on the request")
                })?;
                let (frames, out_dir) = self.run_mockup_with_dir(
                    file_path,
                    request.frame_index,
                    request.output_dir.as_ref(),
                    request.contact_sheet,
                )?;
                let mut resp = DebugResponseVO::ok(request.operation);
                resp.debug_dir = Some(FilePath::new(out_dir.to_string_lossy().into_owned()));
                resp.rendered_frames = Some(frames);
                Ok(resp)
            }
            DebugOperationVO::RunMockupFromScene => {
                let scene = request.scene.as_ref().ok_or_else(|| {
                    DebugDomainError::validation(
                        "RunMockupFromScene requires a scene on the request",
                    )
                })?;
                let (frames, out_dir) = self.run_mockup_from_scene_with_dir(
                    scene,
                    request.frame_index,
                    request.output_dir.as_ref(),
                )?;
                let mut resp = DebugResponseVO::ok(request.operation);
                resp.debug_dir = Some(FilePath::new(out_dir.to_string_lossy().into_owned()));
                resp.rendered_frames = Some(frames);
                Ok(resp)
            }
            DebugOperationVO::RunCursor => {
                let file_path = request.file_path.as_ref().ok_or_else(|| {
                    DebugDomainError::validation("RunCursor requires a file_path on the request")
                })?;
                let (exit_code, out_dir) = self.run_cursor_with_dir(
                    file_path,
                    request.frame_index,
                    request.output_dir.as_ref(),
                )?;
                let mut resp = DebugResponseVO::ok(request.operation);
                resp.debug_dir = Some(FilePath::new(out_dir.to_string_lossy().into_owned()));
                resp.exit_code = exit_code;
                Ok(resp)
            }
            DebugOperationVO::RunCursorFromScene => {
                let scene = request.scene.as_ref().ok_or_else(|| {
                    DebugDomainError::validation(
                        "RunCursorFromScene requires a scene on the request",
                    )
                })?;
                let out_dir = self.run_cursor_from_scene_with_dir(
                    scene,
                    request.frame_index,
                    request.output_dir.as_ref(),
                )?;
                let mut resp = DebugResponseVO::ok(request.operation);
                resp.debug_dir = Some(FilePath::new(out_dir.to_string_lossy().into_owned()));
                Ok(resp)
            }
            DebugOperationVO::RunInspect => {
                let file_path = request.file_path.as_ref().ok_or_else(|| {
                    DebugDomainError::validation("RunInspect requires a file_path on the request")
                })?;
                let report = self.run_inspect(file_path, request.as_json)?;
                let mut resp = DebugResponseVO::ok(request.operation);
                resp.inspect_report = Some(report);
                Ok(resp)
            }
        }
    }
}

impl IDebugInspectionProtocol for DebugAggregateImpl {
    fn compose_debug_frame(
        &self,
        request: &DebugFrameRequestVO,
    ) -> Result<FilePath, DebugDomainError> {
        self.debug_inspection.compose_debug_frame(request)
    }

    fn compose_cursor_frame(
        &self,
        request: &DebugCursorFrameRequestVO,
    ) -> Result<FilePath, DebugDomainError> {
        self.debug_inspection.compose_cursor_frame(request)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl DebugAggregateImpl {
    fn run_mockup_with_dir(
        &self,
        file_path: &PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
        contact_sheet: bool,
    ) -> Result<(Vec<(usize, RgbaImage)>, PathBuf), DebugDomainError> {
        let psd_path = PathBuf::from(&file_path.value);
        let stem = psd_stem(&psd_path);
        let out_dir = resolve_debug_dir(
            &format!("mockup-{stem}"),
            output_dir.map(|p| p.value.as_str()),
        )?;
        let assets = self.build_assets(&psd_path, &out_dir, file_path, true)?;
        let target_indices = target_frame_indices(frame_index, assets.total_frames)?;
        let rendered_frames = self.render_mockup_frames(&assets, &target_indices, &out_dir)?;

        if contact_sheet && !rendered_frames.is_empty() {
            let sheet = render_debug_contact_sheet(&rendered_frames, (216, 384), 34);
            let sheet_path = out_dir.join("contact-sheet.png");
            sheet.save(&sheet_path)?;
            tracing::info!(path = %sheet_path.display(), "Generated contact sheet");
        }
        Ok((rendered_frames, out_dir))
    }

    fn run_mockup_from_scene_with_dir(
        &self,
        scene: &CompositedSceneVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
    ) -> Result<(Vec<(usize, RgbaImage)>, PathBuf), DebugDomainError> {
        let stem = psd_stem(&scene.source_path);
        let out_dir = resolve_debug_dir(
            &format!("mockup-scene-{stem}"),
            output_dir.map(|p| p.value.as_str()),
        )?;
        let assets = self.assets_from_scene(scene)?;
        let target_indices = target_frame_indices(frame_index, assets.total_frames)?;
        let frames = self.render_mockup_frames(&assets, &target_indices, &out_dir)?;
        Ok((frames, out_dir))
    }

    fn run_cursor_with_dir(
        &self,
        file_path: &PsdFilePathVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
    ) -> Result<(i32, PathBuf), DebugDomainError> {
        let psd_path = PathBuf::from(&file_path.value);
        let stem = psd_stem(&psd_path);
        let out_dir = resolve_debug_dir(
            &format!("cursor-{stem}"),
            output_dir.map(|p| p.value.as_str()),
        )?;
        let assets = self.build_assets(&psd_path, &out_dir, file_path, false)?;
        let target_indices = target_frame_indices(frame_index, assets.total_frames)?;
        self.render_cursor_frames(&assets, &target_indices, &out_dir)?;
        Ok((0, out_dir))
    }

    fn run_cursor_from_scene_with_dir(
        &self,
        scene: &CompositedSceneVO,
        frame_index: Option<usize>,
        output_dir: Option<&FilePath>,
    ) -> Result<PathBuf, DebugDomainError> {
        let stem = psd_stem(&scene.source_path);
        let out_dir = resolve_debug_dir(
            &format!("cursor-scene-{stem}"),
            output_dir.map(|p| p.value.as_str()),
        )?;
        let mut assets = self.assets_from_scene(scene)?;
        assets.base_layers = None;
        let target_indices = target_frame_indices(frame_index, assets.total_frames)?;
        self.render_cursor_frames(&assets, &target_indices, &out_dir)?;
        Ok(out_dir)
    }

    fn stage_manifest_pair(
        &self,
        file_path: &PsdFilePathVO,
        psd_path: &Path,
        out_dir: &Path,
    ) -> Result<(Value, Value), DebugDomainError> {
        let scripting_path = out_dir.join("scripting.json");
        let animator_path = out_dir.join("animator.json");

        let scripting_req = ScriptingRequestVO {
            operation: ScriptingOperationVO::Orchestrate,
            psd_path: Some(file_path.clone()),
            output_path: Some(ManifestPathVO::new(
                scripting_path.to_string_lossy().into_owned(),
            )),
            ..ScriptingRequestVO::default()
        };
        self.scripting
            .execute(scripting_req)
            .map_err(|err| DebugDomainError::UpstreamStage(err.to_string()))?;

        let animator_req =
            AnimatorRequestVO::orchestrate(FilePath::new(scripting_path.to_string_lossy()))
                .with_output_path(FilePath::new(animator_path.to_string_lossy()))
                .with_psd_path(FilePath::new(psd_path.to_string_lossy()));
        self.animator
            .execute(animator_req)
            .map_err(|err| DebugDomainError::UpstreamStage(err.to_string()))?;

        read_manifest_pair(&scripting_path, &animator_path)
    }

    fn safe_zone_screen_transform(
        &self,
        layer_images: &LayerImageMap,
        manifest_layers: &[Value],
        doc_rect: (u32, u32, u32, u32),
    ) -> ScreenSpaceTransform {
        let inset = DOCUMENT_SAFE_INSET_PX as f32;
        let doc_safe = (
            doc_rect.0 as f32 + inset,
            doc_rect.1 as f32 + inset,
            doc_rect.2 as f32 - inset,
            doc_rect.3 as f32 - inset,
        );
        let document_viewport = (
            doc_rect.0 as f32,
            doc_rect.1 as f32,
            doc_rect.2 as f32,
            doc_rect.3 as f32,
        );
        self.design_mockup.adaptive_safe_zone_transform(
            DEBUG_OUTPUT_SIZE,
            doc_rect,
            layer_images,
            manifest_layers,
            doc_safe,
            document_viewport,
        )
    }

    fn build_assets(
        &self,
        psd_path: &Path,
        out_dir: &Path,
        file_path: &PsdFilePathVO,
        map_base_layers: bool,
    ) -> Result<DebugAssetBundle, DebugDomainError> {
        let tex_dir = out_dir.join("textures");
        fs::create_dir_all(&tex_dir)?;

        let (scripting_data, animator_data) =
            self.stage_manifest_pair(file_path, psd_path, out_dir)?;
        let manifest_layers = manifest_layers_from_data(&scripting_data);
        let layer_images = load_layer_image_map(psd_path)?;
        let (scene_size, scene_origin) = infer_scene_bounds(&layer_images)?;
        let doc_rect = document_viewport_rect(DEBUG_OUTPUT_SIZE);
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
        let screen_transform =
            self.safe_zone_screen_transform(&layer_images, &manifest_layers, doc_rect);
        let base_layers = if map_base_layers {
            Some(self.design_mockup.map_layers(
                &layer_images,
                &manifest_layers,
                scene_size,
                &tex_dir,
                scene_origin,
            ))
        } else {
            None
        };

        Ok(DebugAssetBundle {
            psd_path: psd_path.to_path_buf(),
            layer_images,
            scene_size,
            scene_origin,
            document_rect: doc_rect,
            mapping,
            screen_transform,
            manifest_layers,
            animator_layers: animator_layers_from_data(&animator_data),
            tex_dir,
            total_frames: manifest_usize(&animator_data, "total_frames")?,
            fps: manifest_f32(&animator_data, "fps"),
            base_layers,
        })
    }

    fn assets_from_scene(
        &self,
        scene: &CompositedSceneVO,
    ) -> Result<DebugAssetBundle, DebugDomainError> {
        let (scripting_data, animator_data) = read_manifest_pair(
            &scene.scripting_manifest_path,
            &scene.animator_manifest_path,
        )?;
        let manifest_layers = manifest_layers_from_data(&scripting_data);
        let doc_rect = document_viewport_rect(DEBUG_OUTPUT_SIZE);
        let base_layers = if scene.design_mockup_layers.is_empty() {
            None
        } else {
            Some(scene.design_mockup_layers.clone())
        };
        Ok(DebugAssetBundle {
            psd_path: scene.source_path.clone(),
            layer_images: scene.layer_images.clone(),
            scene_size: scene.canvas_size,
            scene_origin: scene.scene_origin,
            document_rect: doc_rect,
            mapping: scene.mapping.clone(),
            screen_transform: scene.screen_transform,
            manifest_layers,
            animator_layers: animator_layers_from_data(&animator_data),
            tex_dir: scene.scene_tex_dir.clone(),
            total_frames: manifest_usize(&animator_data, "total_frames")?,
            fps: manifest_f32(&animator_data, "fps"),
            base_layers,
        })
    }

    fn render_mockup_frames(
        &self,
        assets: &DebugAssetBundle,
        target_indices: &[usize],
        out_dir: &Path,
    ) -> Result<Vec<(usize, RgbaImage)>, DebugDomainError> {
        let timeline = CameraTimeline::from_manifest_layers(&assets.manifest_layers);
        let target_center = (
            (assets.document_rect.0 + assets.document_rect.2) as f32 / 2.0,
            (assets.document_rect.1 + assets.document_rect.3) as f32 / 2.0,
        );
        let framing = CameraFramingConfig {
            scene_size: assets.scene_size,
            scene_origin: assets.scene_origin,
            scene_scale: assets.mapping.scene_fit_scale,
            camera_distance: DEFAULT_CAMERA_DISTANCE,
            target_center,
            output_size: DEBUG_OUTPUT_SIZE,
            focal_length: DEFAULT_FOCAL_LENGTH,
        };

        let mut rendered_frames = Vec::with_capacity(target_indices.len());
        for &idx in target_indices {
            let cam = compute_frame_camera_state(
                &assets.manifest_layers,
                &assets.layer_images,
                &assets.animator_layers,
                idx,
                &framing,
                silk_ease_f32,
                Some(&timeline),
            );
            let mockup_layers =
                self.design_mockup
                    .generate_design_mockup(&DesignMockupFrameRequest {
                        base_layers: assets.base_layers.clone().unwrap_or_default(),
                        layer_images: assets.layer_images.clone(),
                        manifest_layers: assets.manifest_layers.clone(),
                        animator_layers: assets.animator_layers.clone(),
                        frame_index: idx as u32,
                        canvas_size: assets.scene_size,
                        texture_dir: assets.tex_dir.clone(),
                        scene_origin: assets.scene_origin,
                        screen_transform: assets.screen_transform,
                        camera_state: cam,
                        output_size: DEBUG_OUTPUT_SIZE,
                        mapping: assets.mapping.clone(),
                    })?;
            let mut frame_planes = HashMap::new();
            for layer in &mockup_layers {
                if layer.visible {
                    frame_planes.insert(layer.layer_id.clone(), layer.clone());
                }
            }
            let sprite = self.interaction_ui.generate_interaction_ui(
                &InteractionFrameContext {
                    output_size: DEBUG_OUTPUT_SIZE,
                    scene_size: assets.scene_size,
                    scene_origin: assets.scene_origin,
                    document_rect: assets.document_rect,
                    texture_dir: assets.tex_dir.clone(),
                    layer_images: assets.layer_images.clone(),
                    manifest_layers: assets.manifest_layers.clone(),
                    animator_layers: assets.animator_layers.clone(),
                    screen_transform: Some(assets.screen_transform),
                    canvas_mapping: Some(assets.mapping.clone()),
                    camera_state: Some(cam),
                    frame_planes: Some(frame_planes),
                },
                idx,
            )?;
            let interaction_layers = build_interaction_scene_layers(&cam, &sprite, &assets.mapping);
            let mut all_layers = mockup_layers;
            all_layers.extend(interaction_layers);

            let frame_out = out_dir.join(format!("frame-{idx:04}.png"));
            self.debug_inspection
                .compose_debug_frame(&DebugFrameRequestVO {
                    camera: cam,
                    output_path: FilePath::new(frame_out.to_string_lossy().into_owned()),
                    layers: all_layers,
                    frame_index: idx,
                    fps: assets.fps,
                    output_size: DEBUG_OUTPUT_SIZE,
                })?;
            let rendered_img = image::open(&frame_out)?.to_rgba8();
            rendered_frames.push((idx, rendered_img));
            tracing::info!(frame = idx, path = %frame_out.display(), "Rendered mockup debug frame");
        }
        Ok(rendered_frames)
    }

    fn render_cursor_frames(
        &self,
        assets: &DebugAssetBundle,
        target_indices: &[usize],
        out_dir: &Path,
    ) -> Result<(), DebugDomainError> {
        let context = InteractionFrameContext {
            output_size: DEBUG_OUTPUT_SIZE,
            scene_size: assets.scene_size,
            scene_origin: assets.scene_origin,
            document_rect: assets.document_rect,
            texture_dir: assets.tex_dir.clone(),
            layer_images: assets.layer_images.clone(),
            manifest_layers: assets.manifest_layers.clone(),
            animator_layers: assets.animator_layers.clone(),
            screen_transform: Some(assets.screen_transform),
            canvas_mapping: Some(assets.mapping.clone()),
            camera_state: None,
            frame_planes: None,
        };
        for &idx in target_indices {
            let sprite = self.interaction_ui.generate_interaction_ui(&context, idx)?;
            let frame_out = out_dir.join(format!("cursor-frame-{idx:04}.png"));
            let mut canvas = RgbaImage::new(DEBUG_OUTPUT_SIZE.0, DEBUG_OUTPUT_SIZE.1);
            if let Some(cursor_img) = &sprite.cursor_image {
                let cx = sprite.cursor_position.0.round() as i64;
                let cy = sprite.cursor_position.1.round() as i64;
                imageops::overlay(&mut canvas, cursor_img, cx, cy);
            }
            if let Some(brush_img) = &sprite.brush_image {
                let half = i64::from(brush_img.width() / 2);
                let bx = sprite.brush_position.0.round() as i64 - half;
                let by = sprite.brush_position.1.round() as i64 - half;
                imageops::overlay(&mut canvas, brush_img, bx, by);
            }
            canvas.save(&frame_out)?;
            tracing::info!(frame = idx, path = %frame_out.display(), "Rendered cursor debug frame");
        }
        Ok(())
    }
}

fn silk_ease_f32(u: f32) -> f32 {
    silk_ease(f64::from(u)) as f32
}

fn psd_stem(path: &Path) -> String {
    path.file_stem()
        .and_then(|s| s.to_str())
        .filter(|s| !s.is_empty())
        .unwrap_or("psd")
        .to_owned()
}

fn load_layer_image_map(psd_path: &Path) -> Result<LayerImageMap, DebugDomainError> {
    let records = load_psd_root_layers(psd_path, None)?;
    Ok(records
        .into_iter()
        .map(|(id, (bbox, record))| (id, (bbox, std::sync::Arc::new(record.image))))
        .collect())
}

fn document_viewport_rect(output_size: (u32, u32)) -> (u32, u32, u32, u32) {
    let vp = chrome_layout(output_size).document_viewport;
    (
        vp.0.round().max(0.0) as u32,
        vp.1.round().max(0.0) as u32,
        vp.2.round().max(0.0) as u32,
        vp.3.round().max(0.0) as u32,
    )
}

fn resolve_debug_dir(subdir: &str, explicit: Option<&str>) -> Result<PathBuf, DebugDomainError> {
    if let Some(raw) = explicit {
        let path = PathBuf::from(raw);
        fs::create_dir_all(&path)?;
        return Ok(path);
    }
    if subdir.is_empty()
        || subdir == "."
        || subdir == ".."
        || subdir.contains('/')
        || subdir.contains('\\')
    {
        return Err(DebugDomainError::validation(
            "debug subdir name must be a single non-empty path segment",
        ));
    }
    let out = XDGPaths::cache_dir().join("debug").join(subdir);
    if out.exists() {
        let _ = fs::remove_dir_all(&out);
    }
    fs::create_dir_all(&out)?;
    Ok(out)
}

fn read_manifest_pair(
    scripting_path: &Path,
    animator_path: &Path,
) -> Result<(Value, Value), DebugDomainError> {
    let scripting_raw = fs::read_to_string(scripting_path)?;
    let animator_raw = fs::read_to_string(animator_path)?;
    Ok((
        serde_json::from_str(&scripting_raw)?,
        serde_json::from_str(&animator_raw)?,
    ))
}

fn target_frame_indices(
    frame_index: Option<usize>,
    total_frames: usize,
) -> Result<Vec<usize>, DebugDomainError> {
    if total_frames == 0 {
        return Err(DebugDomainError::validation(
            "Animator manifest declares zero frames",
        ));
    }
    if let Some(idx) = frame_index {
        if idx >= total_frames {
            return Err(DebugDomainError::validation(format!(
                "Frame index {idx} out of range [0, {}]",
                total_frames - 1
            )));
        }
        return Ok(vec![idx]);
    }
    let mut indices = Vec::with_capacity(5);
    for candidate in [
        0,
        total_frames / 4,
        total_frames / 2,
        (3 * total_frames) / 4,
        total_frames - 1,
    ] {
        if !indices.contains(&candidate) {
            indices.push(candidate);
        }
    }
    Ok(indices)
}

fn manifest_layers_from_data(scripting_data: &Value) -> Vec<Value> {
    scripting_data
        .get("layers")
        .and_then(Value::as_array)
        .cloned()
        .unwrap_or_default()
}

fn animator_layers_from_data(animator_data: &Value) -> HashMap<String, Value> {
    animator_data
        .get("layers")
        .and_then(Value::as_object)
        .map(|obj| obj.iter().map(|(k, v)| (k.clone(), v.clone())).collect())
        .unwrap_or_default()
}

fn manifest_usize(data: &Value, key: &str) -> Result<usize, DebugDomainError> {
    let val = data.get(key);
    if let Some(n) = val.and_then(Value::as_u64) {
        return Ok(n as usize);
    }
    if let Some(f) = val.and_then(Value::as_f64)
        && f >= 0.0
    {
        return Ok(f as usize);
    }
    if let Some(s) = val.and_then(Value::as_str)
        && let Ok(parsed) = s.trim().parse::<usize>()
    {
        return Ok(parsed);
    }
    Err(DebugDomainError::validation(format!(
        "Manifest field '{key}' is missing or not a non-negative integer"
    )))
}

fn manifest_f32(data: &Value, key: &str) -> f32 {
    let val = data.get(key);
    if let Some(f) = val.and_then(Value::as_f64) {
        return f as f32;
    }
    if let Some(s) = val.and_then(Value::as_str)
        && let Ok(parsed) = s.trim().parse::<f32>()
    {
        return parsed;
    }
    DEFAULT_FPS as f32
}

fn build_interaction_scene_layers(
    cam: &CameraState,
    sprite: &InteractionSpriteVO,
    mapping: &CanvasMapping,
) -> Vec<SceneLayer> {
    let mut layers = Vec::new();
    let scale = mapping.output_plane_world_scale(Some(cam), INTERACTION_PLANE_Z);

    let entries = [
        (
            &sprite.cursor_image,
            sprite.cursor_position,
            "interaction-cursor",
            "Cursor Sprite",
        ),
        (
            &sprite.brush_image,
            sprite.brush_position,
            "interaction-brush",
            "Brush Ring Sprite",
        ),
    ];
    for (maybe_img, position, id, name) in entries {
        let Some(img) = maybe_img else {
            continue;
        };
        let world_pos =
            world_anchor_for_output_point(DEBUG_OUTPUT_SIZE, position, cam, INTERACTION_PLANE_Z);
        if let Ok(mut layer) = SceneLayer::new(id, name, SceneLayerKind::Cursor, "") {
            layer.image_data = Some(img.clone());
            layer.transform = SceneTransform::new(
                world_pos,
                Default::default(),
                Scale3::new(scale, scale, 1.0),
            );
            layer.visible = true;
            layers.push(layer);
        }
    }

    layers
}
