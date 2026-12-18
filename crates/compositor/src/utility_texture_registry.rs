//! In-memory texture registry for compositor-generated scene planes.
//!
//! Mirrors `modules/compositor/src/utility_texture_registry.py`. Utilities
//! here are stateless (AES404): callers own the
//! [`ByteBoundedLru`] cache and pass it by reference, so no process-global
//! mutable state is held. Bounded by the caller with
//! [`TEXTURE_STORE_MAX_BYTES`] and [`TEXTURE_STORE_LIMIT`] entries.

use image::RgbaImage;

use crate::taxonomy_compositor_cache_vo::ByteBoundedLru;
use crate::taxonomy_compositor_scene_vo::SceneLayer;

/// Create an empty texture store bounded at the canonical
/// [`crate::taxonomy_compositor_constant::TEXTURE_STORE_LIMIT`] entry and
/// [`crate::taxonomy_compositor_constant::TEXTURE_STORE_MAX_BYTES`] byte budgets.
#[must_use]
pub fn new_texture_store() -> ByteBoundedLru<String, RgbaImage> {
    use crate::taxonomy_compositor_constant::{TEXTURE_STORE_LIMIT, TEXTURE_STORE_MAX_BYTES};
    ByteBoundedLru::new(TEXTURE_STORE_LIMIT, TEXTURE_STORE_MAX_BYTES, entry_bytes)
}

fn entry_bytes(image: &RgbaImage) -> usize {
    image.as_raw().len()
}

/// Register one rendered frame texture under its virtual path.
pub fn store_texture(
    store: &mut ByteBoundedLru<String, RgbaImage>,
    path_str: &str,
    image: &RgbaImage,
) {
    store.store(path_str.to_owned(), image.clone());
}

/// Return a stored texture COPY, or `None` when absent.
#[must_use]
pub fn peek_texture(
    store: &mut ByteBoundedLru<String, RgbaImage>,
    path_str: &str,
) -> Option<RgbaImage> {
    store.lookup(&path_str.to_owned())
}

/// Attach registry pixels inline so scene frames are self-contained.
///
/// A layer whose texture was evicted from the in-memory store falls back to
/// re-reading its PNG from `texture_path` on disk.
#[must_use]
pub fn with_inline_pixels(
    store: &mut ByteBoundedLru<String, RgbaImage>,
    layers: &[SceneLayer],
) -> Vec<SceneLayer> {
    let mut resolved = Vec::with_capacity(layers.len());
    for layer in layers {
        if layer.pixels_ref().is_none() && !layer.texture_path.is_empty() {
            let pixels = peek_texture(store, &layer.texture_path).or_else(|| {
                image::open(std::path::Path::new(&layer.texture_path))
                    .ok()
                    .map(|img| img.to_rgba8())
            });
            if let Some(pixels) = pixels {
                let mut copy = layer.clone();
                copy.shared_image_data = Some(std::sync::Arc::new(pixels));
                resolved.push(copy);
                continue;
            }
        }
        resolved.push(layer.clone());
    }
    resolved
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn texture_round_trips_through_registry() {
        let mut store = new_texture_store();
        let image = RgbaImage::from_fn(4, 4, |_, _| image::Rgba([255, 0, 0, 255]));
        store_texture(&mut store, "test-texture.png", &image);
        let peeked = peek_texture(&mut store, "test-texture.png").expect("stored texture");
        assert_eq!(peeked.dimensions(), (4, 4));
    }

    #[test]
    fn missing_texture_returns_none() {
        let mut store = new_texture_store();
        assert!(peek_texture(&mut store, "no-such-texture.png").is_none());
    }
}
