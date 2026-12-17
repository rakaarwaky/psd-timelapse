//! EffectCraft media importer capability.
//!
//! Wraps the EffectCraft `file.import` command to bring a PSD, video, still
//! image, cursor overlay, or brush overlay into the active composition as
//! layers with auto layer sizes, then enables 3D transforms and motion blur
//! on every imported layer.

use std::collections::HashMap;
use std::path::Path;
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::{
    CompositorDomainError, ICompositorEffectcraftImporterProtocol,
};
use crate::taxonomy_compositor_vo::CanvasRect;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that imports media into an EffectCraft composition.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftImporter;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftImporterProtocol for CapabilitiesCompositorEffectcraftImporter {
    fn import_media(
        &self,
        media_path: &Path,
        import_as: &str,
        add_to_comp: bool,
    ) -> Result<u32, CompositorDomainError> {
        let params = format!(
            "{{\"paths\": [\"{}\"], \"importAs\": \"{}\", \"addToComp\": {}}}",
            media_path.display(),
            import_as,
            add_to_comp
        );
        let result = self.run_effectcraft(&["exec", "file.import", "--params", &params])?;

        let item_id = result
            .get("items")
            .and_then(|v| v.as_array())
            .and_then(|arr| arr.first())
            .and_then(|v| v.as_u64())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft import returned no item ID".to_owned(),
                )
            })? as u32;

        // Enable 3D transforms and motion blur on the imported layer
        if add_to_comp {
            let _ = self.run_effectcraft(&[
                "exec",
                "layer.setSwitch",
                "--params",
                &format!("{{\"layers\": {}, \"switch\": \"threeD\", \"value\": true}}", item_id),
            ]);
            let _ = self.run_effectcraft(&[
                "exec",
                "layer.setSwitch",
                "--params",
                &format!("{{\"layers\": {}, \"switch\": \"motionBlur\", \"value\": true}}", item_id),
            ]);
        }

        Ok(item_id)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftImporter {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    fn run_effectcraft(&self, args: &[&str]) -> Result<serde_json::Value, CompositorDomainError> {
        let output = Command::new("effectcraft-cli")
            .args(args)
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .output()
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "Failed to spawn effectcraft-cli: {e}"
                ))
            })?;
        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            return Err(CompositorDomainError::Validation(format!(
                "effectcraft-cli failed: {stderr}"
            )));
        }
        let stdout = String::from_utf8_lossy(&output.stdout);
        serde_json::from_str(&stdout).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "Failed to parse effectcraft-cli JSON output: {e}, stdout: {stdout}"
            ))
        })
    }

    /// Import PSD as a composition and add each layer to the active comp as individual layers.
    ///
    /// Returns a mapping from layer name (without null suffix) to EffectCraft layer ID.
    pub fn import_psd_layers(
        &self,
        psd_path: &Path,
    ) -> Result<HashMap<String, u32>, CompositorDomainError> {
        // Import PSD with layer sizes preserved, without adding to active comp yet
        let params = format!(
            "{{\"paths\": [\"{}\"], \"importAs\": \"compositionLayerSizes\", \"addToComp\": false}}",
            psd_path.display()
        );
        let result = self.run_effectcraft(&["exec", "file.import", "--params", &params])?;

        // Extract created composition and image item IDs
        let comp_id = result
            .get("comps")
            .and_then(|v| v.as_array())
            .and_then(|arr| arr.first())
            .and_then(|v| v.as_u64())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft import returned no composition ID".to_owned(),
                )
            })? as u32;

        // Items: folder, comp, then image layers
        let items: Vec<u32> = result
            .get("items")
            .and_then(|v| v.as_array())
            .map(|arr| {
                arr.iter()
                    .filter_map(|v| v.as_u64().map(|x| x as u32))
                    .collect()
            })
            .unwrap_or_default();

        // Find image items (type "Image" in project items)
        // For now, assume the last N items are the layer images
        // Better: open the created comp and inspect its layers

        // Open the imported PSD composition to get its layers
        let open_res = self.run_effectcraft(&[
            "exec",
            "comp.open",
            "--params",
            &format!("{{\"comp\": {}}}", comp_id),
        ])?;
        let _ = open_res;

        // Get layers of the imported comp
        let info_res = self.run_effectcraft(&["info", "--json"])?;
        let layers = info_res
            .get("activeComp")
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "Failed to get layers from imported PSD composition".to_owned(),
                )
            })?;

        let mut mapping = HashMap::new();
        for layer in layers {
            if let (Some(id), Some(name)) = (
                layer.get("id").and_then(|v| v.as_u64()),
                layer.get("name").and_then(|v| v.as_str()),
            ) {
                let clean_name = name.split('\0').next().unwrap_or(name).to_owned();
                mapping.insert(clean_name, id as u32);
            }
        }

        Ok(mapping)
    }
}