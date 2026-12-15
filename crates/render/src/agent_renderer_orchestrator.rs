//! Dependency-aware agent driving rasterization and encoding for one video.
//!
//! Mirrors `modules/renderer/src/agent_renderer_orchestrator.py`.
//! Owns only the aggregate surface (AES402 single `execute` entry point) and
//! injects 5 protocol subsystems (AES405-11): `IRendererProtocol`,
//! `IRenderContextProtocol`, `ISurfaceManagerProtocol`,
//! `IFrameRasterizerProtocol`, and `IVideoEncoderProtocol`.

use std::sync::Arc;

use crate::contract_renderer_aggregate::RendererAggregate;
use crate::contract_renderer_protocol::{
    IFrameRasterizerProtocol, IRenderContextProtocol, IRendererProtocol, ISurfaceManagerProtocol,
    IVideoEncoderProtocol,
};
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{RendererOperationVO, RendererRequestVO, RendererResponseVO};

// ─── Block 1: Module Declaration ───

/// Orchestrator over the Render feature aggregate.
pub struct RendererOrchestrator {
    capability: Arc<dyn IRendererProtocol>,
    render_context: Arc<dyn IRenderContextProtocol>,
    surface_manager: Arc<dyn ISurfaceManagerProtocol>,
    frame_rasterizer: Arc<dyn IFrameRasterizerProtocol>,
    video_encoder: Arc<dyn IVideoEncoderProtocol>,
}

// ─── Block 2: Module Contract ───

impl RendererAggregate for RendererOrchestrator {
    fn execute(&self, request: RendererRequestVO) -> Result<RendererResponseVO, RendererError> {
        match request.operation {
            RendererOperationVO::RenderVideo => {
                let output_path = request.output_path.ok_or_else(|| {
                    RendererError::Validation(
                        "RenderVideo requires output_path on the request".to_owned(),
                    )
                })?;
                let result = if let Some(mut stream) = request.frame_stream {
                    self.capability.render_video(
                        &mut *stream,
                        request.total_frames,
                        request.fps,
                        &output_path,
                        request.config.as_ref(),
                        request.progress_callback,
                    )?
                } else {
                    let frames = request.frames.ok_or_else(|| {
                        RendererError::Validation(
                            "RenderVideo requires frames on the request".to_owned(),
                        )
                    })?;
                    let total_frames = if request.total_frames == 0 && !frames.is_empty() {
                        frames.len()
                    } else {
                        request.total_frames
                    };
                    let mut iter = frames.into_iter();
                    self.capability.render_video(
                        &mut iter,
                        total_frames,
                        request.fps,
                        &output_path,
                        request.config.as_ref(),
                        request.progress_callback,
                    )?
                };
                Ok(RendererResponseVO {
                    operation: RendererOperationVO::RenderVideo,
                    result: Some(result),
                    active: self.capability.active(),
                })
            }
            RendererOperationVO::SetProgressCallback => {
                if let Some(cb) = request.progress_callback {
                    self.capability.set_progress_callback(cb);
                }
                Ok(RendererResponseVO {
                    operation: RendererOperationVO::SetProgressCallback,
                    result: None,
                    active: self.capability.active(),
                })
            }
            RendererOperationVO::Cancel => {
                self.capability.cancel();
                Ok(RendererResponseVO {
                    operation: RendererOperationVO::Cancel,
                    result: None,
                    active: self.capability.active(),
                })
            }
            RendererOperationVO::GetActive => Ok(RendererResponseVO {
                operation: RendererOperationVO::GetActive,
                result: None,
                active: self.capability.active(),
            }),
        }
    }
}

// ─── Block 3: Module Helpers ───

impl RendererOrchestrator {
    /// Construct a `RendererOrchestrator` with all 5 injected protocol subsystems.
    #[must_use]
    pub fn new(
        capability: Arc<dyn IRendererProtocol>,
        render_context: Arc<dyn IRenderContextProtocol>,
        surface_manager: Arc<dyn ISurfaceManagerProtocol>,
        frame_rasterizer: Arc<dyn IFrameRasterizerProtocol>,
        video_encoder: Arc<dyn IVideoEncoderProtocol>,
    ) -> Self {
        Self {
            capability,
            render_context,
            surface_manager,
            frame_rasterizer,
            video_encoder,
        }
    }

    /// Return the injected render-context protocol.
    #[must_use]
    pub fn render_context(&self) -> &Arc<dyn IRenderContextProtocol> {
        &self.render_context
    }

    /// Return the injected surface-manager protocol.
    #[must_use]
    pub fn surface_manager(&self) -> &Arc<dyn ISurfaceManagerProtocol> {
        &self.surface_manager
    }

    /// Return the injected frame-rasterizer protocol.
    #[must_use]
    pub fn frame_rasterizer(&self) -> &Arc<dyn IFrameRasterizerProtocol> {
        &self.frame_rasterizer
    }

    /// Return the injected video-encoder protocol.
    #[must_use]
    pub fn video_encoder(&self) -> &Arc<dyn IVideoEncoderProtocol> {
        &self.video_encoder
    }
}
