//! Smoke test: Job crate boots with an empty registry (AES704).

use psd_job::JobRegistry;

#[test]
fn smoke_registry_boots_empty() {
    let registry = JobRegistry::new();
    assert!(registry.snapshot().is_empty());
    assert!(registry.list_items().is_empty());
}
