//! EffectCraft media importer capability.
//!
//! Wraps the EffectCraft `file.import` command to bring a PSD, video, still
//! image, cursor overlay, or brush overlay into the active composition.

use std::collections::HashMap;
use std::path::Path;

use crate::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::utility_effectcraft_runner::run_effectcraft;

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
        let params = serde_json::json!({
            "paths": [media_path.display().to_string()],
            "importAs": import_as,
            "addToComp": add_to_comp,
        })
        .to_string();
        let result = run_effectcraft(ecproj_path, &["exec", "file.import", "--params", &params])?;

        let result_obj = result.get("result").unwrap_or(&result);
        let item_id = result_obj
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
        let params = serde_json::json!({
            "paths": [psd_path.display().to_string()],
            "importAs": "compositionLayerSizes",
            "addToComp": false,
        })
        .to_string();
        let result = run_effectcraft(ecproj_path, &["exec", "file.import", "--params", &params])?;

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
        run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "comp.open",
                "--params",
                &serde_json::json!({ "comp": comp_id }).to_string(),
            ],
        )?;
        let info = run_effectcraft(ecproj_path, &["--json", "info"])?;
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
        run_effectcraft(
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
            let add_res = run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.addItem",
                    "--params",
                    &serde_json::json!({ "item": item_id }).to_string(),
                ],
            )?;
            let new_layer_id =
                crate::utility_effectcraft_runner::parse_effectcraft_layer_id(&add_res)
                    .map(u64::from)
                    .ok_or_else(|| {
                        CompositorDomainError::Validation(format!(
                            "EffectCraft layer.addItem returned no layer id for item {item_id}"
                        ))
                    })? as u32;
            self.enable_layer_switches(ecproj_path, new_layer_id)
                .map_err(|e| {
                    CompositorDomainError::Validation(format!(
                        "failed to enable switches on imported layer {new_layer_id} (\"{name}\"): {e}"
                    ))
                })?;
            // Rename the layer to the PSD layer name for stable manifest mapping.
            let raw_name = name;
            let layer_name = crate::utility_effectcraft_canvas::clean_imported_layer_name(raw_name);
            let rename_params = serde_json::json!({
                "layer": new_layer_id,
                "name": layer_name,
            })
            .to_string();
            run_effectcraft(
                ecproj_path,
                &["exec", "layer.rename", "--params", &rename_params],
            )
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to rename imported layer {new_layer_id} to \"{layer_name}\": {e}"
                ))
            })?;
            // Restore the PSD layer's anchor and position from the imported
            // composition so the layer sits where Photoshop placed it, not
            // at the comp center.
            self.set_layer_anchor_from_imported(ecproj_path, comp_id, i, new_layer_id, raw_name)?;
            mapping.insert(raw_name.clone(), new_layer_id);
            mapping.insert(layer_name, new_layer_id);
            // Also key by the manifest's canonical layer id ("layer_3").
            // "Layer 3" → "layer_3"; "Layer 3/fixture-simple.psd" → "layer_3".
            let manifest_key = crate::utility_effectcraft_canvas::layer_manifest_key(raw_name);
            if !manifest_key.is_empty() {
                mapping.insert(manifest_key, new_layer_id);
            }
        }
        if let Err(e) = run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "comp.close",
                "--params",
                &serde_json::json!({ "comp": comp_id }).to_string(),
            ],
        ) {
            tracing::warn!(
                "failed to close temporary imported PSD comp {comp_id} (non-fatal, temporary composition may remain open in .ecproj): {e}"
            );
        }
        run_effectcraft(
            ecproj_path,
            &["exec", "comp.open", "--params", "{\"comp\": 1}"],
        )?;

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
                    "footage",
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
            let add_res = run_effectcraft(
                ecproj_path,
                &[
                    "exec",
                    "layer.addItem",
                    "--params",
                    &serde_json::json!({ "item": item_id }).to_string(),
                ],
            )?;
            let layer_id = crate::utility_effectcraft_runner::parse_effectcraft_layer_id(&add_res)
                .map(u64::from)
                .ok_or_else(|| {
                    CompositorDomainError::Validation(format!(
                        "EffectCraft layer.addItem returned no layer id for asset {asset_name}"
                    ))
                })? as u32;
            self.enable_layer_switches(ecproj_path, layer_id)?;
            let rename_params = serde_json::json!({
                "layer": layer_id,
                "name": asset_name.replace(".png", ""),
            })
            .to_string();
            run_effectcraft(
                ecproj_path,
                &["exec", "layer.rename", "--params", &rename_params],
            )?;
            psd_mapping.insert(asset_name, layer_id);
        }

        Ok(psd_mapping)
    }

    fn imported_comp_size(&self, ecproj_path: &Path) -> Result<(f64, f64), CompositorDomainError> {
        Self::imported_comp_size_inner(ecproj_path)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftImporter {
    /// Read the imported PSD composition's width/height (the size EffectCraft
    /// created when the PSD was imported as `compositionLayerSizes`).
    ///
    /// The importer places footage layers into the 1080×1920 main comp using
    /// `compute_psd_fit_transform(imported_w, imported_h, 1080, 1920)` — that
    /// same fit is what every other placed element (brush stroke, drag path,
    /// mask-reveal capsule) must use to land in the same comp space. This
    /// helper re-derives it so callers that do not have the import result at
    /// hand can agree with the importer.
    ///
    /// # Errors
    /// Returns [`CompositorDomainError`] when `effectcraft-cli info` cannot be
    /// run or the project carries no non-main composition.
    fn imported_comp_size_inner(ecproj_path: &Path) -> Result<(f64, f64), CompositorDomainError> {
        let info = run_effectcraft(ecproj_path, &["--json", "info"])?;
        let items = info
            .pointer("/project/items")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();
        // The main comp is the 1080×1920 target; the imported PSD comp is the
        // composition item whose size differs from it.
        let imported = items.iter().find(|it| {
            it.get("type").and_then(|v| v.as_str()) == Some("Composition")
                && match it.get("size").and_then(|v| v.as_array()) {
                    Some(s) if s.len() >= 2 => {
                        let w = s[0].as_f64().unwrap_or(1080.0);
                        let h = s[1].as_f64().unwrap_or(1920.0);
                        w != 1080.0 || h != 1920.0
                    }
                    _ => false,
                }
        });
        let imported = imported.ok_or_else(|| {
            CompositorDomainError::Validation(
                "no imported (non-main) composition found in EffectCraft project".to_owned(),
            )
        })?;
        let size = imported.get("size").and_then(|v| v.as_array()).cloned();
        let (w, h) = match size {
            Some(s) if s.len() >= 2 => (
                s[0].as_f64().unwrap_or(1080.0),
                s[1].as_f64().unwrap_or(1920.0),
            ),
            _ => (1080.0, 1920.0),
        };
        Ok((w, h))
    }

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
    /// Restore a PSD layer's anchor/position/scale from an imported
    /// composition using an injectable EffectCraft command executor.
    pub fn set_layer_anchor_from_imported_with<F>(
        imported_comp_id: u64,
        layer_index: usize,
        main_layer_id: u32,
        layer_name: &str,
        mut exec_fn: F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&[&str]) -> Result<serde_json::Value, CompositorDomainError>,
    {
        // Open the imported comp and read its layer ids.
        let open_params = serde_json::json!({ "comp": imported_comp_id }).to_string();
        exec_fn(&["exec", "comp.open", "--params", &open_params]).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "failed to open imported comp {imported_comp_id} for layer \"{layer_name}\" ({main_layer_id}): {e}"
            ))
        })?;
        let info = exec_fn(&["--json", "info"]).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "failed to read info for imported comp {imported_comp_id} (layer \"{layer_name}\"): {e}"
            ))
        })?;
        let active_comp = info.get("activeComp");
        let psd_w = active_comp
            .and_then(|v| v.get("width"))
            .and_then(|v| v.as_f64())
            .unwrap_or(1080.0);
        let psd_h = active_comp
            .and_then(|v| v.get("height"))
            .and_then(|v| v.as_f64())
            .unwrap_or(1920.0);
        let (fit_scale, offset_x, offset_y) =
            crate::utility_effectcraft_canvas::compute_psd_fit_transform(
                psd_w, psd_h, 1080.0, 1920.0,
            );
        let imported_layer_id: u64 = active_comp
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.get(layer_index))
            .and_then(|v| v.get("id"))
            .and_then(|v| v.as_u64())
            .unwrap_or(0);
        if imported_layer_id == 0 {
            // Could not resolve the layer; switch back and bail out.
            exec_fn(&["exec", "comp.open", "--params", "{\"comp\": 1}"]).map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to reopen main comp 1 after unresolved layer {layer_index} (\"{layer_name}\"; active composition may no longer be main comp 1): {e}"
                ))
            })?;
            return Ok(());
        }

        // Read position and anchor via prop.get.
        let pos_params = serde_json::json!({
            "layer": imported_layer_id,
            "path": "transform/position",
        })
        .to_string();
        let pos_res = exec_fn(&["exec", "prop.get", "--params", &pos_params])?;
        let pos_value = pos_res
            .get("result")
            .unwrap_or(&pos_res)
            .get("value")
            .cloned();
        let anc_params = serde_json::json!({
            "layer": imported_layer_id,
            "path": "transform/anchor",
        })
        .to_string();
        let anc_res = exec_fn(&["exec", "prop.get", "--params", &anc_params])?;
        let anc_value = anc_res
            .get("result")
            .unwrap_or(&anc_res)
            .get("value")
            .cloned();

        // Switch back to the main comp.
        exec_fn(&["exec", "comp.open", "--params", "{\"comp\": 1}"]).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "failed to reopen main comp 1 before restoring transform for layer \"{layer_name}\" ({main_layer_id}; active composition may no longer be main comp 1): {e}"
            ))
        })?;

        if let Some(pos) = pos_value {
            let fitted = if let Some(arr) = pos.as_array()
                && arr.len() >= 2
                && let (Some(px), Some(py)) = (arr[0].as_f64(), arr[1].as_f64())
            {
                let pz = arr.get(2).and_then(|v| v.as_f64()).unwrap_or(0.0);
                serde_json::json!([offset_x + px * fit_scale, offset_y + py * fit_scale, pz])
            } else {
                pos
            };
            let params = serde_json::json!({
                "layers": [main_layer_id],
                "prop": "position",
                "value": fitted,
            })
            .to_string();
            exec_fn(&["exec", "layer.setTransform", "--params", &params]).map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to set position transform on layer \"{layer_name}\" ({main_layer_id}): {e}"
                ))
            })?;
        }
        if let Some(anc) = anc_value {
            let params = serde_json::json!({
                "layers": [main_layer_id],
                "prop": "anchor",
                "value": anc,
            })
            .to_string();
            exec_fn(&["exec", "layer.setTransform", "--params", &params]).map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to set anchor transform on layer \"{layer_name}\" ({main_layer_id}): {e}"
                ))
            })?;
        }
        if (fit_scale - 1.0).abs() > 1e-6 {
            let scale_pct = fit_scale * 100.0;
            let params = serde_json::json!({
                "layers": [main_layer_id],
                "prop": "scale",
                "value": [scale_pct, scale_pct, scale_pct],
            })
            .to_string();
            exec_fn(&["exec", "layer.setTransform", "--params", &params]).map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to set scale transform on layer \"{layer_name}\" ({main_layer_id}): {e}"
                ))
            })?;
        }
        Ok(())
    }

    fn set_layer_anchor_from_imported(
        &self,
        ecproj_path: &Path,
        imported_comp_id: u64,
        layer_index: usize,
        main_layer_id: u32,
        layer_name: &str,
    ) -> Result<(), CompositorDomainError> {
        Self::set_layer_anchor_from_imported_with(
            imported_comp_id,
            layer_index,
            main_layer_id,
            layer_name,
            |args| run_effectcraft(ecproj_path, args),
        )
    }

    /// Enable `threeD` and `motionBlur` switches on an imported layer using an
    /// injectable EffectCraft command executor.
    pub fn enable_layer_switches_with<F>(
        layer_id: u32,
        mut exec_fn: F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&str, serde_json::Value) -> Result<serde_json::Value, CompositorDomainError>,
    {
        for switch in ["threeD", "motionBlur"] {
            exec_fn(
                "layer.setSwitch",
                serde_json::json!({
                    "layer": layer_id,
                    "switch": switch,
                    "value": true,
                }),
            )
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to enable {switch} switch on layer {layer_id}: {e}"
                ))
            })?;
        }
        Ok(())
    }

    fn enable_layer_switches(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
    ) -> Result<(), CompositorDomainError> {
        Self::enable_layer_switches_with(layer_id, |cmd, params| {
            let params_str = params.to_string();
            run_effectcraft(ecproj_path, &["exec", cmd, "--params", &params_str])
        })
    }
}
