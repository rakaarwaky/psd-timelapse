//! Seam-delegation and orchestrator-verb tests (AES704): verifies the three
//! injected capability protocols and the `execute()` dispatch paths.

use std::sync::{Arc, Mutex, MutexGuard};

use psd_animator::{
    AnimatorAggregate, AnimatorCapability, AnimatorDomainError, AnimatorManifestVO,
    AnimatorOperationVO, AnimatorOrchestrator, AnimatorRequestVO, BrushKeyframeVO,
    CapabilitiesCameraProjection, DragKeyframeVO, FrameRangeVO, IAnimateBrushProtocol,
    IAnimatorProtocol, ICameraProjectionProtocol, IDragPathGeneratorProtocol,
    IManifestWriterProtocol, MotionKeyframeVO, SourceDirectionVO,
};
use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

/// Stub manifest writer recording which verbs ran and what they saw.
#[derive(Debug, Default)]
struct RecordingWriter {
    calls: Mutex<Vec<String>>,
}

impl IManifestWriterProtocol for RecordingWriter {
    fn read_scripting_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, AnimatorDomainError> {
        self.calls
            .lock()
            .expect("lock")
            .push(format!("read:{file_path}"));
        psd_animator::ManifestWriter::new().read_scripting_manifest(file_path)
    }

    fn create_camera_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        _camera: &psd_animator::CameraManifestBuildVO,
        _output_path: Option<&FilePath>,
        _psd_path: Option<&FilePath>,
        _run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let psd_label = _psd_path.map(|p| p.value.clone()).unwrap_or_default();
        self.calls.lock().expect("lock").push(format!(
            "write:camera total={} psd={psd_label}",
            manifest.total_frames
        ));
        Ok(FilePath::new("stub-camera-written.json".to_owned()))
    }

    fn create_brush_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        _brush: Option<&psd_animator::BrushManifestBuildVO>,
        _output_path: Option<&FilePath>,
        _psd_path: Option<&FilePath>,
        _run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, AnimatorDomainError> {
        let psd_label = _psd_path.map(|p| p.value.clone()).unwrap_or_default();
        self.calls.lock().expect("lock").push(format!(
            "write:brush total={} psd={psd_label}",
            manifest.total_frames,
        ));
        Ok(Some(FilePath::new("stub-brush-written.json".to_owned())))
    }

    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        _drag: Option<&psd_animator::DragManifestBuildVO>,
        _output_path: Option<&FilePath>,
        _psd_path: Option<&FilePath>,
        _run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, AnimatorDomainError> {
        let psd_label = _psd_path.map(|p| p.value.clone()).unwrap_or_default();
        self.calls.lock().expect("lock").push(format!(
            "write:drag total={} psd={psd_label}",
            manifest.total_frames,
        ));
        Ok(Some(FilePath::new("stub-drag-written.json".to_owned())))
    }
}

/// Drag generator stub that returns an empty keyframe pair.
#[derive(Debug, Default)]
struct StubDrag;

impl IDragPathGeneratorProtocol for StubDrag {
    fn generate_drag_path(
        &self,
        _source_direction: SourceDirectionVO,
        _target_bounds: psd_shared::taxonomy_common_vo::Rect2D,
        _frame_range: FrameRangeVO,
    ) -> (Vec<MotionKeyframeVO>, Vec<DragKeyframeVO>) {
        (Vec::new(), Vec::new())
    }

    fn build_drag_manifest(
        &self,
        _layers_keyframes: &std::collections::HashMap<
            String,
            psd_animator::AnimatorLayerManifestVO,
        >,
    ) -> Option<psd_animator::DragManifestBuildVO> {
        None
    }
}

/// Brush generator stub that returns an empty keyframe pair.
#[derive(Debug, Default)]
struct StubBrush;

impl IAnimateBrushProtocol for StubBrush {
    fn generate_brush_path(
        &self,
        _layer_bounds: psd_shared::taxonomy_common_vo::Rect2D,
        _frame_range: FrameRangeVO,
    ) -> Result<(Vec<MotionKeyframeVO>, Vec<BrushKeyframeVO>), AnimatorDomainError> {
        Ok((Vec::new(), Vec::new()))
    }

    fn build_brush_manifest(
        &self,
        _layers_keyframes: &std::collections::HashMap<
            String,
            psd_animator::AnimatorLayerManifestVO,
        >,
    ) -> Option<psd_animator::BrushManifestBuildVO> {
        None
    }
}

fn none_layer_manifest(
    layers: i64,
    animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO,
) -> ScriptingManifest {
    ScriptingManifest {
        canvas: None,
        psd_path: Some("in.psd".to_owned()),
        total_frames: 30,
        fps: 30.0,
        duration_seconds: 1.0,
        layers: (0..layers)
            .map(|i| psd_scripting::LayerManifest {
                id: format!("layer-{i}"),
                name: format!("Layer {i}"),
                bounds: psd_shared::taxonomy_common_vo::Rect2D {
                    x: 10.0,
                    y: 20.0,
                    width: 100.0,
                    height: 50.0,
                },
                visible: true,
                sequence_folder: format!("layer-{i}/"),
                animation_type,
                motion: String::new(),
                source_direction: "center".to_owned(),
                visible_range: (0, 30),
                duration: 0.0,
                clip_duration: 0.0,
                blend_mode: "normal".to_owned(),
                mask_texture_path: None,
            })
            .collect(),
    }
}

#[test]
fn seam_delegation_builds_orchestrator_and_orchestrates() {
    let writer = Arc::new(RecordingWriter::default());
    let drag: Arc<dyn IDragPathGeneratorProtocol> = Arc::new(StubDrag);
    let brush: Arc<dyn IAnimateBrushProtocol> = Arc::new(StubBrush);
    let camera: Arc<dyn ICameraProjectionProtocol> = Arc::new(CapabilitiesCameraProjection);
    let cap: Arc<dyn IAnimatorProtocol> =
        Arc::new(AnimatorCapability::new(writer.clone(), drag, brush, camera));
    let orchestrator = AnimatorOrchestrator::new(writer.clone(), cap);

    // `calculate_timeline` (through the request VO) delegates to the injected
    // brush/drag protocols; motion-less layers produce no sidecar builds.
    let manifest = none_layer_manifest(3, psd_shared::taxonomy_common_vo::AnimationTypeVO::None);
    let resp = orchestrator
        .execute(
            AnimatorRequestVO::new(AnimatorOperationVO::CalculateTimeline)
                .with_scripting_manifest(manifest.clone()),
        )
        .expect("calculate_timeline");
    let built = resp.animator_manifest.expect("animator manifest");
    assert_eq!(built.layers.len(), 3);

    // `orchestrate` drives read -> calculate -> write through the same seams,
    // so the writer sees the camera sidecar plus the (no-op) brush/drag verbs.
    let dir = tempfile::tempdir().expect("tempdir");
    let input = dir.path().join("scripting-manifest.json");
    std::fs::write(&input, manifest.to_json().expect("serialize")).expect("write input");
    let output = dir.path().join("out.json");
    let written = orchestrator
        .execute(
            AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
                .with_manifest_path(FilePath::from(input))
                .with_output_path(FilePath::from(output)),
        )
        .expect("orchestrate");
    let written = written.manifest_path.expect("manifest path");
    assert_eq!(written.value, "stub-camera-written.json");
    let calls = writer.calls.lock().expect("lock");
    assert_eq!(calls.len(), 4, "calls: {calls:?}");
    assert!(calls[0].starts_with("read:"));
    assert_eq!(
        &calls[1..],
        &[
            "write:camera total=30 psd=in.psd".to_owned(),
            "write:brush total=30 psd=in.psd".to_owned(),
            "write:drag total=30 psd=in.psd".to_owned(),
        ]
    );
}

/// S4(c): `build_animator_orchestrator` wires the default seams and
/// `orchestrate` falls back to the manifest's `psd_path` when the
/// request omits one.
#[test]
fn seam_delegation_orchestrate_falls_back_to_manifest_psd_path() {
    let manifest = none_layer_manifest(1, psd_shared::taxonomy_common_vo::AnimationTypeVO::None);
    let dir = tempfile::tempdir().expect("tempdir");
    let input = dir.path().join("scripting-manifest.json");
    std::fs::write(&input, manifest.to_json().expect("serialize")).expect("write input");
    let output = dir.path().join("out.json");
    let orchestrator = psd_animator::build_animator_orchestrator(None, None, None, None);
    let resp = orchestrator
        .execute(
            AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
                .with_manifest_path(FilePath::from(input))
                .with_output_path(FilePath::from(output)),
        )
        .expect("orchestrate");
    // `orchestrate` persists the camera sidecar manifest; the path is renamed
    // from the output stem to the camera stem.
    let expected = dir.path().join("camera-manifest-out.json");
    assert_eq!(
        resp.manifest_path.expect("manifest path").value,
        expected.to_string_lossy().into_owned()
    );
    assert!(expected.exists());
}

/// Stub manifest writer whose brush sidecar write always fails (IO error
/// stand-in), used to prove `orchestrate` propagates sidecar failures.
struct FailingBrushWriter;

impl IManifestWriterProtocol for FailingBrushWriter {
    fn read_scripting_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, AnimatorDomainError> {
        psd_animator::ManifestWriter::new().read_scripting_manifest(file_path)
    }

    fn create_camera_manifest(
        &self,
        _manifest: &AnimatorManifestVO,
        _camera: &psd_animator::CameraManifestBuildVO,
        _output_path: Option<&FilePath>,
        _psd_path: Option<&FilePath>,
        _run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        Ok(FilePath::new("stub-camera-written.json".to_owned()))
    }

    fn create_brush_manifest(
        &self,
        _manifest: &AnimatorManifestVO,
        _brush: Option<&psd_animator::BrushManifestBuildVO>,
        _output_path: Option<&FilePath>,
        _psd_path: Option<&FilePath>,
        _run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, AnimatorDomainError> {
        Err(AnimatorDomainError::from(
            "stub brush sidecar write failure",
        ))
    }

    fn create_drag_manifest(
        &self,
        _manifest: &AnimatorManifestVO,
        _drag: Option<&psd_animator::DragManifestBuildVO>,
        _output_path: Option<&FilePath>,
        _psd_path: Option<&FilePath>,
        _run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, AnimatorDomainError> {
        Ok(None)
    }
}

/// Q4: a real sidecar write failure propagates out of `orchestrate` instead
/// of being swallowed.
#[test]
fn seam_delegation_orchestrate_propagates_brush_sidecar_error() {
    let manifest = none_layer_manifest(1, psd_shared::taxonomy_common_vo::AnimationTypeVO::None);
    let dir = tempfile::tempdir().expect("tempdir");
    let input = dir.path().join("scripting-manifest.json");
    std::fs::write(&input, manifest.to_json().expect("serialize")).expect("write input");
    let output = dir.path().join("out.json");
    let writer = Arc::new(FailingBrushWriter);
    let cap: Arc<dyn IAnimatorProtocol> = Arc::new(AnimatorCapability::new(
        writer.clone(),
        Arc::new(StubDrag),
        Arc::new(StubBrush),
        Arc::new(CapabilitiesCameraProjection),
    ));
    let orchestrator = AnimatorOrchestrator::new(writer, cap);
    let err = orchestrator
        .execute(
            AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
                .with_manifest_path(FilePath::from(input))
                .with_output_path(FilePath::from(output)),
        )
        .expect_err("brush sidecar write failure must propagate");
    assert!(
        err.to_string().contains("stub brush sidecar write failure"),
        "unexpected error text: {err}"
    );
}

/// Shared sink for progress callbacks, which are plain `fn` pointers.
///
/// Invariant: every callback test must run `execute` + `take_progress_calls`
/// under `PROGRESS_LOCK` so concurrent tests in this binary cannot consume
/// each other's callbacks.
static PROGRESS_CALLS: Mutex<Vec<(i64, i64, String)>> = Mutex::new(Vec::new());
static PROGRESS_LOCK: Mutex<()> = Mutex::new(());

fn record_progress(done: i64, total: i64, layer_id: &str) {
    PROGRESS_CALLS
        .lock()
        .expect("lock")
        .push((done, total, layer_id.to_owned()));
}

fn take_progress_calls() -> Vec<(i64, i64, String)> {
    let mut calls = PROGRESS_CALLS.lock().expect("lock");
    let out = calls.clone();
    calls.clear();
    out
}

/// Serialize a test's `execute` + `take_progress_calls` so the shared sink
/// is drained atomically with respect to the other callback tests. The
/// guard must be held across both calls, not just the drain, otherwise
/// another test's `execute` can land in the gap.
fn progress_guard() -> MutexGuard<'static, ()> {
    PROGRESS_LOCK.lock().expect("lock")
}

/// B1: `execute(CalculateTimeline)` forwards `request.progress_callback`.
#[test]
fn execute_calculate_timeline_forwards_progress_callback() {
    let _guard = progress_guard();
    let container = psd_animator::AnimatorContainer::new();
    let manifest = none_layer_manifest(3, psd_shared::taxonomy_common_vo::AnimationTypeVO::None);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::CalculateTimeline)
        .with_scripting_manifest(manifest)
        .with_progress_callback(record_progress);
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("calculate with progress");
    let animator = resp.animator_manifest.expect("animator manifest");
    assert_eq!(animator.layers.len(), 3);
    assert_eq!(
        take_progress_calls(),
        vec![
            (1, 3, "layer-0".to_owned()),
            (2, 3, "layer-1".to_owned()),
            (3, 3, "layer-2".to_owned())
        ]
    );
}

/// B1: `execute(Orchestrate)` forwards `request.progress_callback`.
#[test]
fn execute_orchestrate_forwards_progress_callback() {
    let _guard = progress_guard();
    let container = psd_animator::AnimatorContainer::new();
    let manifest = none_layer_manifest(2, psd_shared::taxonomy_common_vo::AnimationTypeVO::None);
    let dir = tempfile::tempdir().expect("tempdir");
    let input = dir.path().join("scripting-manifest.json");
    std::fs::write(&input, manifest.to_json().expect("serialize")).expect("write input");
    let output = dir.path().join("animator-manifest.json");

    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(FilePath::from(input))
        .with_output_path(FilePath::from(output.clone()))
        .with_progress_callback(record_progress);
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("orchestrate with progress");
    assert_eq!(
        resp.manifest_path.expect("path").value,
        dir.path()
            .join("camera-manifest.json")
            .to_string_lossy()
            .into_owned()
    );
    assert!(dir.path().join("camera-manifest.json").exists());
    assert_eq!(
        take_progress_calls(),
        vec![(1, 2, "layer-0".to_owned()), (2, 2, "layer-1".to_owned())]
    );
}
