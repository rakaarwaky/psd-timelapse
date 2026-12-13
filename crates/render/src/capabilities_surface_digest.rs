//! Surface digest invalidation capability implementing `psd_compositor::ISurfaceDigestProtocol` (§5 step 4).

use psd_compositor::contract_compositor_protocol::ISurfaceDigestProtocol;

use crate::taxonomy_renderer_vo::invalidate_digest_cache;

// ─── Block 1: Module Declaration ───

/// Exposes `invalidate_digest_cache` to `psd-compositor` via `ISurfaceDigestProtocol`.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesSurfaceDigest;

// ─── Block 2: Module Contract ───

impl ISurfaceDigestProtocol for CapabilitiesSurfaceDigest {
    fn invalidate_digest_cache(&self) {
        invalidate_digest_cache();
    }
}

// ─── Block 3: Module Helpers ───

impl CapabilitiesSurfaceDigest {
    /// Create a new surface digest invalidation capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
