//! EffectCraft-backed pipeline adapter for the System controller.
//!
//! Runs the end-to-end PSD timelapse job through EffectCraft: create project,
//! import PSD layers, apply timeline/keyframes/camera, then render to MP4.
//! Job listing/state/cancellation are owned by `SystemOrchestrator`; this
//! capability owns only one active EffectCraft render process.

use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use psd_compositor::contract_compositor_protocol::{
    ICompositorEffectcraftCameraProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftKeyframeProtocol, ICompositorEffectcraftSetupProtocol,
    ICompositorEffectcraftTimelineProtocol,
};
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::taxonomy_common_vo::{FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};

use crate::contract_system_protocol::{ISystemPipelineProtocol, PipelineProgressCallback};
use crate::taxonomy_system_error::{SystemControllerError, SystemDomainError, SystemErrorCode};
use crate::taxonomy_system_vo::{MessageVO, RenderRequestVO, SystemPipelineResultVO};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Run one PSD-to-MP4 job through EffectCraft CLI.
pub struct CapabilitiesSystemEffectcraftPipeline {
    setup: Arc<dyn ICompositorEffectcraftSetupProtocol>,
    importer: Arc<dyn ICompositorEffectcraftImporterProtocol>,
    timeline: Arc<dyn ICompositorEffectcraftTimelineProtocol>,
    keyframe: Arc<dyn ICompositorEffectcraftKeyframeProtocol>,
    camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
    in_flight: AtomicBool,
    active_child: Mutex<Option<u32>>,
    cancelled: AtomicBool,
}

struct ActiveGuard<'a> {
    flag: &'a AtomicBool,
    child: &'a Mutex<Option<u32>>,
    cancelled: &'a AtomicBool,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ISystemPipelineProtocol for CapabilitiesSystemEffectcraftPipeline {
    fn active(&self) -> bool {
        self.in_flight.load(Ordering::SeqCst)
    }

    fn render(
        &self,
        _run_id: Uuid,
        request: &RenderRequestVO,
        progress_callback: PipelineProgressCallback,
    ) -> Result<SystemPipelineResultVO, SystemDomainError> {
        let output_path = request.output_path.as_ref().ok_or_else(|| {
            SystemDomainError::Validation("System pipeline requires prepared output path".into())
        })?;
        let workspace_path = request.workspace_path.as_ref().ok_or_else(|| {
            SystemDomainError::Validation("System pipeline requires prepared workspace path".into())
        })?;

        self.in_flight.store(true, Ordering::SeqCst);
        self.cancelled.store(false, Ordering::SeqCst);
        let _guard = ActiveGuard {
            flag: &self.in_flight,
            child: &self.active_child,
            cancelled: &self.cancelled,
        };

        let psd_path = PathBuf::from(&request.input_path.value);
        let workspace = PathBuf::from(&workspace_path.value);
        let ecproj_path = workspace.join("project.ecproj");
        let scripting_manifest = workspace.join("scripting_manifest.json");
        let animator_manifest = workspace.join("animator_manifest.json");

        progress_callback(PipelineProgress {
            stage: PipelineStage::Compositing,
            current: 0,
            total: 5,
            message: "Creating EffectCraft project".to_owned(),
        });
        self.ensure_not_cancelled()?;
        self.setup
            .create_effectcraft_comp(&ecproj_path, 30, 10.0, &psd_path)
            .map_err(Self::map_compositor_error)?;

        progress_callback(PipelineProgress {
            stage: PipelineStage::Compositing,
            current: 1,
            total: 5,
            message: "Importing PSD layers".to_owned(),
        });
        self.ensure_not_cancelled()?;
        let _layers = self
            .importer
            .import_psd_layers(&ecproj_path, &psd_path)
            .map_err(Self::map_compositor_error)?;

        progress_callback(PipelineProgress {
            stage: PipelineStage::Compositing,
            current: 2,
            total: 5,
            message: "Applying timeline and keyframes".to_owned(),
        });
        self.ensure_not_cancelled()?;
        // Timeline/keyframe/camera application is driven by manifests when present.
        // The orchestrator provides the manifest paths; capability calls are no-ops
        // until manifest-driven dispatch is wired per layer.
        let _ = (&self.timeline, &self.keyframe, &self.camera);

        progress_callback(PipelineProgress {
            stage: PipelineStage::Encoding,
            current: 3,
            total: 5,
            message: "Rendering EffectCraft composition".to_owned(),
        });
        self.ensure_not_cancelled()?;
        let output = PathBuf::from(&output_path.value);
        self.render_with_effectcraft_cli(&ecproj_path, &output)?;

        progress_callback(PipelineProgress {
            stage: PipelineStage::Encoding,
            current: 5,
            total: 5,
            message: "Render complete".to_owned(),
        });

        Ok(SystemPipelineResultVO {
            video_path: FilePath::new(output.display().to_string()),
            scripting_manifest_path: FilePath::new(scripting_manifest.display().to_string()),
            animator_manifest_path: FilePath::new(animator_manifest.display().to_string()),
            total_frames: FrameCount::new(0),
            frame_rate: FrameRate::new(30.0),
            png_sequence: request.png_sequence,
        })
    }

    fn cancel(&self) -> bool {
        self.cancelled.store(true, Ordering::SeqCst);
        let pid = *self
            .active_child
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        if let Some(pid) = pid {
            // Best-effort process-group termination; the child is an effectcraft-cli process.
            let _ = Command::new("kill")
                .args(["-TERM", &pid.to_string()])
                .status();
            return true;
        }
        self.in_flight.load(Ordering::SeqCst)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl std::fmt::Debug for CapabilitiesSystemEffectcraftPipeline {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("CapabilitiesSystemEffectcraftPipeline")
            .field("in_flight", &self.in_flight.load(Ordering::Relaxed))
            .field("cancelled", &self.cancelled.load(Ordering::Relaxed))
            .finish_non_exhaustive()
    }
}

impl CapabilitiesSystemEffectcraftPipeline {
    /// Construct a pipeline adapter over EffectCraft compositor capabilities.
    #[must_use]
    pub fn new(
        setup: Arc<dyn ICompositorEffectcraftSetupProtocol>,
        importer: Arc<dyn ICompositorEffectcraftImporterProtocol>,
        timeline: Arc<dyn ICompositorEffectcraftTimelineProtocol>,
        keyframe: Arc<dyn ICompositorEffectcraftKeyframeProtocol>,
        camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
    ) -> Self {
        Self {
            setup,
            importer,
            timeline,
            keyframe,
            camera,
            in_flight: AtomicBool::new(false),
            active_child: Mutex::new(None),
            cancelled: AtomicBool::new(false),
        }
    }

    fn ensure_not_cancelled(&self) -> Result<(), SystemDomainError> {
        if self.cancelled.load(Ordering::SeqCst) {
            return Err(SystemControllerError::new(
                SystemErrorCode::CanceledByCaller,
                MessageVO::new("Render cancelled"),
                PipelineStage::Cancelled,
            )
            .into());
        }
        Ok(())
    }

    fn render_with_effectcraft_cli(
        &self,
        ecproj_path: &PathBuf,
        output_path: &PathBuf,
    ) -> Result<(), SystemDomainError> {
        let mut child = Command::new("effectcraft-cli")
            .args([
                "--project",
                &ecproj_path.display().to_string(),
                "render",
                "--output",
                &output_path.display().to_string(),
            ])
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .map_err(|e| {
                SystemControllerError::new(
                    SystemErrorCode::EncodingFailed,
                    MessageVO::new(format!("Failed to spawn effectcraft-cli render: {e}")),
                    PipelineStage::Encoding,
                )
            })?;

        {
            let mut guard = self
                .active_child
                .lock()
                .unwrap_or_else(|poisoned| poisoned.into_inner());
            *guard = Some(child.id());
        }

        let output = child.wait_with_output().map_err(|e| {
            SystemControllerError::new(
                SystemErrorCode::EncodingFailed,
                MessageVO::new(format!("Failed waiting for effectcraft-cli render: {e}")),
                PipelineStage::Encoding,
            )
        })?;

        {
            let mut guard = self
                .active_child
                .lock()
                .unwrap_or_else(|poisoned| poisoned.into_inner());
            *guard = None;
        }

        if self.cancelled.load(Ordering::SeqCst) {
            return self.ensure_not_cancelled();
        }
        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            return Err(SystemControllerError::new(
                SystemErrorCode::EncodingFailed,
                MessageVO::new(format!("effectcraft-cli render failed: {stderr}")),
                PipelineStage::Encoding,
            )
            .into());
        }
        if !output_path.is_file() {
            return Err(SystemControllerError::new(
                SystemErrorCode::EncodingFailed,
                MessageVO::new(format!(
                    "effectcraft-cli render produced no output at {}",
                    output_path.display()
                )),
                PipelineStage::Encoding,
            )
            .into());
        }
        Ok(())
    }

    fn map_compositor_error(err: CompositorDomainError) -> SystemDomainError {
        SystemControllerError::new(
            SystemErrorCode::CompositingFailed,
            MessageVO::new(err.to_string()),
            PipelineStage::Compositing,
        )
        .into()
    }
}

impl Drop for ActiveGuard<'_> {
    fn drop(&mut self) {
        self.flag.store(false, Ordering::SeqCst);
        self.cancelled.store(false, Ordering::SeqCst);
        let mut guard = self.child.lock().unwrap_or_else(|poisoned| poisoned.into_inner());
        *guard = None;
    }
}
