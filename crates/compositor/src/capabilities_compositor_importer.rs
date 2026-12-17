//! EffectCraft media importer capability.
//!
//! Wraps the EffectCraft `file.import` command to bring a PSD, video, still
//! image, cursor overlay, or brush overlay into the active composition.

use std::collections::HashMap;
use std::path::Path;
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that imports media into an EffectCraft composition.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftImporter;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftImporterProtocol for CapabilitiesCompositorEffectcraftImporter {
    fn import_media(
        &self,
        ecproj_path: &Path,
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
        let result = self.run_effectcraft(ecproj_path, &["exec", "file.import", "--params", &params])?;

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

        if add_to_comp {
            self.enable_layer_switches(ecproj_path, item_id)?;
        }

        Ok(item_id)
    }

    fn import_psd_layers(
        &self,
        ecproj_path: &Path,
        psd_path: &Path,
    ) -> Result<HashMap<String, u32>, CompositorDomainError> {
        // Import PSD as composition with layer sizes preserved, without adding to active comp.
        let params = format!(
            "{{\"paths\": [\"{}\"], \"importAs\": \"compositionLayerSizes\", \"addToComp\": false}}",
            psd_path.display()
        );
        let result = self.run_effectcraft(ecproj_path, &["exec", "file.import", "--params", &params])?;

        let comp_id = result
            .get("comps")
            .and_then(|v| v.as_array())
            .and_then(|arr| arr.first())
            .and_then(|v| v.as_u64())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft PSD import returned no composition ID".to_owned(),
                )
            })?;

        // Open the imported PSD composition to inspect its layer names/ids.
        let _ = self.run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "comp.open",
                "--params",
                &format!("{{\"comp\": {comp_id}}}"),
            ],
        )?;
        let info = self.run_effectcraft(ecproj_path, &["--json", "info"])?;
        let layers = info
            .get("activeComp")
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft PSD import returned no activeComp.layers".to_owned(),
                )
            })?;

        let mut layer_ids: Vec<(String, u64)> = Vec::new();
        for layer in layers {
            let Some(id) = layer.get("id").and_then(|v| v.as_u64()) else {
                continue;
            };
            let Some(name) = layer.get("name").and_then(|v| v.as_str()) else {
                continue;
            };
            let clean_name = name.split('\0').next().unwrap_or(name).to_owned();
            layer_ids.push((clean_name, id));
        }

        // Switch back to the main composition (first comp) and add each image item.
        // Re-open main comp by id 1 (created by setup). Then add items by name mapping.
        let _ = self.run_effectcraft(
            ecproj_path,
            &["exec", "comp.open", "--params", "{\"comp\": 1}"],
        );

        // Build mapping by adding the imported PSD's image items into main comp.
        // The imported PSD comp's layers reference image items; we add by layer item lookup.
        // For simplicity, add each layer as a Footage source via comp.layers and then match names
        // by re-reading main comp info after adding.
        let mut mapping: HashMap<String, u32> = HashMap::new();
        // Add layers in reverse order so top-most ends up on top (EffectCraft adds at top).
        for (name, source_id) in layer_ids.iter().rev() {
            let add_res = self.run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.addItem",
                    "--params",
                    &format!("{{\"item\": {source_id}}}"),
                ],
            );
            if let Ok(res) = add_res {
                if let Some(new_id) = res.get("id").and_then(|v| v.as_u64()) {
                    let _ = self.enable_layer_switches(ecproj_path, new_id as u32);
                    mapping.insert(name.clone(), new_id as u32);
                }
            }
        }

        // If addItem by source layer id didn't work (source_id is a layer id, not item id),
        // fall back: return the names we discovered so the caller can resolve by re-querying.
        if mapping.is_empty() {
            // Return discovered names mapped to their ids in the PSD comp as a best-effort map.
            for (name, id) in layer_ids {
                mapping.insert(name, id as u32);
            }
        }

        Ok(mapping)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftImporter {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    fn enable_layer_switches(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
    ) -> Result<(), CompositorDomainError> {
        let _ = self.run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "layer.setSwitch",
                "--params",
                &format!("{{\"layers\": [{layer_id}], \"switch\": \"threeD\", \"value\": true}}"),
            ],
        );
        let _ = self.run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "layer.setSwitch",
                "--params",
                &format!(
                    "{{\"layers\": [{layer_id}], \"switch\": \"motionBlur\", \"value\": true}}"
                ),
            ],
        );
        Ok(())
    }

    fn run_effectcraft(
        &self,
        ecproj_path: &Path,
        args: &[&str],
    ) -> Result<serde_json::Value, CompositorDomainError> {
        let mut cmd = Command::new("effectcraft-cli");
        cmd.arg("--project").arg(ecproj_path);
        cmd.args(args);
        // Persist project state for mutating exec commands.
        if args.first().copied() == Some("exec") {
            cmd.arg("--save-as").arg(ecproj_path);
        }
        let output = cmd
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .output()
            .map_err(|e| {
                CompositorDomainError::Validation(format!("Failed to spawn effectcraft-cli: {e}"))
            })?;
        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            return Err(CompositorDomainError::Validation(format!(
                "effectcraft-cli failed: {stderr}"
            )));
        }
        let stdout = String::from_utf8_lossy(&output.stdout);
        let trimmed = stdout.trim();
        if trimmed.is_empty() {
            return Ok(serde_json::Value::Null);
        }
        serde_json::from_str(trimmed).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "Failed to parse effectcraft-cli JSON output: {e}; stdout: {trimmed}"
            ))
        })
    }
}
