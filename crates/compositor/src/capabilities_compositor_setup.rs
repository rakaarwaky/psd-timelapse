//! EffectCraft composition setup capability.
//!
//! Creates a new EffectCraft project (`.ecproj`) and a vertical 1080×1920
//! composition with the frame rate, total duration, and work area from the
//! manifests.

use std::path::Path;
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::ICompositorEffectcraftSetupProtocol;
use crate::taxonomy_compositor_constant::{COMP_WIDTH_PX, COMP_HEIGHT_PX};
use crate::taxonomy_compositor_error::CompositorDomainError;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that creates an EffectCraft project and composition.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftSetup;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftSetupProtocol for CapabilitiesCompositorEffectcraftSetup {
    fn create_effectcraft_comp(
        &self,
        ecproj_path: &Path,
        fps: u32,
        duration_sec: f64,
        psd_path: &Path,
    ) -> Result<(), CompositorDomainError> {
        let effective_fps = if fps == 0 { 30 } else { fps };
        let comp_name = format!(
            "PSD Timelapse {}",
            psd_path
                .file_stem()
                .and_then(|s| s.to_str())
                .unwrap_or("untitled")
        );

        if let Some(parent) = ecproj_path.parent() {
            std::fs::create_dir_all(parent).map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "Failed to create output directory {}: {e}",
                    parent.display()
                ))
            })?;
        }

        let ecproj = ecproj_path.display().to_string();
        let setup_params = serde_json::json!({
            "name": comp_name,
            "width": COMP_WIDTH_PX,
            "height": COMP_HEIGHT_PX,
            "duration": duration_sec,
            "frameRate": effective_fps,
            "background": [0, 0, 0],
        })
        .to_string();
        let settings_params = serde_json::json!({
            "comp": comp_name,
            "motionBlurSamples": 16,
            "renderer": "advanced3D",
        })
        .to_string();
        let comp_switch_params = serde_json::json!({
            "comp": comp_name,
            "switch": "motionBlur",
            "value": true,
        })
        .to_string();
        let open_params = serde_json::json!({ "comp": comp_name }).to_string();
        let save_params = serde_json::json!({ "path": ecproj }).to_string();

        let status = Command::new("effectcraft-cli")
            .args([
                "--empty",
                "run",
                "file.newProject",
                "{}",
                "comp.new",
                &setup_params,
                "comp.settings",
                &settings_params,
                "comp.setSwitch",
                &comp_switch_params,
                "comp.open",
                &open_params,
                "file.saveAs",
                &save_params,
            ])
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .status()
            .map_err(|e| {
                if e.kind() == std::io::ErrorKind::NotFound {
                    CompositorDomainError::Io(
                        "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH"
                            .to_owned(),
                    )
                } else {
                    CompositorDomainError::Validation(format!(
                        "Failed to spawn effectcraft-cli: {e}"
                    ))
                }
            })?;
        if !status.success() {
            return Err(CompositorDomainError::Validation(format!(
                "effectcraft-cli setup failed with status {status}"
            )));
        }
        if !ecproj_path.is_file() {
            return Err(CompositorDomainError::Validation(format!(
                "effectcraft-cli did not save the project at {}",
                ecproj_path.display()
            )));
        }
        Ok(())
    }

    fn save_project(&self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        let ecproj = ecproj_path.display().to_string();
        let save_params = serde_json::json!({ "path": ecproj }).to_string();

        // The intermediate EffectCraft steps (`import_psd_layers`,
        // `apply_timeline`, …) already persist the `.ecproj` via
        // `--project <ecproj> exec … --save-as <ecproj>`, so the file on
        // disk holds the full composition. This save runs in a fresh
        // `effectcraft-cli` process: without `--project` it loads the
        // default template project and `file.save` clobbers the file with
        // it, dropping every item the pipeline created (the PSD layers).
        // Load the on-disk project first so this save persists the
        // pipeline's work.
        let status = Command::new("effectcraft-cli")
            .args(["--project", &ecproj, "run", "file.save", &save_params])
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .status()
            .map_err(|e| {
                if e.kind() == std::io::ErrorKind::NotFound {
                    CompositorDomainError::Io(
                        "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH"
                            .to_owned(),
                    )
                } else {
                    CompositorDomainError::Validation(format!(
                        "Failed to spawn effectcraft-cli: {e}"
                    ))
                }
            })?;
        if !status.success() {
            return Err(CompositorDomainError::Validation(format!(
                "effectcraft-cli save_project failed with status {status}"
            )));
        }
        Ok(())
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftSetup {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
