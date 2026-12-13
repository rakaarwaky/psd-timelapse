//! Device and backend acquisition descriptors for the GPU/wgpu rasterizer.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_egl_vo.py` on top of
//! `craft-gpu-device` / `craft-gpu-wgpu` / `craft-gpu-null`.

use serde::{Deserialize, Serialize};

/// User or environment preference for selecting a GPU adapter.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default, Serialize, Deserialize)]
pub enum DevicePreferenceKind {
    /// Automatic selection (hardware GPU if available, else software/null).
    #[default]
    Auto,
    /// Prefer high-performance discrete GPU.
    HighPerformance,
    /// Prefer low-power integrated GPU.
    LowPower,
    /// Force software / `craft-gpu-null` CPU fallback.
    Software,
}

/// Active GPU/null backend descriptor for one render pipeline.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct EglPipelineState {
    /// Human-readable backend name (e.g. `"wgpu"`, `"null"`, `"cpu"`).
    pub backend_name: String,
    /// Human-readable adapter/device name.
    pub device_name: String,
    /// Configured surface size `(width, height)`.
    pub size: (usize, usize),
    /// Whether the pipeline is initialized and ready.
    pub initialized: bool,
    /// Process ID that initialized this pipeline.
    pub bound_pid: u32,
}

impl Default for EglPipelineState {
    fn default() -> Self {
        Self {
            backend_name: "null".to_owned(),
            device_name: "null".to_owned(),
            size: (0, 0),
            initialized: false,
            bound_pid: std::process::id(),
        }
    }
}

impl EglPipelineState {
    /// Construct a new initialized state descriptor.
    #[must_use]
    pub fn initialized(
        backend_name: impl Into<String>,
        device_name: impl Into<String>,
        size: (usize, usize),
    ) -> Self {
        Self {
            backend_name: backend_name.into(),
            device_name: device_name.into(),
            size,
            initialized: true,
            bound_pid: std::process::id(),
        }
    }

    /// Reset to uninitialized state.
    pub fn reset(&mut self) {
        self.initialized = false;
        self.size = (0, 0);
    }
}
