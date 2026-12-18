//! Acceptance tests for FR-DEBUG-001 and FR-DEBUG-002 against real PSD fixtures (AES103).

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
fn fr_debug_001_run_mockup_with_contact_sheet_on_real_fixture()
-> Result<(), Box<dyn std::error::Error>> {
    let psd = fixture_path("sycan-pants.psd");
    let out_dir = tempdir()?;

    let container = DebugContainer::new(None, None);
    let req = DebugRequestVO::run_mockup(
        PsdFilePathVO::from(psd.as_path()),
        Some(0),
        Some(FilePath::new(out_dir.path().to_string_lossy().into_owned())),
        true,
    );
    let resp = container.orchestrator().execute(&req)?;
    assert_eq!(resp.operation, DebugOperationVO::RunMockup);
    assert_eq!(resp.exit_code, 0);
    assert!(resp.debug_dir.is_some(), "debug_dir must be populated");

    let frame_png = out_dir.path().join("frame-0000.png");
    let sheet_png = out_dir.path().join("contact-sheet.png");
    assert!(frame_png.is_file(), "frame-0000.png must exist");
    assert!(sheet_png.is_file(), "contact-sheet.png must exist");

    let frame_img = image::open(&frame_png)?.to_rgba8();
    assert_eq!(frame_img.dimensions(), DEBUG_OUTPUT_SIZE);
    let unique_frame_colors: std::collections::HashSet<[u8; 4]> =
        frame_img.pixels().map(|p| p.0).collect();
    assert!(
        unique_frame_colors.len() > 10,
        "rendered mockup frame must contain diverse artwork/overlay pixels"
    );

    let sheet_img = image::open(&sheet_png)?.to_rgb8();
    assert_eq!(sheet_img.dimensions(), (216, 384 + 34));
    let unique_sheet_colors: std::collections::HashSet<[u8; 3]> =
        sheet_img.pixels().map(|p| p.0).collect();
    assert!(
        unique_sheet_colors.len() > 10,
        "contact sheet must contain diverse pixels"
    );
    Ok(())
}

#[test]
fn fr_debug_001_run_mockup_samples_five_frames_when_frame_index_is_none()
-> Result<(), Box<dyn std::error::Error>> {
    let psd = fixture_path("sycan-pants.psd");
    let out_dir = tempdir()?;

    let container = DebugContainer::new(None, None);
    let req = DebugRequestVO::run_mockup(
        PsdFilePathVO::from(psd.as_path()),
        None,
        Some(FilePath::new(out_dir.path().to_string_lossy().into_owned())),
        true,
    );
    let resp = container.orchestrator().execute(&req)?;
    assert_eq!(resp.operation, DebugOperationVO::RunMockup);
    assert_eq!(resp.exit_code, 0);
    assert!(resp.debug_dir.is_some(), "debug_dir must be populated");

    let frames = resp
        .rendered_frames
        .as_ref()
        .expect("rendered_frames must be populated");
    assert_eq!(frames.len(), 5, "frame_index=None must sample 5 keyframes");
    for (idx, _) in frames {
        let path = out_dir.path().join(format!("frame-{idx:04}.png"));
        assert!(
            path.is_file(),
            "sampled frame {} must exist",
            path.display()
        );
    }

    let sheet_img = image::open(out_dir.path().join("contact-sheet.png"))?;
    assert_eq!((sheet_img.width(), sheet_img.height()), (216 * 5, 384 + 34));
    Ok(())
}

#[test]
fn fr_debug_001_out_of_range_frame_index_returns_validation_error()
-> Result<(), Box<dyn std::error::Error>> {
    let psd = fixture_path("sycan-pants.psd");
    let out_dir = tempdir()?;

    let container = DebugContainer::new(None, None);
    let req = DebugRequestVO::run_mockup(
        PsdFilePathVO::from(psd.as_path()),
        Some(999_999),
        Some(FilePath::new(out_dir.path().to_string_lossy().into_owned())),
        false,
    );
    let err = container
        .orchestrator()
        .execute(&req)
        .expect_err("out-of-range frame index must fail");
    assert!(matches!(err, DebugDomainError::Validation(_)));
    assert!(!out_dir.path().join("frame-999999.png").exists());
    Ok(())
}

#[test]
fn fr_debug_002_run_inspect_returns_scene_geometry_report() -> Result<(), Box<dyn std::error::Error>>
{
    let psd = fixture_path("sycan-pants.psd");
    let container = DebugContainer::new(None, None);

    let req = DebugRequestVO::run_inspect(PsdFilePathVO::from(psd.as_path()), true);
    let resp = container.orchestrator().execute(&req)?;
    assert_eq!(resp.operation, DebugOperationVO::RunInspect);
    assert_eq!(resp.exit_code, 0);

    let report = resp
        .inspect_report
        .expect("inspect report must be populated");
    assert_eq!(report.file, psd.to_string_lossy());
    assert!(report.scene_size.width > 0);
    assert!(report.scene_size.height > 0);
    assert!(report.document_rect.width > 0);
    assert!(report.document_rect.height > 0);
    assert!(report.document_rect.width < DEBUG_OUTPUT_SIZE.0 as i32);
    assert_eq!(
        (report.output_size.width, report.output_size.height),
        DEBUG_OUTPUT_SIZE
    );

    let json = serde_json::to_value(&report)?;
    for key in [
        "file",
        "scene_size",
        "scene_origin",
        "document_rect",
        "output_size",
    ] {
        assert!(json.get(key).is_some(), "JSON report missing key '{key}'");
    }
    Ok(())
}
