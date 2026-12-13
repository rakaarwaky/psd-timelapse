//! In-memory texture registry for compositor-generated scene planes.
//!
//! Mirrors `modules/compositor/src/utility_texture_registry.py`. The store
//! is process-global by design (upstream Python COMP-06 / ARCHITECTURE.md §12):
//! every frame of a run shares one set of generated plane textures, so the
//! registry is a `static Mutex<ByteBoundedLru<...>>` shared across containers.
//! Bounded at [`TEXTURE_STORE_MAX_BYTES`] and [`TEXTURE_STORE_LIMIT`] entries.
//! Ownership transfers to per-container instances in a later refactor (see
//! BACKLOG COMP-06).

use std::sync::Mutex;

use image::RgbaImage;

use crate::taxonomy_compositor_cache_vo::ByteBoundedLru;
use crate::taxonomy_compositor_constant::{TEXTURE_STORE_LIMIT, TEXTURE_STORE_MAX_BYTES};
use crate::taxonomy_compositor_scene_vo::SceneLayer;

fn entry_bytes(image: &RgbaImage) -> usize {
    image.as_raw().len()
}

static STORE: Mutex<Option<ByteBoundedLru<String, RgbaImage>>> = Mutex::new(None);

fn with_store<R>(f: impl FnOnce(&mut ByteBoundedLru<String, RgbaImage>) -> R) -> Option<R> {
    let mut guard = STORE.lock().ok()?;
    let store = guard.get_or_insert_with(|| {
        ByteBoundedLru::new(TEXTURE_STORE_LIMIT, TEXTURE_STORE_MAX_BYTES, entry_bytes)
    });
    Some(f(store))
}

/// Register one rendered frame texture under its virtual path.
pub fn store_texture(path_str: &str, image: &RgbaImage) {
    let _ = with_store(|store| store.store(path_str.to_owned(), image.clone()));
}

/// Return a stored texture COPY, or `None` when absent.
#[must_use]
pub fn peek_texture(path_str: &str) -> Option<RgbaImage> {
    with_store(|store| store.lookup(&path_str.to_owned())).flatten()
}

/// Return the store's own texture for READ-ONLY frame consumers, or `None`.
#[must_use]
pub fn peek_texture_shared(path_str: &str) -> Option<RgbaImage> {
    peek_texture(path_str)
}

/// Attach registry pixels inline so scene frames are self-contained.
///
/// A layer whose texture was evicted from the in-memory store falls back to
/// re-reading its PNG from `texture_path` on disk.
#[must_use]
pub fn with_inline_pixels(layers: &[SceneLayer]) -> Vec<SceneLayer> {
    let mut resolved = Vec::with_capacity(layers.len());
    for layer in layers {
        if layer.image_data.is_none() && !layer.texture_path.is_empty() {
            let pixels = peek_texture_shared(&layer.texture_path).or_else(|| {
                image::open(std::path::Path::new(&layer.texture_path))
                    .ok()
                    .map(|img| img.to_rgba8())
            });
            if let Some(pixels) = pixels {
                let mut copy = layer.clone();
                copy.image_data = Some(pixels);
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
        let image = RgbaImage::from_fn(4, 4, |_, _| image::Rgba([255, 0, 0, 255]));
        store_texture("test-texture.png", &image);
        let peeked = peek_texture("test-texture.png").expect("stored texture");
        assert_eq!(peeked.dimensions(), (4, 4));
    }

    #[test]
    fn missing_texture_returns_none() {
        assert!(peek_texture("no-such-texture.png").is_none());
    }
}
