//! Stateless PSD layer loading and silhouette discovery utility functions.
//!
//! Mirrors `modules/compositor/src/utility_psd_loader.py`. Uses `craft-psd`
//! (`PsdFile::from_bytes` + `layer.rgba8()`) — the same decoder `Scripting`
//! uses — and enforces the two-phase decoded-layer byte budget
//! ([`PSD_EXTRACTION_MAX_BYTES`]).

use std::collections::HashMap;
use std::fs;
use std::path::Path;

use craft_psd::{LayerNode, LayerRecord, PsdFile, Rect};
use image::{GrayImage, Luma, RgbaImage};

use crate::taxonomy_compositor_constant::PSD_EXTRACTION_MAX_BYTES;
use crate::taxonomy_compositor_error::PsdExtractionBudgetError;
use crate::taxonomy_compositor_vo::{RootLayerEntry, RootLayerRecord, RootLayerRecordMap};

/// Load every root-level layer, keyed on the stable Scripting `layer_<id>` token.
///
/// # Errors
///
/// Returns [`PsdExtractionBudgetError`] when the PSD cannot be read or when
/// the visible root-layer pixel budget is exceeded before or after decoding
/// (mirrors the Python two-phase check).
pub fn load_psd_root_layers(
    psd_path: &Path,
    max_bytes: Option<usize>,
) -> Result<RootLayerRecordMap, PsdExtractionBudgetError> {
    let max_bytes = max_bytes.unwrap_or(PSD_EXTRACTION_MAX_BYTES);
    let bytes = fs::read(psd_path).map_err(|err| {
        PsdExtractionBudgetError::new(format!("PSD read failed ({}): {err}", psd_path.display()))
    })?;
    let psd = PsdFile::from_bytes(&bytes).map_err(|err| {
        PsdExtractionBudgetError::new(format!("PSD parse failed ({}): {err}", psd_path.display()))
    })?;

    let mut layers: RootLayerRecordMap = HashMap::with_capacity(psd.layer_tree().len());
    let mut estimated_total: usize = 0;
    let mut decoded_total: usize = 0;

    for (index, node) in psd.layer_tree().iter().enumerate() {
        let Some(record) = psd.layers().get(node.index()) else {
            continue;
        };
        let is_visible = record.is_visible();
        if !is_visible {
            continue;
        }
        let rect = effective_node_rect(&psd, node);
        let left = rect.left.max(0) as u32;
        let top = rect.top.max(0) as u32;
        let right = rect.right.max(rect.left).max(0) as u32;
        let bottom = rect.bottom.max(rect.top).max(0) as u32;
        let width = right.saturating_sub(left);
        let height = bottom.saturating_sub(top);
        let display_name = sanitize_name(&record.name());
        let layer_id = generate_layer_id(record, index, 0);

        let estimate = (width as usize) * (height as usize) * 4;
        estimated_total = estimated_total.saturating_add(estimate);
        if estimated_total > max_bytes {
            return Err(PsdExtractionBudgetError::new(format!(
                "PSD {} exceeds the {max_bytes}-byte decoded-layer budget at visible root layer \
                 '{display_name}' (~{estimated_total} bytes estimated across the layers scanned so far).",
                psd_path.display()
            )));
        }

        let Some(rgba) = decode_node_rgba(&psd, node) else {
            layers.insert(
                layer_id.clone(),
                (
                    (left, top, right, bottom),
                    RootLayerRecord {
                        layer_id,
                        bbox: (left, top, right, bottom),
                        image: RgbaImage::new(0, 0),
                        is_visible: false,
                        display_name,
                    },
                ),
            );
            continue;
        };

        let decoded = rgba.as_raw().len();
        decoded_total = decoded_total.saturating_add(decoded);
        if decoded_total > max_bytes {
            return Err(PsdExtractionBudgetError::new(format!(
                "PSD {} exceeds the {max_bytes}-byte decoded-layer budget at visible root layer \
                 '{display_name}' ({decoded_total} decoded bytes retained so far).",
                psd_path.display()
            )));
        }

        layers.insert(
            layer_id.clone(),
            (
                (left, top, right, bottom),
                RootLayerRecord {
                    layer_id,
                    bbox: (left, top, right, bottom),
                    image: rgba,
                    is_visible: true,
                    display_name,
                },
            ),
        );
    }

    Ok(layers)
}

fn effective_node_rect(psd: &PsdFile, node: &LayerNode) -> Rect {
    let layers = psd.layers();
    match node {
        LayerNode::Layer { index } => layers.get(*index).map(|r| r.rect).unwrap_or(Rect {
            left: 0,
            top: 0,
            right: 0,
            bottom: 0,
        }),
        LayerNode::Group {
            index, children, ..
        } => {
            let mut union: Option<Rect> = None;
            for child in children {
                let child_visible = layers
                    .get(child.index())
                    .is_some_and(LayerRecord::is_visible);
                if !child_visible {
                    continue;
                }
                let r = effective_node_rect(psd, child);
                if r.right > r.left && r.bottom > r.top {
                    union = Some(match union {
                        Some(acc) => Rect {
                            left: acc.left.min(r.left),
                            top: acc.top.min(r.top),
                            right: acc.right.max(r.right),
                            bottom: acc.bottom.max(r.bottom),
                        },
                        None => r,
                    });
                }
            }
            union.unwrap_or_else(|| {
                layers.get(*index).map(|r| r.rect).unwrap_or(Rect {
                    left: 0,
                    top: 0,
                    right: 0,
                    bottom: 0,
                })
            })
        }
    }
}

fn decode_node_rgba(psd: &PsdFile, node: &LayerNode) -> Option<RgbaImage> {
    match node {
        LayerNode::Layer { index } => {
            let layer = psd.layer(*index)?;
            let rgba = layer.rgba8().ok()?;
            RgbaImage::from_raw(rgba.width, rgba.height, rgba.data)
        }
        LayerNode::Group { children, .. } => {
            let rect = effective_node_rect(psd, node);
            let w = (rect.right - rect.left).max(0) as u32;
            let h = (rect.bottom - rect.top).max(0) as u32;
            if w == 0 || h == 0 {
                return None;
            }
            let mut group_img = RgbaImage::new(w, h);
            for child in children {
                let child_visible = psd
                    .layers()
                    .get(child.index())
                    .is_some_and(LayerRecord::is_visible);
                if !child_visible {
                    continue;
                }
                let child_rect = effective_node_rect(psd, child);
                let Some(child_rgba) = decode_node_rgba(psd, child) else {
                    continue;
                };
                let ox = (child_rect.left - rect.left).max(0) as u32;
                let oy = (child_rect.top - rect.top).max(0) as u32;
                image::imageops::overlay(&mut group_img, &child_rgba, i64::from(ox), i64::from(oy));
            }
            Some(group_img)
        }
    }
}

/// Generate the same stable layer id the Scripting stage emits
/// (`layer_<psd-layer-id>` when the document carries a usable numeric id,
/// else `layer_<depth>_<index>`).
#[must_use]
pub fn generate_layer_id(record: &LayerRecord, index: usize, depth: usize) -> String {
    if let Some(lid) = record.layer_id() {
        return format!("layer_{lid}");
    }
    format!("layer_{depth}_{index}")
}

/// Return the null-stripped display name the Scripting stage sanitizes.
#[must_use]
pub fn sanitize_name(raw: &str) -> String {
    raw.chars()
        .filter(|c| !c.is_ascii_control() && *c != '\u{7f}')
        .collect::<String>()
        .trim()
        .to_owned()
}

/// Find the first visible static manifest layer that has a rendered image.
#[must_use]
pub fn find_silhouette_layer<'a>(
    layer_images: &'a RootLayerRecordMap,
    manifest_layers: &[serde_json::Value],
) -> Option<&'a RootLayerEntry> {
    for layer in manifest_layers {
        let animation_type = layer
            .get("animation_type")
            .and_then(serde_json::Value::as_str)
            .unwrap_or("none")
            .to_lowercase();
        if animation_type != "none" {
            continue;
        }
        if layer.get("visible").and_then(serde_json::Value::as_bool) == Some(false) {
            continue;
        }
        let layer_id = layer
            .get("id")
            .and_then(serde_json::Value::as_str)
            .unwrap_or("");
        let Some(record) = layer_images.get(layer_id) else {
            continue;
        };
        if !record.1.is_visible {
            continue;
        }
        return Some(record);
    }
    None
}

/// Rasterize the FX clip sidecar mask: 255 inside the clip box, 0 outside.
///
/// The mask is sized to the union of every extracted layer's bounding box so
/// the clip box and layer rasters register in one coordinate space.
pub fn write_fx_clip_sidecar(
    path: &Path,
    clip_bbox: (u32, u32, u32, u32),
    layer_images: &RootLayerRecordMap,
) -> Result<(), crate::taxonomy_compositor_error::CompositorDomainError> {
    if layer_images.is_empty() {
        return Ok(());
    }
    let (union_left, union_top, union_right, union_bottom) = layer_images.values().fold(
        (u32::MAX, u32::MAX, 0u32, 0u32),
        |(l, t, r, b), ((l2, t2, r2, b2), _)| (l.min(*l2), t.min(*t2), r.max(*r2), b.max(*b2)),
    );
    if union_left >= union_right || union_top >= union_bottom {
        return Ok(());
    }
    let width = union_right - union_left;
    let height = union_bottom - union_top;
    let mut mask = GrayImage::new(width, height);

    let (clip_left, clip_top, clip_right, clip_bottom) = clip_bbox;
    let x0 = clip_left.saturating_sub(union_left);
    let y0 = clip_top.saturating_sub(union_top);
    let x1 = width.min(clip_right.saturating_sub(union_left));
    let y1 = height.min(clip_bottom.saturating_sub(union_top));
    if x1 > x0 && y1 > y0 {
        for y in y0..y1 {
            for x in x0..x1 {
                mask.put_pixel(x, y, Luma([255]));
            }
        }
    }

    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }
    mask.save(path).map_err(|err| {
        crate::taxonomy_compositor_error::CompositorDomainError::Io(err.to_string())
    })?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sanitize_name_strips_control_chars() {
        assert_eq!(sanitize_name("a\tb\0c"), "abc");
    }

    #[test]
    fn fx_clip_sidecar_writes_mask() {
        let layer = RootLayerRecord {
            layer_id: "layer_0".to_owned(),
            bbox: (0, 0, 100, 100),
            image: RgbaImage::new(100, 100),
            is_visible: true,
            display_name: "bg".to_owned(),
        };
        let mut layer_images = HashMap::new();
        layer_images.insert("layer_0".to_owned(), ((0, 0, 100, 100), layer));
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("fx-clip.png");
        write_fx_clip_sidecar(&path, (10, 10, 90, 90), &layer_images).unwrap();
        assert!(path.exists());
    }
}
