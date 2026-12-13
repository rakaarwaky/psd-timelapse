//! Contract tests for `psd-debug` aggregate, protocol, and value objects (AES103).

use std::sync::Arc;

use psd_compositor::taxonomy_compositor_scene_vo::CameraState;
use psd_debug::{
    DEBUG_OUTPUT_SIZE, DebugAggregate, DebugContainer, DebugCursorFrameRequestVO, DebugDomainError,
    DebugFrameRequestVO, DebugOperationVO, DebugRequestVO, DebugResponseVO, DebugSubdirVO,
    IDebugInspectionProtocol,
};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use tempfile::tempdir;

#[test]
fn debug_subdir_vo_rejects_empty_and_path_separators() {
    assert!(DebugSubdirVO::new("").is_err());
    assert!(DebugSubdirVO::new("   ").is_err());
    assert!(DebugSubdirVO::new(".").is_err());
    assert!(DebugSubdirVO::new("..").is_err());
    assert!(DebugSubdirVO::new(" mockup").is_err());
    assert!(DebugSubdirVO::new("mockup ").is_err());
    assert!(DebugSubdirVO::new("mockup\n").is_err());
    assert!(DebugSubdirVO::new("a/b").is_err());
    assert!(DebugSubdirVO::new("a\\b").is_err());
    let valid = DebugSubdirVO::new("mockup-sample").expect("valid subdir");
    assert_eq!(valid.as_str(), "mockup-sample");
}

#[test]
fn debug_aggregate_trait_object_dispatches_execute() -> Result<(), Box<dyn std::error::Error>> {
    let dir = tempdir()?;
    let container = DebugContainer::new(None, None);
    let aggregate: Arc<dyn DebugAggregate> = container.debug_aggregate();
    let subdir = DebugSubdirVO::new("contract-check")?;
    let req = DebugRequestVO::resolve_debug_dir(
        subdir,
        Some(FilePath::new(dir.path().to_string_lossy().into_owned())),
    );
    let resp: DebugResponseVO = aggregate.execute(&req)?;
    assert_eq!(resp.operation, DebugOperationVO::ResolveDebugDir);
    assert_eq!(resp.exit_code, 0);
    assert!(resp.debug_dir.is_some());
    Ok(())
}

#[test]
fn debug_aggregate_rejects_missing_operands() {
    let container = DebugContainer::new(None, None);
    let agg = container.debug_aggregate();

    let ops = [
        DebugOperationVO::ResolveDebugDir,
        DebugOperationVO::RunMockup,
        DebugOperationVO::RunMockupFromScene,
        DebugOperationVO::RunCursor,
        DebugOperationVO::RunCursorFromScene,
        DebugOperationVO::RunInspect,
    ];
    for op in ops {
        let req = DebugRequestVO {
            operation: op,
            ..DebugRequestVO::default()
        };
        let err = agg.execute(&req).expect_err("missing operand must fail");
        assert!(matches!(err, DebugDomainError::Validation(_)));
    }
}

#[test]
fn debug_inspection_protocol_is_object_safe() -> Result<(), Box<dyn std::error::Error>> {
    let dir = tempdir()?;
    let container = DebugContainer::new(None, None);
    let inspection: Arc<dyn IDebugInspectionProtocol> =
        Arc::clone(container.inspection()) as Arc<dyn IDebugInspectionProtocol>;

    let frame_out = dir.path().join("frame.png");
    let mut frame_req = DebugFrameRequestVO::new(
        CameraState::canonical(),
        FilePath::new(frame_out.to_string_lossy().into_owned()),
    );
    frame_req.output_size = (270, 480);
    let written = inspection.compose_debug_frame(&frame_req)?;
    assert_eq!(written.value, frame_out.to_string_lossy());
    assert!(frame_out.is_file());

    let cursor_out = dir.path().join("cursor.png");
    let mut cursor_req =
        DebugCursorFrameRequestVO::new(FilePath::new(cursor_out.to_string_lossy().into_owned()));
    cursor_req.output_size = (270, 480);
    let cursor_written = inspection.compose_cursor_frame(&cursor_req)?;
    assert_eq!(cursor_written.value, cursor_out.to_string_lossy());
    assert!(cursor_out.is_file());

    let _ = DEBUG_OUTPUT_SIZE;
    let _ = PsdFilePathVO::new("sample.psd");
    Ok(())
}
