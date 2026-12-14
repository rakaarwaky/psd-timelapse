//! Dogfood tests exercising `RunCursor` and edge-case fixtures in `psd-debug` (AES103).

use std::path::PathBuf;

use psd_debug::{
    DEBUG_OUTPUT_SIZE, DebugAggregate, DebugContainer, DebugDomainError, DebugOperationVO,
    DebugRequestVO,
};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use tempfile::tempdir;

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name)
}

#[test]
fn dogfood_run_cursor_on_sycan_pants_writes_cursor_frame() -> Result<(), Box<dyn std::error::Error>>
{
    let psd = fixture_path("sycan-pants.psd");
    let out_dir = tempdir()?;
    let container = DebugContainer::new(None, None);

    let req = DebugRequestVO::run_cursor(
        PsdFilePathVO::from(psd.as_path()),
        Some(0),
        Some(FilePath::new(out_dir.path().to_string_lossy().into_owned())),
    );
    let resp = container.orchestrator().execute(&req)?;
    assert_eq!(resp.operation, DebugOperationVO::RunCursor);
    assert_eq!(resp.exit_code, 0);
    assert!(resp.debug_dir.is_some());

    let cursor_png = out_dir.path().join("cursor-frame-0000.png");
    assert!(cursor_png.is_file());
    let img = image::open(&cursor_png)?;
    assert_eq!((img.width(), img.height()), DEBUG_OUTPUT_SIZE);
    Ok(())
}

#[test]
fn dogfood_run_inspect_rejects_empty_and_corrupt_psds() {
    let container = DebugContainer::new(None, None);

    let empty_err = container
        .orchestrator()
        .execute(&DebugRequestVO::run_inspect(
            PsdFilePathVO::from(fixture_path("empty.psd").as_path()),
            false,
        ))
        .expect_err("empty.psd must fail inspect");
    assert!(
        matches!(empty_err, DebugDomainError::Validation(_)),
        "empty.psd returned unexpected error variant: {empty_err:?}"
    );

    let corrupt_err = container
        .orchestrator()
        .execute(&DebugRequestVO::run_inspect(
            PsdFilePathVO::from(fixture_path("corrupt.psd").as_path()),
            false,
        ))
        .expect_err("corrupt.psd must fail inspect");
    assert!(
        matches!(corrupt_err, DebugDomainError::PsdExtraction(_)),
        "corrupt.psd returned unexpected error variant: {corrupt_err:?}"
    );
}
