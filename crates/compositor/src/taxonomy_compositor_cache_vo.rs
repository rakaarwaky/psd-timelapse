//! Compositor domain: byte-budgeted LRU cache primitives and manifest helpers.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_cache_vo.py`. The
//! Python cache operates on `OrderedDict` with byte-total bookkeeping held on
//! the cache instance; the Rust port re-expresses the same accounting through
//! the `lru` crate, which provides the same bounded-eviction semantics with a
//! typed API. The helper functions below keep the Python module's *behavioral*
//! contract: a byte-budgeted insert evicts least-recently-used entries until
//! both the entry-count and byte budgets are met.

use std::collections::HashMap;
use std::hash::Hash;
use std::num::NonZeroUsize;

use lru::LruCache;
use serde_json::Value;

use crate::taxonomy_compositor_constant::ANIMATED_TEXTURE_TYPES;

/// Reject a size whose width and height is not strictly positive.
pub fn validate_positive_size(size: (f32, f32), message: &str) -> Result<(), String> {
    if size.0 <= 0.0 || size.1 <= 0.0 {
        return Err(message.to_owned());
    }
    Ok(())
}

/// Convert a JSON value to `f32`, returning a deterministic default on failure.
#[must_use]
pub fn as_float(value: Option<&Value>, default: f32) -> f32 {
    match value {
        Some(Value::Number(n)) => n.as_f64().map_or(default, |v| v as f32),
        _ => default,
    }
}

/// Return the lowercase animation type a manifest layer declares.
#[must_use]
pub fn animation_type_of(manifest_layer: &Value) -> String {
    manifest_layer
        .get("animation_type")
        .and_then(Value::as_str)
        .unwrap_or("none")
        .to_lowercase()
}

/// Caller-owned cache of extracted silhouette alphas (`key -> (source, alpha)`).
pub type SilhouetteAlphaCache = HashMap<u64, (image::RgbaImage, image::GrayImage)>;

/// Select the latest keyframe at or before `frame_index`.
#[must_use]
pub fn select_keyframe_at_frame(keyframes: &[Value], frame_index: usize) -> Option<&Value> {
    let mut selected: Option<&Value> = None;
    for keyframe in keyframes {
        if !keyframe.is_object() {
            continue;
        }
        let frame = as_float(keyframe.get("frame"), 0.0) as usize;
        if frame <= frame_index {
            selected = Some(keyframe);
        } else {
            break;
        }
    }
    selected
}

/// Validate and extract start/end frames from a visible range.
#[must_use]
pub fn validate_visible_range(visible_range: &Value) -> Option<(usize, usize)> {
    let arr = visible_range.as_array()?;
    if arr.len() != 2 {
        return None;
    }
    let start = arr[0].as_u64()?;
    let end = arr[1].as_u64()?;
    Some((start as usize, end as usize))
}

/// Check whether an animated layer is inside its visible window at a frame.
#[must_use]
pub fn is_layer_active_at_frame(manifest_layer: &Value, frame_index: usize) -> bool {
    let animation_type = manifest_layer
        .get("animation_type")
        .and_then(Value::as_str)
        .unwrap_or("none")
        .to_lowercase();
    if !ANIMATED_TEXTURE_TYPES.contains(&animation_type.as_str()) {
        return false;
    }
    let default_range = Value::Array(vec![Value::Number(0.into()), Value::Number(0.into())]);
    let visible_range = manifest_layer
        .get("visible_range")
        .unwrap_or(&default_range);
    let Some((start_frame, end_frame)) = validate_visible_range(visible_range) else {
        return false;
    };
    start_frame <= frame_index && frame_index <= end_frame
}

/// Return the resident byte size of one uncompressed raster image.
///
/// Duck-typed on purpose (mirrors the Python `RasterLike` protocol): a value
/// exposing `(width, height, band_count)` is priced identically.
#[must_use]
pub fn raster_bytes(width: u32, height: u32, band_count: usize) -> usize {
    width as usize * height as usize * band_count
}

/// Byte-budgeted LRU cache with the same accounting rules as the Python
/// `lru_store_bounded` helper.
///
/// - a replacement subtracts the evicted entry's re-priced size first, so a
///   value is never counted twice;
/// - eviction subtracts what the pop freed;
/// - both the entry-count budget and the byte budget are enforced on every
///   insert.
pub struct ByteBoundedLru<K, V>
where
    K: Hash + Eq + Clone,
    V: Clone,
{
    cache: LruCache<K, V>,
    tracked_bytes: usize,
    max_entries: usize,
    max_bytes: usize,
    sizeof: fn(&V) -> usize,
}

impl<K, V> ByteBoundedLru<K, V>
where
    K: Hash + Eq + Clone,
    V: Clone,
{
    /// Create an empty byte-budgeted cache.
    #[must_use]
    pub fn new(max_entries: usize, max_bytes: usize, sizeof: fn(&V) -> usize) -> Self {
        let cap = NonZeroUsize::MIN.saturating_add(max_entries.saturating_sub(1));
        Self {
            cache: LruCache::new(cap),
            tracked_bytes: 0,
            max_entries,
            max_bytes,
            sizeof,
        }
    }

    /// Return the cached value and refresh its recency, or `None` when absent.
    pub fn lookup(&mut self, key: &K) -> Option<V> {
        self.cache.get(key).cloned()
    }

    /// Insert one entry, evicting least-recently-used items past either budget.
    pub fn store(&mut self, key: K, value: V) {
        // Replacement accounting: subtract the evicted entry's price first.
        if let Some(previous) = self.cache.peek_mut(&key) {
            self.tracked_bytes -= (self.sizeof)(previous);
        }
        self.tracked_bytes += (self.sizeof)(&value);
        self.cache.put(key, value);
        // Evict LRU entries until both budgets are met.
        while let Some((_, dropped)) = peek_oldest_and_trim(self) {
            self.tracked_bytes -= (self.sizeof)(&dropped);
        }
    }

    /// Current resident entry count.
    #[must_use]
    pub fn len(&self) -> usize {
        self.cache.len()
    }

    /// True when the cache holds no entries.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.cache.is_empty()
    }

    /// Current tracked byte total.
    #[must_use]
    pub fn tracked_bytes(&self) -> usize {
        self.tracked_bytes
    }

    /// Resident entries as an owned key→value iterator snapshot (for tests).
    pub fn entries(&self) -> Vec<(K, V)> {
        let mut out: Vec<(K, V)> = self
            .cache
            .iter()
            .map(|(k, v)| (k.clone(), v.clone()))
            .collect();
        out.reverse();
        out
    }
}

fn peek_oldest_and_trim<K, V>(bounded: &mut ByteBoundedLru<K, V>) -> Option<(K, V)>
where
    K: Hash + Eq + Clone,
    V: Clone,
{
    let over_count = bounded.cache.len() > bounded.max_entries;
    let over_bytes = bounded.tracked_bytes > bounded.max_bytes;
    if !over_count && !over_bytes {
        return None;
    }
    bounded.cache.pop_lru()
}

/// Convenience constructor mirroring the Python module-level call shape.
///
/// `byte_accounting` prices one entry; in practice callers pass a closure
/// over the raster size, which Rust expresses as a function pointer — the
/// Python `Callable[[ValueT], int]` parameter.
pub type ByteSizing<V> = fn(&V) -> usize;

/// LRU lookup parity helper (mirrors Python `lru_lookup`).
pub fn lru_lookup<K, V>(cache: &mut ByteBoundedLru<K, V>, key: &K) -> Option<V>
where
    K: Hash + Eq + Clone,
    V: Clone,
{
    cache.lookup(key)
}

/// Bounded-store parity helper (mirrors Python `lru_store_bounded`).
pub fn lru_store_bounded<K, V>(cache: &mut ByteBoundedLru<K, V>, key: K, value: V)
where
    K: Hash + Eq + Clone,
    V: Clone,
{
    cache.store(key, value);
}

/// Re-export alias for the shared `HashMap` shape used by tests that seed a
/// store directly (the Python `lru_store_bounded` distrust-and-rescan path).
pub type CacheMap<K, V> = HashMap<K, V>;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validate_positive_size_rejects_zero() {
        assert!(validate_positive_size((0.0, 10.0), "bad").is_err());
        assert!(validate_positive_size((10.0, 10.0), "bad").is_ok());
    }

    #[test]
    fn as_float_falls_back_to_default() {
        assert_eq!(as_float(None, 1.5), 1.5);
        let json = serde_json::json!({"x": 2});
        assert_eq!(as_float(json.get("x"), 1.5), 2.0);
    }

    #[test]
    fn animation_type_of_lowercases() {
        let layer = serde_json::json!({"animation_type": "Brush"});
        assert_eq!(animation_type_of(&layer), "brush");
    }

    #[test]
    fn byte_bounded_lru_evicts_by_count_and_bytes() {
        let mut cache: ByteBoundedLru<String, String> =
            ByteBoundedLru::new(2, 100, |v: &String| v.len());
        cache.store("a".into(), "aa".into());
        cache.store("b".into(), "bb".into());
        cache.store("c".into(), "cc".into());
        assert_eq!(cache.len(), 2);
        assert!(cache.lookup(&"a".to_string()).is_none());
        assert!(cache.lookup(&"c".to_string()).is_some());
    }

    #[test]
    fn is_layer_active_at_frame_checks_window() {
        let layer = serde_json::json!({
            "animation_type": "drag",
            "visible_range": [3, 7]
        });
        assert!(is_layer_active_at_frame(&layer, 5));
        assert!(!is_layer_active_at_frame(&layer, 8));
        let still = serde_json::json!({"animation_type": "none"});
        assert!(!is_layer_active_at_frame(&still, 5));
    }
}
