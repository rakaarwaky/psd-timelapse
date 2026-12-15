//! Adapter from the System controller to the Compositor and Render aggregates.
//!
//! Imports ONLY `contract_*` and `taxonomy_*` items from `psd_compositor` and
//! `psd_render` (canonical capability->aggregate pattern, §3 / §7.7).

use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_compositor::taxonomy_compositor_preparation_vo::{
    CompositorRequestVO, ProgressCallback as CompositorProgressCallback,
};
use psd_render::contract_renderer_aggregate::RendererAggregate;
use psd_render::taxonomy_renderer_vo::{
    RendererOperationVO, RendererProgressCallback, RendererRequestVO,
};
use psd_shared::taxonomy_common_vo::{FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage, PsdToMp4Config};

use crate::contract_system_protocol::{ISystemPipelineProtocol, PipelineProgressCallback};
use crate::taxonomy_system_error::{SystemControllerError, SystemDomainError, SystemErrorCode};
use crate::taxonomy_system_vo::{MessageVO, RenderRequestVO, SystemPipelineResultVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────────────

/// Delegate one System run to the Compositor and Render aggregates.
pub struct CapabilitiesSystemPipeline {
    compositor: Arc<dyn CompositorAggregate>,
    renderer: Arc<dyn RendererAggregate>,
    render_config: PsdToMp4Config,
    in_flight: AtomicBool,
}

struct ActiveGuard<'a> {
    flag: &'a AtomicBool,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────────────

impl ISystemPipelineProtocol for CapabilitiesSystemPipeline {
    fn active(&self) -> bool {
        if self.in_flight.load(Ordering::SeqCst) {
            return true;
        }
        let comp_active = self
            .compositor
            .execute(CompositorRequestVO::get_active())
            .map(|r| r.active)
            .unwrap_or(false);
        if comp_active {
            return true;
        }
        self.renderer
            .execute(RendererRequestVO::get_active())
            .map(|r| r.active)
            .unwrap_or(false)
    }

    fn render(
        &self,
        _run_id: Uuid,
        request: &RenderRequestVO,
        progress_callback: PipelineProgressCallback,
    ) -> Result<SystemPipelineResultVO, SystemDomainError> {
        let Some(output_path) = &request.output_path else {
            return Err(SystemDomainError::Validation(
                "System pipeline requires prepared output path".into(),
            ));
        };
        let Some(workspace_path) = &request.workspace_path else {
            return Err(SystemDomainError::Validation(
                "System pipeline requires prepared workspace path".into(),
            ));
        };

        self.in_flight.store(true, Ordering::SeqCst);
        let _guard = ActiveGuard {
            flag: &self.in_flight,
        };

        let cb_for_comp = Arc::clone(&progress_callback);
        let comp_cb: CompositorProgressCallback =
            Arc::new(move |progress: &PipelineProgress| cb_for_comp(progress.clone()));
        let _ = self
            .compositor
            .execute(CompositorRequestVO::set_progress_callback(comp_cb));

        let mut prep_req = CompositorRequestVO::prepare_scene(
            PathBuf::from(&request.input_path.value),
            PathBuf::from(&workspace_path.value),
        );
        if let Some(bg) = &request.background {
            prep_req = prep_req.with_background(bg.clone());
        }

        let prep_resp = self
            .compositor
            .execute(prep_req)
            .map_err(Self::map_compositor_error)?;
        let Some(scene) = prep_resp.scene else {
            return Err(SystemControllerError::new(
                SystemErrorCode::CompositingFailed,
                MessageVO::new("Compositor PrepareScene returned no scene"),
                PipelineStage::Compositing,
            )
            .into());
        };

        let scripting_manifest_path = scene.scripting_manifest_path.clone();
        let animator_manifest_path = scene.animator_manifest_path.clone();
        let (frame_width, frame_height) = scene.output_size;
        let declared_total_frames = scene.total_frames as usize;
        let fps = scene.fps;

        // Stream frames lazily one by one instead of materializing all SceneFrames in RAM.
        let shared_scene = Arc::new(scene);
        let compositor_for_stream = Arc::clone(&self.compositor);
        let frame_error: Arc<std::sync::Mutex<Option<SystemDomainError>>> =
            Arc::new(std::sync::Mutex::new(None));
        let frame_error_slot = Arc::clone(&frame_error);
        let stream = (0..declared_total_frames).map_while(move |frame_index| {
            match compositor_for_stream.execute(CompositorRequestVO::build_frame(
                Arc::clone(&shared_scene),
                frame_index,
            )) {
                Ok(resp) => resp.frame,
                Err(err) => {
                    if let Ok(mut guard) = frame_error_slot.lock() {
                        *guard = Some(Self::map_compositor_error(err));
                    }
                    None
                }
            }
        });

        let mut render_cfg = self.render_config.clone();
        render_cfg.width = frame_width;
        render_cfg.height = frame_height;
        render_cfg.png_sequence = request.png_sequence;

        let cb_for_render: RendererProgressCallback = progress_callback;
        let render_req = RendererRequestVO {
            operation: RendererOperationVO::RenderVideo,
            frames: None,
            frame_stream: Some(Box::new(stream)),
            total_frames: declared_total_frames,
            fps,
            output_path: Some(PathBuf::from(&output_path.value)),
            config: Some(render_cfg),
            progress_callback: Some(cb_for_render),
        };

        let render_resp = match self.renderer.execute(render_req) {
            Ok(resp) => resp,
            Err(err) => {
                if let Ok(mut guard) = frame_error.lock()
                    && let Some(comp_err) = guard.take()
                {
                    return Err(comp_err);
                }
                return Err(SystemControllerError::new(
                    SystemErrorCode::EncodingFailed,
                    MessageVO::new(err.to_string()),
                    PipelineStage::Encoding,
                )
                .into());
            }
        };
        let Some(render_result) = render_resp.result else {
            return Err(SystemControllerError::new(
                SystemErrorCode::EncodingFailed,
                MessageVO::new("Renderer RenderVideo returned no result"),
                PipelineStage::Encoding,
            )
            .into());
        };

        Ok(SystemPipelineResultVO {
            video_path: FilePath::from(render_result.video_path),
            scripting_manifest_path: FilePath::from(scripting_manifest_path),
            animator_manifest_path: FilePath::from(animator_manifest_path),
            total_frames: FrameCount::new(render_result.total_frames as u64),
            frame_rate: FrameRate::new(f64::from(render_result.fps)),
            png_sequence: request.png_sequence,
        })
    }

    fn cancel(&self) -> bool {
        let _ = self.compositor.execute(CompositorRequestVO::cancel());
        let _ = self.renderer.execute(RendererRequestVO::cancel());
        true
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────────────

impl std::fmt::Debug for CapabilitiesSystemPipeline {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("CapabilitiesSystemPipeline")
            .field("render_config", &self.render_config)
            .field("in_flight", &self.in_flight.load(Ordering::Relaxed))
            .finish()
    }
}

impl CapabilitiesSystemPipeline {
    /// Construct a pipeline adapter over `CompositorAggregate` and `RendererAggregate`.
    #[must_use]
    pub fn new(
        compositor: Arc<dyn CompositorAggregate>,
        renderer: Arc<dyn RendererAggregate>,
        render_config: PsdToMp4Config,
    ) -> Self {
        Self {
            compositor,
            renderer,
            render_config,
            in_flight: AtomicBool::new(false),
        }
    }

    fn map_compositor_error(err: CompositorDomainError) -> SystemDomainError {
        match err {
            CompositorDomainError::RunReservation(res_err) => SystemControllerError::new(
                SystemErrorCode::ActiveJobConflict,
                MessageVO::new(res_err.to_string()),
                PipelineStage::Compositing,
            )
            .into(),
            other => SystemControllerError::new(
                SystemErrorCode::CompositingFailed,
                MessageVO::new(other.to_string()),
                PipelineStage::Compositing,
            )
            .into(),
        }
    }
}

impl Drop for ActiveGuard<'_> {
    fn drop(&mut self) {
        self.flag.store(false, Ordering::SeqCst);
    }
}
