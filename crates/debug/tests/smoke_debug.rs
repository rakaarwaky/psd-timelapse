//! Fast smoke test for `psd-debug` container construction and basic dispatch (AES103).

use psd_debug::{DebugAggregate, DebugContainer, DebugOperationVO, DebugRequestVO, DebugSubdirVO};
use psd_shared::taxonomy_common_vo::FilePath;
use tempfile::tempdir;

#[test]
fn smoke_debug_container_constructs_and_resolves_dir() -> Result<(), Box<dyn std::error::Error>> {
    let dir = tempdir()?;
    let container = DebugContainer::default();
    let req = DebugRequestVO::resolve_debug_dir(
        DebugSubdirVO::new("smoke-run")?,
        Some(FilePath::new(dir.path().to_string_lossy().into_owned())),
    );
    let resp = container.orchestrator().execute(&req)?;
    assert_eq!(resp.operation, DebugOperationVO::ResolveDebugDir);
    assert_eq!(resp.exit_code, 0);
    assert!(resp.debug_dir.is_some());
    Ok(())
}
