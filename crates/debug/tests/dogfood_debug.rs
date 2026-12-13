//! Dogfood tests exercising `RunCursor` and edge-case fixtures in `psd-debug` (AES103).

use std::path::PathBuf;

use psd_debug::{
    DEBUG_OUTPUT_SIZE, DebugAggregate, DebugContainer, DebugOperationVO, DebugRequestVO,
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

    let cursor_png = out_dir.path().join("cursor-frame-0000.png");
    assert!(cursor_png.is_file());
    let img = image::open(&cursor_png)?;
    assert_eq!((img.width(), img.height()), DEBUG_OUTPUT_SIZE);
    Ok(())
}

#[test]
fn dogfood_run_inspect_rejects_empty_and_corrupt_psds() {
    let container = DebugContainer::new(None, None);

    for bad in ["empty.psd", "corrupt.psd"] {
        let psd = fixture_path(bad);
        let req = DebugRequestVO::run_inspect(PsdFilePathVO::from(psd.as_path()), false);
        assert!(
            container.orchestrator().execute(&req).is_err(),
            "{bad} must fail inspect"
        );
    }
}
