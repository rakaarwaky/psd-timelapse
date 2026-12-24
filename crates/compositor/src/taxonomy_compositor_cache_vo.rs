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

    /// Whether the cache holds no entries.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.cache.is_empty()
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
