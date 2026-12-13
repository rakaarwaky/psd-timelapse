//! PSD reader capability backed by `craft-psd` for the active Scripting pipeline.

use std::collections::VecDeque;
use std::fs;
use std::path::Path;
use std::str::FromStr;
use std::sync::{Arc, Mutex};
use std::time::UNIX_EPOCH;

use craft_psd::{BlendMode as CraftBlendMode, LayerNode, LayerRecord, PsdFile, Rect};
use psd_shared::taxonomy_common_vo::{BlendMode, Bounds, Opacity};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::utility_common_layer_name::is_fx_layer;
use tracing::{debug, warn};

use crate::contract_scripting_protocol::IPsdInputProtocol;
use crate::taxonomy_scripting_constant::PSD_OBJECT_CACHE_MAX_SIZE;
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{LayerId, LayerVO, PsdInfoVO, PsdLayerDataVO, ZLayer};
use crate::utility_scripting_geometry::{
    exceeds_raster_budget, extract_bbox, oriented_extent_from_alpha, sanitize_name,
    tight_content_bbox_from_alpha,
};

type CacheKey = (String, u128);

// ─── Block 1: Module Declaration ────────────────────────────────────────────

#[derive(Debug, Default)]
struct PsdCache {
    entries: VecDeque<(CacheKey, Arc<PsdFile>)>,
}

/// Read PSD metadata and ordered top-level visual layers via `craft-psd` (FR-SCRIPTING-001).
#[derive(Debug, Default)]
pub struct CapabilitiesCraftPsdAdapter {
    cache: Mutex<PsdCache>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IPsdInputProtocol for CapabilitiesCraftPsdAdapter {
    fn validate_psd(&self, file_path: &PsdFilePathVO) -> Result<(), ScriptingError> {
        let _ = self.open_or_err(&file_path.value)?;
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
        let dtos = self.load_top_level_dtos(&file_path.value)?;
        let total = dtos.len();
        Ok(dtos
            .iter()
            .enumerate()
            .map(|(index, dto)| Self::layer_vo_for_dto(dto, index, total))
            .collect())
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl PsdCache {
    fn get(&self, key: &CacheKey) -> Option<Arc<PsdFile>> {
        self.entries
            .iter()
            .find(|(k, _)| k == key)
            .map(|(_, file)| Arc::clone(file))
    }

    fn insert(&mut self, key: CacheKey, file: Arc<PsdFile>) {
        self.entries.retain(|(k, _)| k != &key);
        self.entries.push_back((key, file));
        while self.entries.len() > PSD_OBJECT_CACHE_MAX_SIZE {
            self.entries.pop_front();
        }
    }
}

impl CapabilitiesCraftPsdAdapter {
    /// Create a fresh adapter with an empty per-instance document cache.
    #[must_use]
    pub fn new() -> Self {
        Self {
            cache: Mutex::new(PsdCache::default()),
        }
    }

    fn blend_mode_key(mode: CraftBlendMode) -> &'static str {
        match mode {
            CraftBlendMode::Normal => "normal",
            CraftBlendMode::Multiply => "multiply",
            CraftBlendMode::ColorBurn => "color_burn",
            CraftBlendMode::Screen => "screen",
            CraftBlendMode::Overlay => "overlay",
            other => {
                let raw = other.key();
                let tag = String::from_utf8_lossy(&raw);
                warn!("blend tag '{}' not in table, defaulting to normal", tag);
                "normal"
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

    fn layer_vo_for_dto(dto: &PsdLayerDataVO, index: usize, num_layers: usize) -> LayerVO {
        let blend_mode = BlendMode::from_str(&dto.blend_mode_key).unwrap_or(BlendMode::Normal);
        LayerVO {
            layer_id: LayerId::new(dto.layer_id.clone()),
            name: dto.name.clone(),
            z_layer: Self::z_layer_for_index(index, num_layers),
            bounds: Bounds {
                x: f64::from(dto.content_left),
                y: f64::from(dto.content_top),
                width: f64::from(dto.content_width),
                height: f64::from(dto.content_height),
                angle_degrees: dto.oriented_angle,
            },
            opacity: Opacity::new(f64::from(dto.opacity) / 255.0),
            is_visible: dto.is_visible,
            blend_mode,
            mask_texture_path: dto.mask_texture_path.clone(),
        }
    }

    fn file_mtime_nanos(path: &Path) -> u128 {
        fs::metadata(path)
            .and_then(|meta| meta.modified())
            .ok()
            .and_then(|modified| modified.duration_since(UNIX_EPOCH).ok())
            .map_or(0, |duration| duration.as_nanos())
    }

    fn open_or_err(&self, path_str: &str) -> Result<Arc<PsdFile>, ScriptingError> {
        let path = Path::new(path_str);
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
        guard.insert(key, Arc::clone(&arc));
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
                Self::accumulate_group_rect(layers, children, &mut union);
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
        union: &mut Option<Rect>,
    ) {
        for child in children {
            match child {
                LayerNode::Layer { index } => {
                    if let Some(rec) = layers.get(*index)
                        && !rec.rect.is_empty()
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
                    children: nested, ..
                } => {
                    Self::accumulate_group_rect(layers, nested, union);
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
        if exceeds_raster_budget(i64::from(width), i64::from(height)) {
            return None;
        }
        let layer = psd.layer(*index)?;
        let rgba = layer.rgba8().ok()?;
        let mut alpha: Vec<u8> = rgba
            .data
            .as_chunks::<4>()
            .0
            .iter()
            .map(|pixel| pixel[3])
            .collect();

        if let Some(mask) = layer.record.layer_mask()
            && !mask.disabled()
            && let Some(Ok(mask_img)) = layer.user_mask()
        {
            let lw = rgba.width as usize;
            let lh = rgba.height as usize;
            let mw = mask_img.width as i32;
            let mh = mask_img.height as i32;
            for row in 0..lh {
                let doc_y = rgba.top.saturating_add(row as i32);
                let my = doc_y.saturating_sub(mask_img.top);
                for col in 0..lw {
                    let doc_x = rgba.left.saturating_add(col as i32);
                    let mx = doc_x.saturating_sub(mask_img.left);
                    let mask_val = if mx >= 0 && mx < mw && my >= 0 && my < mh {
                        mask_img
                            .data
                            .get((my as usize) * (mask_img.width as usize) + (mx as usize))
                            .copied()
                            .unwrap_or(mask_img.default_value)
                    } else {
                        mask_img.default_value
                    };
                    let idx = row * lw + col;
                    if let Some(slot) = alpha.get_mut(idx) {
                        *slot = ((u16::from(*slot) * u16::from(mask_val) + 127) / 255) as u8;
                    }
                }
            }
        }

        Some(alpha)
    }

    fn mask_texture_path(
        record: &LayerRecord,
        sanitized_name: &str,
        layer_id: &str,
    ) -> Option<String> {
        let check_name = if sanitized_name.is_empty() {
            format!("Layer_{layer_id}")
        } else {
            sanitized_name.to_owned()
        };
        if !is_fx_layer(&check_name) {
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

    fn load_top_level_dtos(&self, path_str: &str) -> Result<Vec<PsdLayerDataVO>, ScriptingError> {
        let psd = self.open_or_err(path_str)?;
        let tree = psd.layer_tree();
        let layers = psd.layers();
        let mut dtos = Vec::with_capacity(tree.len());

        for (index, node) in tree.iter().enumerate() {
            let Some(record) = layers.get(node.index()) else {
                continue;
            };
            let raw_name = record.name();
            debug!("Parsed layer {}/{}: {}", index, tree.len(), raw_name);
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
                    "Layer '{label}' has no usable bounds (bbox={bbox:?}); cannot continue."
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

            let (mut oriented_major, mut oriented_minor, mut oriented_angle) = match alpha
                .as_deref()
            {
                Some(plane) => oriented_extent_from_alpha(width as usize, height as usize, plane),
                None => (0.0, 0.0, 0.0),
            };
            if oriented_major == 0.0 || oriented_minor == 0.0 {
                oriented_major = f64::from(content_width);
                oriented_minor = f64::from(content_height);
                oriented_angle = 0.0;
            }

            let sanitized = sanitize_name(&raw_name);
            let display_name = if sanitized.is_empty() {
                format!("Layer_{layer_id}")
            } else {
                sanitized.clone()
            };

            dtos.push(PsdLayerDataVO {
                name: display_name,
                layer_id: layer_id.clone(),
                is_visible: record.is_visible(),
                left,
                top,
                width,
                height,
                opacity: record.opacity,
                blend_mode_key: Self::blend_mode_key(record.blend_mode).to_owned(),
                parent_id: None,
                is_group: node.is_group(),
                depth: 0,
                content_left,
                content_top,
                content_width,
                content_height,
                oriented_major,
                oriented_minor,
                oriented_angle,
                mask_texture_path: Self::mask_texture_path(record, &sanitized, &layer_id),
            });
        }

        Ok(dtos)
    }
}
