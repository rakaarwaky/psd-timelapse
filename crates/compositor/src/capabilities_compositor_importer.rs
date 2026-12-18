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
        let result =
            self.run_effectcraft(ecproj_path, &["exec", "file.import", "--params", &params])?;

        let item_id = result
            .get("result")
            .and_then(|v| v.get("items"))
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
        let result =
            self.run_effectcraft(ecproj_path, &["exec", "file.import", "--params", &params])?;

        let result_obj = result.get("result").unwrap_or(&result);

        let comp_id = result_obj
            .get("comps")
            .and_then(|v| v.as_array())
            .and_then(|arr| arr.first())
            .and_then(|v| v.as_u64())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft PSD import returned no composition ID".to_owned(),
                )
            })?;

        let imported_item_ids: Vec<u64> = result_obj
            .get("items")
            .and_then(|v| v.as_array())
            .map(|arr| arr.iter().filter_map(|v| v.as_u64()).collect())
            .unwrap_or_default();

        // Open the imported PSD composition to read its layer names in order.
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
        let psd_layers = info
            .get("activeComp")
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft PSD import returned no activeComp.layers".to_owned(),
                )
            })?;

        let layer_names: Vec<String> = psd_layers
            .iter()
            .filter_map(|layer| layer.get("name").and_then(|v| v.as_str()))
            .map(|name| name.split('\0').next().unwrap_or(name).to_owned())
            .collect();

        // Resolve which imported items are the image items (skip folder/comp items).
        let project_items = info
            .get("project")
            .and_then(|v| v.get("items"))
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();

        let mut image_item_ids: Vec<u64> = Vec::new();
        // A PSD imported as `compositionLayerSizes` produces one image item
        // per visible layer. Match them against the imported composition's
        // layer names (top-most layer first) so the item->layer mapping is
        // exact; the "non-comp/non-folder" fallback below covers imports
        // whose composition we could not open.
        let comp_layer_names: Vec<String> = info
            .get("comps")
            .and_then(|v| v.get(comp_id.to_string()))
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.as_array())
            .map(|ls| {
                ls.iter()
                    .filter_map(|l| l.get("name").and_then(|v| v.as_str()))
                    .map(|n| n.split('\0').next().unwrap_or(n).to_owned())
                    .collect()
            })
            .unwrap_or_default();
        if comp_layer_names.len() == imported_item_ids.len() {
            image_item_ids.extend(comp_layer_names.iter().filter_map(|name| {
                layer_names
                    .iter()
                    .position(|ln| ln == name)
                    .and_then(|idx| imported_item_ids.get(idx).copied())
            }));
        }
        if image_item_ids.is_empty() {
            for item_id in &imported_item_ids {
                let is_non_image_container = project_items.iter().any(|it| {
                    it.get("id").and_then(|v| v.as_u64()) == Some(*item_id)
                        && matches!(
                            it.get("type").and_then(|v| v.as_str()),
                            Some("Composition") | Some("Folder")
                        )
                });
                if !is_non_image_container {
                    image_item_ids.push(*item_id);
                }
            }
        }

        // Switch back to the main composition (id 1, created by setup).
        let _ = self.run_effectcraft(
            ecproj_path,
            &["exec", "comp.open", "--params", "{\"comp\": 1}"],
        )?;

        // Add image items to main comp in reverse order so top-most layer ends up on top.
        // EffectCraft adds new layers at the top of the stack.
        // After adding each layer, set its position and anchor from the PSD layer bounds
        // so layers appear in their original positions, not at comp center.
        let mut mapping: HashMap<String, u32> = HashMap::new();
        let count = layer_names.len().min(image_item_ids.len());
        for i in (0..count).rev() {
            let name = &layer_names[i];
            let item_id = image_item_ids[i];
            let add_res = self.run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.addItem",
                    "--params",
                    &format!("{{\"item\": {item_id}}}"),
                ],
            )?;
            let new_layer_id = Self::parse_layer_id(&add_res).ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "EffectCraft layer.addItem returned no layer id for item {item_id}"
                ))
            })? as u32;
            let _ = self.enable_layer_switches(ecproj_path, new_layer_id);
            // Rename the layer to the PSD layer name for stable manifest mapping.
            let _ = self.run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.rename",
                    "--params",
                    &format!(
                        "{{\"layers\": [{new_layer_id}], \"name\": \"{}\"}}",
                        name.replace('"', "\\\"")
                    ),
                ],
            );
            // Restore the PSD layer's anchor and position from the imported
            // composition so the layer sits where Photoshop placed it, not
            // at the comp center.
            let _ = self.set_layer_anchor_from_imported(
                ecproj_path,
                comp_id,
                i,
                new_layer_id,
                name,
            );
            mapping.insert(name.clone(), new_layer_id);
            // Also key by the manifest's canonical layer id ("layer_3").
            // "Layer 3" → "layer_3"; "Layer 3/fixture-simple.psd" → "layer_3".
            let manifest_key = Self::layer_manifest_key(name);
            if !manifest_key.is_empty() {
                mapping.insert(manifest_key, new_layer_id);
            }
        }

        Ok(mapping)
    }

    /// Import shared assets (brush.png and cursor.png) into the EffectCraft project.
    ///
    /// # Arguments
    /// * `ecproj_path` - Path to EffectCraft project
    /// * `assets_dir` - Directory containing `crates/shared/assets`
    ///
    /// # Returns
    /// Map from asset name to EffectCraft item id.
    fn import_shared_assets(
        &self,
        ecproj_path: &Path,
        assets_dir: &Path,
    ) -> Result<HashMap<String, u32>, CompositorDomainError> {
        let mut mapping: HashMap<String, u32> = HashMap::new();

        for asset_name in ["brush.png", "cursor.png"] {
            let asset_path = assets_dir.join(asset_name);
            if asset_path.exists() {
                let item_id = self.import_media(
                    ecproj_path,
                    &asset_path,
                    "image",
                    false, // don't add to comp yet
                )?;
                mapping.insert(asset_name.to_owned(), item_id);
            }
        }

        Ok(mapping)
    }

    /// Import PSD and shared assets together.
    ///
    /// # Arguments
    /// * `ecproj_path` - Path to EffectCraft project
    /// * `psd_path` - Path to PSD file
    /// * `assets_dir` - Directory containing shared assets
    ///
    /// # Returns
    /// Map from layer name to EffectCraft layer id.
    fn import_psd_with_shared_assets(
        &self,
        ecproj_path: &Path,
        psd_path: &Path,
        assets_dir: &Path,
    ) -> Result<HashMap<String, u32>, CompositorDomainError> {
        // 1) Import PSD layers
        let mut psd_mapping = self.import_psd_layers(ecproj_path, psd_path)?;

        // 2) Import shared assets
        let assets = self.import_shared_assets(ecproj_path, assets_dir)?;

        // 3) Add brush.png and cursor.png as image layers to main comp
        for (asset_name, item_id) in assets {
            let add_res = self.run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.addItem",
                    "--params",
                    &format!("{{\"item\": {item_id}}}"),
                ],
            )?;
            let layer_id = Self::parse_layer_id(&add_res).ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "EffectCraft layer.addItem returned no layer id for asset {asset_name}"
                ))
            })? as u32;
            let _ = self.enable_layer_switches(ecproj_path, layer_id);
            let _ = self.run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.rename",
                    "--params",
                    &format!(
                        "{{\"layers\": [{layer_id}], \"name\": \"{}\"}}",
                        asset_name.replace(".png", "")
                    ),
                ],
            );
            psd_mapping.insert(asset_name, layer_id);
        }

        Ok(psd_mapping)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftImporter {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Read the anchor/position of layer `layer_index` (top-most first) in the
    /// imported PSD composition and apply them to the newly-added layer in
    /// the main composition via `layer.setTransform`.
    ///
    /// The `--json info` layer objects omit `props`, so the imported layer id
    /// is resolved from the active comp's layer array, then `prop.get` reads
    /// `transform/position` and `transform/anchor` (1-based stack index
    /// also works; we use the explicit layer id).
    fn set_layer_anchor_from_imported(
        &self,
        ecproj_path: &Path,
        imported_comp_id: u64,
        layer_index: usize,
        main_layer_id: u32,
        layer_name: &str,
    ) -> Result<(), CompositorDomainError> {
        // Open the imported comp and read its layer ids.
        let _ = self.run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "comp.open",
                "--params",
                &format!("{{\"comp\": {imported_comp_id}}}"),
            ],
        )?;
        let info = self.run_effectcraft(ecproj_path, &["--json", "info"])?;
        let imported_layer_id: u64 = info
            .get("activeComp")
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.get(layer_index))
            .and_then(|v| v.get("id"))
            .and_then(|v| v.as_u64())
            .unwrap_or(0);
        if imported_layer_id == 0 {
            // Could not resolve the layer; switch back and bail out.
            let _ = self.run_effectcraft(
                ecproj_path,
                &["exec", "comp.open", "--params", "{\"comp\": 1}"],
            );
            return Ok(());
        }

        // Read position and anchor via prop.get.
        let pos_params =
            format!("{{\"layer\": {imported_layer_id}, \"path\": \"transform/position\"}}");
        let pos_res =
            self.run_effectcraft(ecproj_path, &["exec", "prop.get", "--params", &pos_params])?;
        let pos_value = pos_res
            .get("result")
            .and_then(|v| v.get("value"))
            .cloned();
        let anc_params =
            format!("{{\"layer\": {imported_layer_id}, \"path\": \"transform/anchor\"}}");
        let anc_res =
            self.run_effectcraft(ecproj_path, &["exec", "prop.get", "--params", &anc_params])?;
        let anc_value = anc_res.get("result").and_then(|v| v.get("value")).cloned();

        // Switch back to the main comp.
        let _ = self.run_effectcraft(
            ecproj_path,
            &["exec", "comp.open", "--params", "{\"comp\": 1}"],
        )?;

        if let Some(pos) = pos_value {
            let val = serde_json::to_string(&pos).unwrap_or_default();
            let _ = self.run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.setTransform",
                    "--params",
                    &format!(
                        "{{\"layers\": [{main_layer_id}], \"prop\": \"position\", \"value\": {val}}}"
                    ),
                ],
            );
        }
        if let Some(anc) = anc_value {
            let val = serde_json::to_string(&anc).unwrap_or_default();
            let _ = self.run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.setTransform",
                    "--params",
                    &format!(
                        "{{\"layers\": [{main_layer_id}], \"prop\": \"anchor\", \"value\": {val}}}"
                    ),
                ],
            );
        }
        let _ = layer_name; // suppresses unused-var warning
        Ok(())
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

    /// Convert a PSD layer name to the manifest's canonical layer id.
    ///
    /// The scripting manifest keys layers by `"layer_1"`, `"layer_2"`, …
    /// (see `generate_layer_id`). PSD layer names look like `"Layer 1"` or
    /// `"Layer 1/fixture-simple.psd"`; both must map to `"layer_1"`.
    ///
    /// Returns an empty string when no numeric suffix is present, so callers
    /// can skip inserting the alias.
    fn layer_manifest_key(name: &str) -> String {
        // Take the part before any path separator or extension.
        let base = name
            .split('/')
            .next()
            .unwrap_or(name)
            .split('\\')
            .next()
            .unwrap_or(name);
        // Expect a leading numeric suffix: "Layer 1" / "Layer 1/fixture-simple.psd"
        let Some(num) = base.rsplit_once(' ').and_then(|(_, rest)| rest.parse::<usize>().ok()) else {
            return String::new();
        };
        format!("layer_{num}")
    }

    /// Extract a layer/item id from an EffectCraft `layer.addItem` response.
    fn parse_layer_id(response: &serde_json::Value) -> Option<u64> {
        // {"result": {"id": N}}
        response
            .get("result")
            .and_then(|v| v.get("id"))
            .and_then(|v| v.as_u64())
            // {"id": N}
            .or_else(|| response.get("id").and_then(|v| v.as_u64()))
            // {"result": N}
            .or_else(|| response.get("result").and_then(|v| v.as_u64()))
            // {"layer": N}
            .or_else(|| response.get("layer").and_then(|v| v.as_u64()))
            // {"result": {"layer": N}}
            .or_else(|| {
                response
                    .get("result")
                    .and_then(|v| v.get("layer"))
                    .and_then(|v| v.as_u64())
            })
            // bare number
            .or_else(|| response.as_u64())
    }

    fn run_effectcraft(
        &self,
        ecproj_path: &Path,
        args: &[&str],
    ) -> Result<serde_json::Value, CompositorDomainError> {
        let mut cmd = Command::new("effectcraft-cli");
        cmd.arg("--project").arg(ecproj_path);
        cmd.args(args);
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
