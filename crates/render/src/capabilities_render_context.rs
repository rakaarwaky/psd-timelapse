//! Render context capability for compute backend resolution and lifecycle.
//!
//! Mirrors `modules/renderer/src/capabilities_render_context.py` using
//! `craft-gpu-wgpu` / `craft-gpu-device` and `craft-gpu-null`.

use std::sync::Mutex;

use crate::contract_renderer_protocol::IRenderContextProtocol;
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{
    RenderBackendKind, RenderContextVO, RenderDeviceConfigVO, RenderSessionVO,
};
use crate::utility_gpu_rasterizer::{init_gpu_pipeline, probe_gpu_backend, release_gpu_pipeline};
use crate::utility_gpu_shaders::{
    accum_shader_spec, quad_shader_spec, resolve_shader_spec, validate_shader_spec,
};

// ─── Block 1: Module Declaration ───

/// Resolve and manage the graphics compute context (wgpu GPU or CPU/null fallback).
pub struct CapabilitiesRenderContext {
    device_config: RenderDeviceConfigVO,
    session: Mutex<Option<RenderSessionVO>>,
}

// ─── Block 2: Module Contract ───

impl IRenderContextProtocol for CapabilitiesRenderContext {
    fn probe_backend(&self) -> RenderBackendKind {
        probe_gpu_backend()
    }

    fn acquire_session(
        &self,
        config: RenderDeviceConfigVO,
    ) -> Result<RenderSessionVO, RendererError> {
        if config.width == 0 || config.height == 0 {
            return Err(RendererError::GpuContextBind(
                "Render session dimensions must be positive".to_owned(),
            ));
        }
        {
            let guard = self.session.lock().map_err(|_| {
                RendererError::GpuContextBind("Render context session lock poisoned".to_owned())
            })?;
            if let Some(ref existing) = *guard
                && existing.active
                && existing.context.width == config.width
                && existing.context.height == config.height
            {
                return Ok(existing.clone());
            }
        }

        self.release_session();
        validate_shader_spec(&quad_shader_spec())?;
        validate_shader_spec(&accum_shader_spec())?;
        validate_shader_spec(&resolve_shader_spec())?;

        let backend = init_gpu_pipeline(config.width, config.height).unwrap_or_else(|err| {
            tracing::warn!(
                error = %err,
                default_w = self.device_config.width,
                default_h = self.device_config.height,
                "GPU pipeline probe failed; falling back to CPU backend"
            );
            RenderBackendKind::Cpu
        });

        let session = RenderSessionVO {
            context: RenderContextVO {
                backend,
                width: config.width,
                height: config.height,
            },
            active: true,
        };
        let mut guard = self.session.lock().map_err(|_| {
            RendererError::GpuContextBind("Render context session lock poisoned".to_owned())
        })?;
        *guard = Some(session.clone());
        Ok(session)
    }

    fn release_session(&self) {
        release_gpu_pipeline();
        if let Ok(mut guard) = self.session.lock()
            && let Some(ref mut existing) = *guard
        {
            existing.active = false;
        }
    }
}

// ─── Block 3: Module Helpers ───

impl Default for CapabilitiesRenderContext {
    fn default() -> Self {
        Self::new(RenderDeviceConfigVO::default())
    }
}

impl CapabilitiesRenderContext {
    /// Create a new render context capability with the given default device config.
    #[must_use]
    pub fn new(device_config: RenderDeviceConfigVO) -> Self {
        Self {
            device_config,
            session: Mutex::new(None),
        }
    }
}
