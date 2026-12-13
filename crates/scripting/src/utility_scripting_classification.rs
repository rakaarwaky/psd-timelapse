//! Stateless classification helpers for timeline planning.
//!
//! Note: retained in-crate per the documented AES404 deviation in `BACKLOG.md`.

use crate::taxonomy_scripting_vo::{LayerClassificationVO, RevealStyleVO};

/// Count layers that reveal (non-`None` reveal style).
#[must_use]
pub fn count_animated(classifications: &[LayerClassificationVO]) -> usize {
    classifications
        .iter()
        .filter(|classification| classification.reveal_style != RevealStyleVO::None)
        .count()
}

/// Return `true` when at least one layer reveals.
#[must_use]
pub fn any_animated(classifications: &[LayerClassificationVO]) -> bool {
    classifications
        .iter()
        .any(|classification| classification.reveal_style != RevealStyleVO::None)
}
