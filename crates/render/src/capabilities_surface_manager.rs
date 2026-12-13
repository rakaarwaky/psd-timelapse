//! Surface manager capability for texture resolution and byte-bounded LRU caching.
//!
//! Mirrors `modules/renderer/src/capabilities_surface_manager.py`.

use std::num::NonZeroUsize;
use std::path::Path;
use std::sync::Mutex;

use lru::LruCache;
use psd_compositor::taxonomy_compositor_constant::{TEXTURE_STORE_LIMIT, TEXTURE_STORE_MAX_BYTES};
use psd_compositor::taxonomy_compositor_scene_vo::{SceneLayer, SurfaceImageResolver};

use crate::contract_renderer_protocol::ISurfaceManagerProtocol;
use crate::taxonomy_renderer_constant::MAX_TEXTURE_PIXELS;
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{
    SurfaceHandleVO, blank_texture, layer_cache_key, resolve_layer_pixels,
};

// ─── Block 1: Module Declaration ───

struct CachedSurface {
    image: image::RgbaImage,
    bytes: usize,
}

struct SurfaceCacheInner {
    entries: LruCache<String, CachedSurface>,
    total_bytes: usize,
    max_entries: usize,
}

/// Resolve layer textures into RGBA pixels with a byte-bounded LRU surface cache.
pub struct CapabilitiesSurfaceManager {
    cache: Mutex<SurfaceCacheInner>,
}

// ─── Block 2: Module Contract ───

impl ISurfaceManagerProtocol for CapabilitiesSurfaceManager {
    fn resolve_layer_image(&self, layer: &SceneLayer) -> image::RgbaImage {
        let key = layer_cache_key(layer);
        if let Some(ref k) = key
            && let Ok(mut guard) = self.cache.lock()
            && let Some(hit) = guard.get(k)
        {
            return hit;
        }

        if let Some((w, h)) = Self::oversized_source(layer) {
            tracing::warn!(
                layer_id = %layer.layer_id,
                width = w,
                height = h,
                "texture rejected oversized"
            );
            return blank_texture();
        }

        let resolved = match resolve_layer_pixels(layer) {
            Ok(img) => img,
            Err(err) => {
                tracing::warn!(
                    layer_id = %layer.layer_id,
                    error = %err,
                    "texture decode failed"
                );
                return blank_texture();
            }
        };

        if let Some(k) = key
            && let Ok(mut guard) = self.cache.lock()
        {
            guard.put(k, resolved.clone());
        }
        resolved
    }

    fn surface_handle(&self, layer: &SceneLayer) -> Result<SurfaceHandleVO, RendererError> {
        let key = layer_cache_key(layer);
        let img = ISurfaceManagerProtocol::resolve_layer_image(self, layer);
        let cached = match (&key, self.cache.lock()) {
            (Some(k), Ok(guard)) => guard.contains(k),
            _ => false,
        };
        let handle_key = key.unwrap_or_else(|| layer.layer_id.clone());
        SurfaceHandleVO::new(
            handle_key,
            img.width() as usize,
            img.height() as usize,
            cached,
        )
    }

    fn release(&self) {
        if let Ok(mut guard) = self.cache.lock() {
            guard.clear();
        }
    }
}

impl SurfaceImageResolver for CapabilitiesSurfaceManager {
    fn resolve_layer_image(&self, layer: &SceneLayer) -> image::RgbaImage {
        <Self as ISurfaceManagerProtocol>::resolve_layer_image(self, layer)
    }
}

// ─── Block 3: Module Helpers ───

impl Default for CapabilitiesSurfaceManager {
    fn default() -> Self {
        Self::new(TEXTURE_STORE_LIMIT)
    }
}

impl CapabilitiesSurfaceManager {
    /// Create a surface manager with the given maximum entry count.
    #[must_use]
    pub fn new(cache_limit: usize) -> Self {
        Self {
            cache: Mutex::new(SurfaceCacheInner::new(cache_limit)),
        }
    }

    /// Return current cached entry count and total bytes (for diagnostics/tests).
    #[must_use]
    pub fn cache_stats(&self) -> (usize, usize) {
        match self.cache.lock() {
            Ok(guard) => (guard.entries.len(), guard.total_bytes),
            Err(_) => (0, 0),
        }
    }

    fn probe_header(path: &str) -> Option<(u32, u32)> {
        let reader = image::ImageReader::open(Path::new(path)).ok()?;
        reader.into_dimensions().ok()
    }

    fn oversized_source(layer: &SceneLayer) -> Option<(u32, u32)> {
        let mut sizes = Vec::new();
        if let Some(ref inline) = layer.image_data {
            sizes.push(inline.dimensions());
        } else if !layer.texture_path.is_empty()
            && let Some(dims) = Self::probe_header(&layer.texture_path)
        {
            sizes.push(dims);
        }
        if let Some(ref mask_path) = layer.mask_texture_path
            && !mask_path.is_empty()
            && let Some(dims) = Self::probe_header(mask_path)
        {
            sizes.push(dims);
        }
        for (w, h) in sizes {
            let pixels = (w as usize).saturating_mul(h as usize);
            if pixels > MAX_TEXTURE_PIXELS {
                return Some((w, h));
            }
        }
        None
    }
}

impl SurfaceCacheInner {
    fn new(max_entries: usize) -> Self {
        let cap = NonZeroUsize::new(max_entries.max(1)).unwrap_or(NonZeroUsize::MIN);
        Self {
            entries: LruCache::new(cap),
            total_bytes: 0,
            max_entries: max_entries.max(1),
        }
    }

    fn get(&mut self, key: &str) -> Option<image::RgbaImage> {
        self.entries.get(key).map(|entry| entry.image.clone())
    }

    fn contains(&self, key: &str) -> bool {
        self.entries.contains(key)
    }

    fn put(&mut self, key: String, image: image::RgbaImage) {
        let bytes = image.as_raw().len();
        if bytes > TEXTURE_STORE_MAX_BYTES {
            return;
        }
        if let Some(prev) = self.entries.pop(&key) {
            self.total_bytes = self.total_bytes.saturating_sub(prev.bytes);
        }
        while self.total_bytes.saturating_add(bytes) > TEXTURE_STORE_MAX_BYTES {
            if let Some((_, evicted)) = self.entries.pop_lru() {
                self.total_bytes = self.total_bytes.saturating_sub(evicted.bytes);
            } else {
                break;
            }
        }
        while self.entries.len() >= self.max_entries {
            if let Some((_, evicted)) = self.entries.pop_lru() {
                self.total_bytes = self.total_bytes.saturating_sub(evicted.bytes);
            } else {
                break;
            }
        }
        self.total_bytes = self.total_bytes.saturating_add(bytes);
        self.entries.put(key, CachedSurface { image, bytes });
    }

    fn clear(&mut self) {
        self.entries.clear();
        self.total_bytes = 0;
    }
}
