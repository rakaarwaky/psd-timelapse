//! Capability seam protocol for the Debug visual-debug feature.
//!
//! Mirrors `modules/debug/src/contract_debug_protocol.py`. AES402 moves every
//! per-verb operation off the single-entry-point `DebugAggregate::execute` and
//! onto this named protocol.

use psd_shared::taxonomy_common_vo::FilePath;

use crate::taxonomy_debug_error::DebugDomainError;
use crate::taxonomy_debug_vo::{DebugCursorFrameRequestVO, DebugFrameRequestVO};

/// Public promise of the visual-debug frame composition capability.
pub trait IDebugInspectionProtocol: Send + Sync {
    /// Rasterize one mockup frame, draw the safe-area grid, and save as PNG.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] if rasterization or PNG saving fails.
    fn compose_debug_frame(
        &self,
        request: &DebugFrameRequestVO,
    ) -> Result<FilePath, DebugDomainError>;

    /// Composite one cursor overlay onto the checkerboard backdrop and save as PNG.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] if overlay resolution or PNG saving fails.
    fn compose_cursor_frame(
        &self,
        request: &DebugCursorFrameRequestVO,
    ) -> Result<FilePath, DebugDomainError>;
}
