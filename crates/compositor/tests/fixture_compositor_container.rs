//! Shared test helpers for the `psd-compositor` integration suites.
//!
//! One wired [`CompositorContainer`] builder instead of a copy per test file
//! (`wired_container` was duplicated across five suites).

use std::sync::Arc;

use psd_animator::build_animator_orchestrator;
use psd_compositor::CompositorContainer;
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};

/// Build a compositor container wired to the real scripting and animator
/// aggregates (no EffectCraft transport connection).
#[must_use]
pub fn wired_container() -> CompositorContainer {
    CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None, None)),
    )
}
