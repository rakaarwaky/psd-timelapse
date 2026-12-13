//! Manifest run-planning capability: reserve the run's work layout and
//! validate the manifests it generates.
//!
//! Mirrors `modules/compositor/src/capabilities_compositor_run_planning.py`.

use std::collections::HashMap;
use std::fs;
use std::path::Path;

use crate::contract_compositor_protocol::{ICompositorRunPlanningProtocol, ManifestPlannerVO};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorRunPathsVO, CompositorTimingVO,
};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Reserve the run work layout and validate the manifests it generates.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorRunPlanning;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorRunPlanningProtocol for CapabilitiesCompositorRunPlanning {
    fn reserve_run_paths(
        &self,
        source_path: &Path,
        work_dir: &Path,
    ) -> Result<CompositorRunPathsVO, CompositorDomainError> {
        let scene_tex_dir =
            work_dir.join(crate::taxonomy_compositor_preparation_vo::SCENE_TEXTURE_DIR);
        fs::create_dir_all(&scene_tex_dir)?;
        Ok(CompositorRunPathsVO {
            source_path: source_path.to_path_buf(),
            work_dir: work_dir.to_path_buf(),
            scene_tex_dir,
            scripting_manifest_path: work_dir.join("scripting-manifest.json"),
            animator_manifest_path: work_dir.join("animator-manifest.json"),
        })
    }

    fn manifest_planner_vo(&self, paths: &CompositorRunPathsVO) -> ManifestPlannerVO {
        ManifestPlannerVO {
            psd_path: paths.source_path.clone(),
            scripting_manifest_path: paths.scripting_manifest_path.clone(),
            animator_manifest_path: paths.animator_manifest_path.clone(),
        }
    }

    fn read_generated_manifests(
        &self,
        paths: &CompositorRunPathsVO,
    ) -> Result<CompositorManifestsVO, CompositorDomainError> {
        let scripting_json = fs::read_to_string(&paths.scripting_manifest_path)?;
        let animator_json = fs::read_to_string(&paths.animator_manifest_path)?;
        let scripting_value: serde_json::Value = serde_json::from_str(&scripting_json)?;
        let animator_value: serde_json::Value = serde_json::from_str(&animator_json)?;

        let scripting_layers = scripting_value
            .get("layers")
            .and_then(serde_json::Value::as_array)
            .cloned()
            .ok_or(CompositorDomainError::Validation(
                "Scripting manifest missing 'layers'".to_owned(),
            ))?;

        let animator_layers: HashMap<String, serde_json::Value> = animator_value
            .get("layers")
            .and_then(serde_json::Value::as_array)
            .map(|array| {
                array
                    .iter()
                    .filter_map(|layer| {
                        layer
                            .get("id")
                            .and_then(serde_json::Value::as_str)
                            .map(|id| (id.to_owned(), layer.clone()))
                    })
                    .collect()
            })
            .unwrap_or_default();

        let total_frames = animator_value
            .get("total_frames")
            .and_then(serde_json::Value::as_u64)
            .ok_or(CompositorDomainError::Validation(
                "Animator manifest declares no total_frames".to_owned(),
            ))? as u32;
        let fps = animator_value
            .get("fps")
            .and_then(serde_json::Value::as_f64)
            .unwrap_or(crate::taxonomy_compositor_constant::DEFAULT_FPS as f64)
            as f32;

        Ok(CompositorManifestsVO {
            scripting_layers,
            animator_layers,
            declared_total_frames: total_frames,
            declared_fps: fps,
        })
    }

    fn archive_generated_manifests(
        &self,
        paths: &CompositorRunPathsVO,
    ) -> Result<(), CompositorDomainError> {
        let archive_dir = paths.work_dir.join("manifests");
        fs::create_dir_all(&archive_dir)?;
        for source in [
            &paths.scripting_manifest_path,
            &paths.animator_manifest_path,
        ] {
            let destination = archive_dir.join(source.file_name().ok_or(
                CompositorDomainError::Validation("Manifest path has no file name".to_owned()),
            )?);
            fs::copy(source, destination)?;
        }
        Ok(())
    }

    fn validate_frame_timing(
        &self,
        manifests: &CompositorManifestsVO,
    ) -> Result<CompositorTimingVO, CompositorDomainError> {
        if manifests.declared_total_frames == 0 {
            return Err(CompositorDomainError::Validation(
                "Animator manifest declares a non-positive total frame count".to_owned(),
            ));
        }
        if manifests.declared_fps <= 0.0 || !manifests.declared_fps.is_finite() {
            return Err(CompositorDomainError::Validation(
                "Animator manifest declares a non-positive FPS".to_owned(),
            ));
        }
        Ok(CompositorTimingVO {
            total_frames: manifests.declared_total_frames,
            fps: manifests.declared_fps,
        })
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorRunPlanning {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
