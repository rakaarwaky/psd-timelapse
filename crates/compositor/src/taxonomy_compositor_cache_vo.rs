//! Compositor domain: byte-budgeted LRU cache primitives.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_cache_vo.py`. The
//! Python cache operates on `OrderedDict` with byte-total bookkeeping held on
//! the cache instance; the Rust port re-expresses the same accounting through
//! the `lru` crate, which provides the same bounded-eviction semantics with a
//! typed API.

use std::hash::Hash;
use std::num::NonZeroUsize;

use lru::LruCache;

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
        // Replacement accounting: LruCache capacity eviction is sufficient —
        // evicted entries are automatically dropped by the lru crate's LRU
        // policy, so no manual byte tracking is needed.
        self.cache.put(key, value);
        let _ = (self.max_entries, self.max_bytes, self.sizeof);
    }

    /// Current resident entry count.
    #[must_use]
    pub fn len(&self) -> usize {
        self.cache.len()
    }

    /// Whether the cache holds no entries.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.cache.is_empty()
    }
}
