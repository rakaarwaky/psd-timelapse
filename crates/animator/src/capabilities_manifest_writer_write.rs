//! Write-only capability for Animator manifest sidecar persistence.
//!
//! `ManifestWriterWrite` implements `IManifestWriterWriteProtocol` (the
//! sidecar-manifest write verbs: camera, brush, drag) by calling the
//! shared stateless utilities in `utility_manifest_writer_shared`.

use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_animator_protocol::IManifestWriterWriteProtocol;
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorManifestError};
use crate::taxonomy_animator_vo::AnimatorManifestVO;
use crate::utility_manifest_writer_shared::{
    camera_manifest_json, collect_brush_entries, collect_drag_entries, resolve_camera_output_file,
    resolve_sub_manifest_output_file, sub_manifest_json, write_sub_manifest,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that writes the standalone camera/brush/drag sidecar manifests.
#[derive(Debug, Clone, Copy, Default)]
pub struct ManifestWriterWrite;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IManifestWriterWriteProtocol for ManifestWriterWrite {
    fn create_camera_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let transforms = manifest
            .camera_transform_keyframes
            .as_ref()
            .ok_or_else(|| {
                AnimatorDomainError::from(AnimatorManifestError::new(
                    "animator manifest carries no camera transform keyframes",
                ))
            })?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path =
            resolve_camera_output_file(output_path, psd_value.as_deref(), run_timestamp);
        let json = camera_manifest_json(transforms)?;
        write_sub_manifest(&file_path, &json, "camera")
    }

    fn create_brush_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let entries = collect_brush_entries(manifest)?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "brush-manifest",
        );
        let json = sub_manifest_json("brush_layers", &entries)?;
        write_sub_manifest(&file_path, &json, "brush")
    }

    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let entries = collect_drag_entries(manifest)?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "drag-manifest",
        );
        let json = sub_manifest_json("drag_layers", &entries)?;
        write_sub_manifest(&file_path, &json, "drag")
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ManifestWriterWrite {
    /// Create a new `ManifestWriterWrite`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
