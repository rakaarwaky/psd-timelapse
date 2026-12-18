//! CLI surface for `psd debug scripting|animator|compositor`.
//!
//! Runs the pipeline up to (and optionally including) the EffectCraft
//! composition setup stage, producing intermediate manifests and a project
//! file without rendering any frames:
//!
//! - `debug scripting`   — generates `scripting-manifest.json` only.
//! - `debug animator`    — generates `scripting-manifest.json`,
//!   `animator-manifest.json`, `camera-manifest.json`, `brush-manifest.json`,
//!   and `drag-manifest.json`.
//! - `debug compositor`  — additionally creates the `.ecproj` project and
//!   imports layers into an EffectCraft composition, stopping before render.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::taxonomy_animator_request::AnimatorRequestVO;
use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_compositor::taxonomy_compositor_preparation_vo::CompositorRequestVO;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::{ScriptingOperationVO, ScriptingRequestVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use psd_shared::utility_common_filesystem::manifest_timestamp;

use crate::taxonomy_cli_error::CliError;

/// CLI surface that drives the scripting → animator → compositor pipeline
/// through its preparation stages, stopping before any render work.
pub struct DebugCommand {
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    compositor: Arc<dyn CompositorAggregate>,
}

impl DebugCommand {
    /// Construct a `DebugCommand` backed by injected aggregates.
    #[must_use]
    pub fn new(
        scripting: Arc<dyn ScriptingAggregate>,
        animator: Arc<dyn AnimatorAggregate>,
        compositor: Arc<dyn CompositorAggregate>,
    ) -> Self {
        Self {
            scripting,
            animator,
            compositor,
        }
    }

    /// Resolve the output directory where this run's artifacts land.
    ///
    /// When `explicit` is `None` the directory is derived from the PSD stem
    /// under `~/.local/share/psd-timelapse/debug/`.
    fn out_dir(explicit: Option<&Path>, psd_stem: &str) -> PathBuf {
        match explicit {
            Some(path) => path.to_path_buf(),
            None => XDGPaths::data_dir()
                .join("debug")
                .join(format!("{psd_stem}-{}", manifest_timestamp())),
        }
    }

    /// `psd debug scripting <file.psd> [--output-dir DIR]`
    ///
    /// Generates `scripting-manifest.json` in the resolved output directory.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if the scripting pipeline or filesystem fails.
    pub fn run_scripting(
        &self,
        file: &str,
        output_dir: Option<&Path>,
    ) -> Result<i32, CliError> {
        let psd_path = Path::new(file);
        let stem = psd_path
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("untitled")
            .to_owned();
        let dir = Self::out_dir(output_dir, &stem);
        std::fs::create_dir_all(&dir)
            .map_err(|e| CliError::ExecutionFailed(format!("cannot create output dir: {e}")))?;

        let manifest_path = dir.join("scripting-manifest.json");
        let psd_vo = PsdFilePathVO::new(file);
        let out_vo = ManifestPathVO::new(manifest_path.to_string_lossy());

        let response = self.scripting.execute(ScriptingRequestVO {
            operation: ScriptingOperationVO::Orchestrate,
            psd_path: Some(psd_vo),
            output_path: Some(out_vo),
            ..Default::default()
        })?;

        let written = response
            .manifest_path
            .map(|p| p.value)
            .unwrap_or_else(|| manifest_path.to_string_lossy().into_owned());
        println!("scripting-manifest.json: {written}");
        Ok(0)
    }

    /// `psd debug animator <file.psd> [--output-dir DIR]`
    ///
    /// Generates `scripting-manifest.json`, `animator-manifest.json`,
    /// `camera-manifest.json`, `brush-manifest.json`, and `drag-manifest.json`
    /// in the resolved output directory.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if the scripting or animator pipeline fails.
    pub fn run_animator(
        &self,
        file: &str,
        output_dir: Option<&Path>,
    ) -> Result<i32, CliError> {
        // First generate the scripting manifest into the same directory.
        self.run_scripting(file, output_dir)?;

        // Find where the scripting manifest was actually written.
        let psd_path = Path::new(file);
        let stem = psd_path
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("untitled")
            .to_owned();
        let dir = Self::out_dir(output_dir, &stem);
        let scripting_manifest_path = dir.join("scripting-manifest.json");

        if !scripting_manifest_path.is_file() {
            return Err(CliError::ExecutionFailed(format!(
                "scripting manifest not found at {scripting_manifest_path:?}"
            )));
        }

        // Run the animator orchestration, directing its output into the same dir.
        let animator_out = dir.join("animator-manifest.json");
        let psd_vo = FilePath::new(file);
        let animator_req = AnimatorRequestVO::orchestrate(
            FilePath::new(scripting_manifest_path.to_string_lossy()),
        )
        .with_output_path(FilePath::new(animator_out.to_string_lossy()))
        .with_psd_path(psd_vo);

        let _resp = self.animator.execute(animator_req)?;

        // Print which files were produced.
        for name in [
            "animator-manifest.json",
            "camera-manifest.json",
            "brush-manifest.json",
            "drag-manifest.json",
        ] {
            let p = dir.join(name);
            if p.is_file() {
                println!("{name}: {}", p.display());
            }
        }
        Ok(0)
    }

    /// `psd debug compositor <file.psd> [--output-dir DIR]`
    ///
    /// Runs the full preparation pipeline: scripting → animator → EffectCraft
    /// composition setup, stopping before render.  Produces all manifests
    /// plus a `.ecproj` project file in the resolved output directory.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if any preparation stage or the `effectcraft-cli`
    /// invocation fails.
    pub fn run_compositor(
        &self,
        file: &str,
        output_dir: Option<&Path>,
    ) -> Result<i32, CliError> {
        // Run the animator pass (which also produces the scripting manifest).
        self.run_animator(file, output_dir)?;

        let psd_path = Path::new(file);
        let stem = psd_path
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("untitled")
            .to_owned();
        let dir = Self::out_dir(output_dir, &stem);

        // Call prepare_scene via the injected compositor aggregate.
        let work_dir = dir.clone();
        let request = CompositorRequestVO::prepare_scene(
            psd_path.to_path_buf(),
            work_dir.clone(),
        );
        let response = self
            .compositor
            .execute(request)
            .map_err(|e| CliError::ExecutionFailed(format!("compositor prepare_scene: {e}")))?;
        let scene = response
            .scene
            .ok_or_else(|| CliError::ExecutionFailed("prepare_scene returned no scene".to_owned()))?;

        println!(
            "compositor project: {}",
            scene.ecproj_path.display()
        );
        println!("work dir:          {}", scene.work_dir.display());
        let _ = work_dir;
        Ok(0)
    }
}


