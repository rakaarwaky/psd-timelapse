//! PSD reader capability backed by `craft-psd` for the active Scripting pipeline.

use std::collections::VecDeque;
use std::fs;
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::time::UNIX_EPOCH;

use craft_psd::{BlendMode as CraftBlendMode, LayerNode, LayerRecord, PsdFile, Rect};
use psd_shared::taxonomy_common_vo::{BlendMode, Bounds, Opacity};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::utility_common_layer_name::is_fx_layer;
use tracing::{debug, warn};

use crate::contract_scripting_protocol::IPsdInputProtocol;
use crate::taxonomy_scripting_constant::{
    MAX_PSD_FILE_BYTES, PSD_OBJECT_CACHE_MAX_BYTES, PSD_OBJECT_CACHE_MAX_SIZE,
};
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{LayerId, LayerVO, PsdInfoVO, ZLayer};
use crate::utility_scripting_geometry::{
    exceeds_raster_budget, extract_bbox, oriented_extent_from_alpha, tight_content_bbox_from_alpha,
};
use psd_shared::taxonomy_common_vo::sanitize_name;

type CacheKey = (String, u128);

// ─── Block 1: Module Declaration ────────────────────────────────────────────

#[derive(Debug, Default)]
struct PsdCache {
    /// Each entry carries its source file size so eviction can honor a total
    /// byte budget, not just a document count (BE-S4-002).
    entries: VecDeque<(CacheKey, Arc<PsdFile>, u64)>,
    total_bytes: u64,
}

/// Read PSD metadata and ordered top-level visual layers via `craft-psd` (FR-SCRIPTING-001).
#[derive(Debug, Default)]
pub struct CapabilitiesPsdAdapter {
    cache: Mutex<PsdCache>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IPsdInputProtocol for CapabilitiesPsdAdapter {
    fn validate_psd(&self, file_path: &PsdFilePathVO) -> Result<(), ScriptingError> {
        let psd = self.open_or_err(&file_path.value)?;
        if psd.layer_tree().is_empty() {
            return Err(ScriptingError::psd_validation(format!(
                "PSD contains no usable layers: {}",
                file_path.value
            )));
        }
        Ok(())
    }

    fn get_psd_info(&self, file_path: &PsdFilePathVO) -> Result<PsdInfoVO, ScriptingError> {
        let psd = self.open_or_err(&file_path.value)?;
        let tree = psd.layer_tree();
        let top_level_count = tree.len();
        let layer_count: usize = tree.iter().map(LayerNode::count).sum();
        Ok(PsdInfoVO {
            has_layers: layer_count > 0,
            width: i64::from(psd.header.width),
            height: i64::from(psd.header.height),
            layer_count,
            top_level_count,
        })
    }

    fn load_psd_for_input(
        &self,
        file_path: &PsdFilePathVO,
    ) -> Result<Vec<LayerVO>, ScriptingError> {
        let path_str = &file_path.value;
        let psd = self.open_or_err(path_str)?;
        let tree = psd.layer_tree();
        let layers = psd.layers();
        let total = tree.len();
        let mut result = Vec::with_capacity(total);

        for (index, node) in tree.iter().enumerate() {
            let Some(record) = layers.get(node.index()) else {
                continue;
            };
            let raw_name = record.name();
            debug!("Parsed layer {}/{}: {}", index, total, raw_name);
            let layer_id = Self::generate_layer_id(record, index, 0);
            let bbox = Self::effective_node_rect(&psd, node);
            let (left, top, width, height) = extract_bbox(bbox);
            if width == 0 || height == 0 {
                let label = if raw_name.is_empty() {
                    layer_id.as_str()
                } else {
                    raw_name.as_str()
                };
                return Err(ScriptingError::psd_validation(format!(
                    "Layer '{label}' in '{path_str}' has empty bounds ({width}x{height}); remove or rasterize empty layers before rendering."
                )));
            }

            let alpha = Self::extract_layer_alpha(&psd, node, width, height);
            let (mut content_left, mut content_top, mut content_width, mut content_height) =
                match alpha.as_deref() {
                    Some(plane) => tight_content_bbox_from_alpha(
                        left,
                        top,
                        width as usize,
                        height as usize,
                        plane,
                    ),
                    None => (0, 0, 0, 0),
                };
            if content_width == 0 || content_height == 0 {
                content_left = left;
                content_top = top;
                content_width = width;
                content_height = height;
            }

            let (oriented_major, oriented_minor, mut oriented_angle) = match alpha.as_deref() {
                Some(plane) => oriented_extent_from_alpha(width as usize, height as usize, plane),
                None => (0.0, 0.0, 0.0),
            };
            if oriented_major == 0.0 || oriented_minor == 0.0 {
                oriented_angle = 0.0;
            }

            let sanitized = sanitize_name(&raw_name);
            let display_name = if sanitized.is_empty() {
                format!("Layer_{layer_id}")
            } else {
                sanitized
            };
            let mask_texture_path = Self::mask_texture_path(record, &display_name, &layer_id);

            result.push(LayerVO {
                layer_id: LayerId::new(layer_id),
                name: display_name,
                z_layer: Self::z_layer_for_index(index, total),
                bounds: Bounds {
                    x: f64::from(content_left),
                    y: f64::from(content_top),
                    width: f64::from(content_width),
                    height: f64::from(content_height),
                    angle_degrees: oriented_angle,
                },
                opacity: Opacity::new(f64::from(record.opacity) / 255.0),
                is_visible: record.is_visible(),
                blend_mode: Self::blend_mode_from_craft(record.blend_mode),
                mask_texture_path,
            });
        }

        Ok(result)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl PsdCache {
    fn get(&self, key: &CacheKey) -> Option<Arc<PsdFile>> {
        self.entries
            .iter()
            .find(|(k, _, _)| k == key)
            .map(|(_, file, _)| Arc::clone(file))
    }

    fn insert(&mut self, key: CacheKey, file: Arc<PsdFile>, bytes: u64) {
        self.entries.retain(|(k, _, b)| {
            if k == &key {
                self.total_bytes = self.total_bytes.saturating_sub(*b);
                false
            } else {
                true
            }
        });
        self.entries.push_back((key, file, bytes));
        self.total_bytes = self.total_bytes.saturating_add(bytes);
        // Evict oldest entries until both the count and byte budgets hold;
        // always retain at least the most recent document.
        while self.entries.len() > 1
            && (self.entries.len() > PSD_OBJECT_CACHE_MAX_SIZE
                || self.total_bytes > PSD_OBJECT_CACHE_MAX_BYTES)
        {
            if let Some((_, _, b)) = self.entries.pop_front() {
                self.total_bytes = self.total_bytes.saturating_sub(b);
            }
        }
    }
}

impl CapabilitiesPsdAdapter {
    /// Create a fresh adapter with an empty per-instance document cache.
    #[must_use]
    pub fn new() -> Self {
        Self {
            cache: Mutex::new(PsdCache::default()),
        }
    }

    fn blend_mode_from_craft(mode: CraftBlendMode) -> BlendMode {
        match mode {
            CraftBlendMode::Normal => BlendMode::Normal,
            CraftBlendMode::Multiply => BlendMode::Multiply,
            CraftBlendMode::ColorBurn => BlendMode::ColorBurn,
            CraftBlendMode::Screen => BlendMode::Screen,
            CraftBlendMode::Overlay => BlendMode::Overlay,
            other => {
                let raw = other.key();
                let tag = String::from_utf8_lossy(&raw);
                warn!("blend tag '{}' not in table, defaulting to normal", tag);
                BlendMode::Normal
            }
        }
    }

    fn z_layer_for_index(index: usize, num_layers: usize) -> ZLayer {
        if num_layers == 1 || index == 0 {
            return ZLayer::Bottom;
        }
        if index + 1 == num_layers {
            return ZLayer::Topmost;
        }
        ZLayer::Middle
    }

    fn file_mtime_nanos(path: &Path) -> u128 {
        fs::metadata(path)
            .and_then(|meta| meta.modified())
            .ok()
            .and_then(|modified| modified.duration_since(UNIX_EPOCH).ok())
            .map_or(0, |duration| duration.as_nanos())
    }

    fn open_or_err(&self, path_str: &str) -> Result<Arc<PsdFile>, ScriptingError> {
        if path_str.trim().is_empty() {
            return Err(ScriptingError::psd_validation(
                "PSD file path cannot be empty",
            ));
        }
        let path = Path::new(path_str);
        if path.is_dir() {
            return Err(ScriptingError::psd_validation(format!(
                "Expected a .psd file, got a directory: {path_str}"
            )));
        }
        if !path.is_file() {
            return Err(ScriptingError::file_not_found(path_str));
        }
        if !path_str.to_ascii_lowercase().ends_with(".psd") {
            return Err(ScriptingError::psd_validation(format!(
                "Unsupported file extension. Only .psd is supported: {path_str}"
            )));
        }

        let key = (path_str.to_owned(), Self::file_mtime_nanos(path));
        {
            let guard = self
                .cache
                .lock()
                .unwrap_or_else(|poisoned| poisoned.into_inner());
            if let Some(cached) = guard.get(&key) {
                return Ok(cached);
            }
        }

        // Fail fast on oversized inputs before the full read/decode (BE-S4-002).
        let size = fs::metadata(path).map(|m| m.len()).unwrap_or(0);
        if size > MAX_PSD_FILE_BYTES {
            return Err(ScriptingError::psd_validation(format!(
                "PSD input too large ({size} bytes > {MAX_PSD_FILE_BYTES} bytes): {path_str}"
            )));
        }

        let bytes = fs::read(path).map_err(|error| {
            ScriptingError::psd_parse(format!("Failed to read PSD input '{path_str}': {error}"))
        })?;
        let psd = PsdFile::from_bytes(&bytes).map_err(|error| {
            ScriptingError::psd_parse(format!(
                "Invalid or corrupt PSD input: {path_str} ({error})"
            ))
        })?;
        let arc = Arc::new(psd);

        let mut guard = self
            .cache
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        guard.insert(key, Arc::clone(&arc), size);
        Ok(arc)
    }

    fn effective_node_rect(psd: &PsdFile, node: &LayerNode) -> Option<(i32, i32, i32, i32)> {
        let layers = psd.layers();
        match node {
            LayerNode::Layer { index } => layers
                .get(*index)
                .map(|rec| (rec.rect.left, rec.rect.top, rec.rect.right, rec.rect.bottom)),
            LayerNode::Group {
                index, children, ..
            } => {
                let mut union: Option<Rect> = None;
                Self::accumulate_group_rect(layers, children, true, &mut union);
                if union.is_none() {
                    Self::accumulate_group_rect(layers, children, false, &mut union);
                }
                if let Some(rect) = union {
                    return Some((rect.left, rect.top, rect.right, rect.bottom));
                }
                layers
                    .get(*index)
                    .map(|rec| (rec.rect.left, rec.rect.top, rec.rect.right, rec.rect.bottom))
            }
        }
    }

    fn accumulate_group_rect(
        layers: &[LayerRecord],
        children: &[LayerNode],
        visible_only: bool,
        union: &mut Option<Rect>,
    ) {
        for child in children {
            match child {
                LayerNode::Layer { index } => {
                    if let Some(rec) = layers.get(*index)
                        && !rec.rect.is_empty()
                        && (!visible_only || rec.is_visible())
                    {
                        *union = Some(match *union {
                            Some(acc) => Rect {
                                left: acc.left.min(rec.rect.left),
                                top: acc.top.min(rec.rect.top),
                                right: acc.right.max(rec.rect.right),
                                bottom: acc.bottom.max(rec.rect.bottom),
                            },
                            None => rec.rect,
                        });
                    }
                }
                LayerNode::Group {
                    index,
                    children: nested,
                    ..
                } => {
                    if visible_only && layers.get(*index).is_some_and(|rec| !rec.is_visible()) {
                        continue;
                    }
                    Self::accumulate_group_rect(layers, nested, visible_only, union);
                }
            }
        }
    }

    fn extract_layer_alpha(
        psd: &PsdFile,
        node: &LayerNode,
        width: i32,
        height: i32,
    ) -> Option<Vec<u8>> {
        let LayerNode::Layer { index } = node else {
            return None;
        };
        if width <= 0 || height <= 0 || exceeds_raster_budget(i64::from(width), i64::from(height)) {
            return None;
        }
        let layer = psd.layer(*index)?;
        let rgba = layer.rgba8().ok()?;
        if rgba.width != width as u32 || rgba.height != height as u32 {
            return None;
        }
        // Matches Python `psd-tools` `layer.topil()` alpha extraction: uses the
        // layer's own RGBA8 alpha channel without applying user masks.
        let alpha: Vec<u8> = rgba
            .data
            .as_chunks::<4>()
            .0
            .iter()
            .map(|pixel| pixel[3])
            .collect();

        Some(alpha)
    }

    fn mask_texture_path(
        record: &LayerRecord,
        display_name: &str,
        layer_id: &str,
    ) -> Option<String> {
        if !is_fx_layer(display_name) {
            return None;
        }
        let mask = record.layer_mask()?;
        if mask.disabled() || mask.real.is_none() {
            return None;
        }
        Some(format!("{layer_id}-mask.png"))
    }

    fn generate_layer_id(record: &LayerRecord, index: usize, depth: usize) -> String {
        if let Some(lid) = record.layer_id() {
            return format!("layer_{lid}");
        }
        format!("layer_{depth}_{index}")
    }
}
