//! Integration tests for `ScriptingOrchestrator`, `ScriptingAggregate`, and manifest writer edge cases.

use std::collections::HashMap;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use psd_scripting::{
    CanvasVO, CapabilitiesLayerClassifier, CapabilitiesManifestWriter,
    CapabilitiesTimelineCalculator, ILayerClassifierProtocol, IManifestWriterProtocol,
    ITimelineCalculatorProtocol, LayerClassificationVO, LayerId, LayerVO, MotionAxis,
    RevealStyleVO, ScriptingAggregate, ScriptingContainer, ScriptingError, ScriptingManifest,
    ScriptingOperationVO, ScriptingRequestVO, SourceDirection, StageProgressCallback,
    TimelineAction, TimelineConfigVO, TimelineEntity, ZLayer,
};
use psd_shared::taxonomy_common_vo::{BlendMode, Bounds, Duration, FrameRate, Opacity};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn fixture_vo(name: &str) -> PsdFilePathVO {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

fn make_layer(name: &str, id: &str, z_layer: ZLayer) -> LayerVO {
    LayerVO {
        layer_id: LayerId::new(id),
        name: name.to_owned(),
        z_layer,
        bounds: Bounds {
            x: 10.0,
            y: 20.0,
            width: 100.0,
            height: 100.0,
            angle_degrees: 0.0,
        },
        opacity: Opacity::new(1.0),
        is_visible: true,
        blend_mode: BlendMode::Normal,
        mask_texture_path: None,
    }
}

#[test]
fn integration_aggregate_executes_validate_and_orchestrate() {
    let container = ScriptingContainer::new();
    let orchestrator = container.orchestrator();
    let psd = fixture_vo("fixture-simple.psd");

    // 1. ValidatePsd
    let validate_resp = orchestrator
        .execute(ScriptingRequestVO::validate_psd(psd.clone()))
        .expect("validate");
    let info = validate_resp.psd_info.expect("psd_info");
    assert_eq!(info.top_level_count, 3);

    // 2. Orchestrate with stage progress callback
    let dir = tempfile::tempdir().expect("tempdir");
    let stages: Arc<Mutex<Vec<String>>> = Arc::new(Mutex::new(Vec::new()));
    let stages_clone = Arc::clone(&stages);
    let callback = StageProgressCallback::new(move |stage: &str| {
        if let Ok(mut guard) = stages_clone.lock() {
            guard.push(stage.to_owned());
        }
    });

    let orch_out = dir.path().join("orchestrated-manifest.json");
    let mut orch_req = ScriptingRequestVO::orchestrate(psd);
    orch_req.stage_progress = Some(callback);
    orch_req.output_path = Some(ManifestPathVO::new(orch_out.to_string_lossy().into_owned()));
    let orch_resp = orchestrator.execute(orch_req).expect("orchestrate");
    let orch_path = orch_resp.manifest_path.expect("manifest_path");
    let parsed = ScriptingManifest::from_file(&orch_path.value).expect("parse manifest");
    assert_eq!(parsed.layers.len(), 3);

    let recorded = stages.lock().expect("lock stages").clone();
    assert_eq!(recorded, vec!["parse", "classify", "timeline", "manifest"]);
}

#[test]
fn integration_aggregate_rejects_missing_required_request_fields() {
    let container = ScriptingContainer::new();
    let orchestrator = container.orchestrator();
    for op in [
        ScriptingOperationVO::ValidatePsd,
        ScriptingOperationVO::Orchestrate,
    ] {
        let err = orchestrator
            .execute(ScriptingRequestVO::new(op))
            .unwrap_err();
        assert!(matches!(err, ScriptingError::InvalidRequest { .. }));
    }
}

#[test]
fn integration_directory_output_path_and_trailing_slash_create_named_manifest() {
    let container = ScriptingContainer::new();
    let orchestrator = container.orchestrator();
    let dir = tempfile::tempdir().expect("tempdir");
    let psd = fixture_vo("fixture-simple.psd");

    // Existing directory
    let written = orchestrator
        .execute(
            ScriptingRequestVO::orchestrate(psd.clone()).with_output_path(ManifestPathVO::new(
                dir.path().to_string_lossy().into_owned(),
            )),
        )
        .expect("orchestrate into existing dir")
        .manifest_path
        .expect("manifest_path");
    assert!(
        written
            .value
            .ends_with("scripting-manifest-fixture-simple.json"),
        "unexpected manifest path: {}",
        written.value
    );
    assert!(PathBuf::from(&written.value).is_file());

    // Non-existent directory with trailing slash
    let nested_dir = format!("{}/nested/out/", dir.path().display());
    let nested_written = orchestrator
        .execute(
            ScriptingRequestVO::orchestrate(psd).with_output_path(ManifestPathVO::new(nested_dir)),
        )
        .expect("orchestrate into non-existent trailing-slash dir")
        .manifest_path
        .expect("manifest_path");
    assert!(
        nested_written
            .value
            .ends_with("scripting-manifest-fixture-simple.json"),
        "unexpected nested manifest path: {}",
        nested_written.value
    );
    assert!(PathBuf::from(&nested_written.value).is_file());
}

// ── Stub protocol tests for ManifestWriter edge cases ───────────────────────

struct StubClassifier {
    motion: Option<MotionAxis>,
    source_direction: SourceDirection,
}

impl ILayerClassifierProtocol for StubClassifier {
    fn classify_layer(&self, layer: &LayerVO) -> LayerClassificationVO {
        LayerClassificationVO {
            category: layer.name.clone(),
            reveal_style: RevealStyleVO::Brush,
            reason: "stub".to_owned(),
            motion: self.motion,
            source_direction: self.source_direction,
        }
    }

    fn resolve_source_direction(
        &self,
        _layer: &LayerVO,
        _axis: MotionAxis,
        previous: Option<SourceDirection>,
    ) -> SourceDirection {
        if previous == Some(SourceDirection::Bottom) {
            SourceDirection::Top
        } else {
            SourceDirection::Bottom
        }
    }

    fn classify_layers(
        &self,
        layers: &[LayerVO],
    ) -> Result<Vec<LayerClassificationVO>, ScriptingError> {
        let mut last_source: HashMap<MotionAxis, SourceDirection> = HashMap::new();
        let mut results = Vec::with_capacity(layers.len());
        for layer in layers {
            let mut classification = self.classify_layer(layer);
            if classification.reveal_style == RevealStyleVO::None {
                classification.motion = None;
                classification.source_direction = SourceDirection::Center;
                results.push(classification);
                continue;
            }
            let axis = classification.motion.unwrap_or(MotionAxis::Vertical);
            classification.motion = Some(axis);
            classification.source_direction =
                self.resolve_source_direction(layer, axis, last_source.get(&axis).copied());
            last_source.insert(axis, classification.source_direction);
            results.push(classification);
        }
        Ok(results)
    }
}

#[test]
fn integration_stub_classifier_defaults_empty_motion_and_alternates() {
    // Empty motion defaults to `vertical` and empty source_direction triggers alternation.
    let layers = [
        make_layer("a", "l1", ZLayer::Middle),
        make_layer("b", "l2", ZLayer::Middle),
    ];
    // classify_layers now lives on ILayerClassifierProtocol (default impl).
    let stub: Arc<dyn ILayerClassifierProtocol> = Arc::new(StubClassifier {
        motion: None,
        source_direction: SourceDirection::Bottom,
    });
    let res = stub.classify_layers(&layers).expect("classify with stub");
    // Default impl resolves `None` motion to `Vertical` axis before storing.
    assert_eq!(res[0].motion, Some(MotionAxis::Vertical));
    assert_eq!(res[0].source_direction, SourceDirection::Bottom);
    assert_eq!(res[1].motion, Some(MotionAxis::Vertical));
    assert_eq!(res[1].source_direction, SourceDirection::Top);
}

#[test]
fn integration_generate_timeline_pairs_classification_to_layer_not_position() {
    let classifier = CapabilitiesLayerClassifier::new();
    let calc = CapabilitiesTimelineCalculator::new();
    // Stable pair-by-layer sort: reversed input order won't mis-match classifications.
    let mut top = make_layer("top", "l_top", ZLayer::Middle);
    top.bounds = Bounds {
        x: 10.0,
        y: 20.0,
        width: 400.0,
        height: 100.0,
        angle_degrees: 0.0,
    };
    // Caller slice is reversed z-order; classifications computed on same slice match.
    let reversed = [
        top,
        make_layer("mid", "l_mid", ZLayer::Middle),
        make_layer("bg", "l_bg", ZLayer::Bottom),
    ];
    // Classifications match the reversed slice: top=Brush+H, mid=Drag+V, bg=None+C.
    let classifications = classifier.classify_layers(&reversed).expect("classify");
    assert_eq!(classifications[0].reveal_style, RevealStyleVO::Brush);
    assert_eq!(classifications[1].reveal_style, RevealStyleVO::Drag);
    assert_eq!(classifications[2].reveal_style, RevealStyleVO::None);
    let timeline = calc
        .build_timeline(&reversed, &classifications, None)
        .expect("timeline");
    let actions = timeline.actions();
    assert_eq!(actions[0].layer_id, "l_bg");
    assert_eq!(actions[1].layer_id, "l_top");
    assert_eq!(actions[2].layer_id, "l_mid");
    // Each action pairs with its own layer's classification, not caller position.
    assert_eq!(actions[0].reveal_style, RevealStyleVO::None);
    assert_eq!(actions[0].source_direction, SourceDirection::Center);
    assert_eq!(actions[1].reveal_style, RevealStyleVO::Brush);
    assert_eq!(actions[1].motion, Some(MotionAxis::Horizontal));
    assert_eq!(actions[2].reveal_style, RevealStyleVO::Drag);
    assert_eq!(actions[2].motion, Some(MotionAxis::Vertical));
}

#[test]
fn integration_generate_timeline_sorts_out_of_order_zlayers_and_clamps_negative_hold() {
    let classifier = CapabilitiesLayerClassifier::new();
    let calc = CapabilitiesTimelineCalculator::new();
    let layers = vec![
        make_layer("top", "l_top", ZLayer::Topmost),
        make_layer("mid", "l_mid", ZLayer::Middle),
        make_layer("bg", "l_bg", ZLayer::Bottom),
    ];
    // Use the real layer classifier so classifications match production behavior.
    let classifications = classifier
        .classify_layers(&layers)
        .expect("classify layers");
    let timeline = calc
        .build_timeline(
            &layers,
            &classifications,
            Some(TimelineConfigVO {
                fps: 30.0,
                hold_after_reveal: -5.0,
            }),
        )
        .expect("timeline");
    let actions = timeline.actions();
    assert_eq!(actions[0].layer_id, "l_bg");
    assert_eq!(actions[1].layer_id, "l_mid");
    assert_eq!(actions[2].layer_id, "l_top");
    // bg=Bottom→none; mid/top are 100×100 squares→drag vertical (start 1.2s, dur 3.0s, clip 0.5s).
    // Negative hold clamps to 0, so no shot-transition hold between the two drag reveals.
    assert_eq!(actions[0].reveal_style, RevealStyleVO::None);
    assert!((actions[0].start_time - 1.2).abs() < 1e-9, "l_bg start");
    assert!((actions[1].start_time - 1.2).abs() < 1e-9, "l_mid start");
    assert!((actions[2].start_time - 4.7).abs() < 1e-9, "l_top start");
}

#[test]
fn integration_manifest_writer_edge_cases_and_manifest_io_helpers() {
    let writer = CapabilitiesManifestWriter::new();

    // A hand-built 2-action group for `l1` (min_start=1.0, reveal_end=4.0,
    // clip=0.5 -> window 30..135) exercises the `actions_by_layer` fold.
    let timeline = TimelineEntity::new(
        Some(FrameRate::new(30.0)),
        Some(Duration::from_seconds(5.0)),
        vec![
            TimelineAction {
                layer_id: "l1".to_owned(),
                start_time: 1.0,
                duration: 1.5,
                reveal_style: RevealStyleVO::Brush,
                motion: Some(MotionAxis::Horizontal),
                source_direction: SourceDirection::Left,
                clip_duration: 0.25,
            },
            TimelineAction {
                layer_id: "l1".to_owned(),
                start_time: 2.0,
                duration: 2.0,
                reveal_style: RevealStyleVO::Brush,
                motion: Some(MotionAxis::Horizontal),
                source_direction: SourceDirection::Left,
                clip_duration: 0.5,
            },
        ],
    );

    let err = writer
        .generate_manifest(&timeline, &[], None, None, None)
        .unwrap_err();
    assert!(matches!(err, ScriptingError::ScriptingManifest { .. }));
    assert!(err.to_string().contains("timeline references layer"));
    assert!(err.to_string().contains("missing from the input layers slice"));
    assert!(
        err.to_string().contains("layer 'l1' appears in the input layers slice but has no timeline actions"),
        "unexpected error message: {err}"
    );

    // The layer is supplied via `&[LayerVO]` with visibility, blend mode, and mask path set
    // to verify propagation into the manifest.
    let mut l1 = make_layer("L1", "l1", ZLayer::Middle);
    l1.is_visible = false;
    l1.blend_mode = BlendMode::Multiply;
    l1.mask_texture_path = Some("layer_1-mask.png".to_owned());
    let manifest = writer
        .generate_manifest(
            &timeline,
            std::slice::from_ref(&l1),
            None,
            Some("fallback/doc.psd"),
            Some(FrameRate::new(30.0)),
        )
        .expect("grouped manifest");
    assert_eq!(manifest.psd_path.as_deref(), Some("fallback/doc.psd"));
    assert_eq!(manifest.layers.len(), 1);
    // min_start=1.0 (frame 30), reveal_end=4.0, clip=0.5 -> window_end=4.5 (frame 135), dur=3.0
    assert_eq!(manifest.layers[0].visible_range, (30, 135));
    assert_eq!(manifest.layers[0].duration, 3.0);
    assert_eq!(manifest.layers[0].clip_duration, 0.5);
    // Visibility, blend mode, and mask path propagate from the layer.
    assert!(!manifest.layers[0].visible);
    assert_eq!(manifest.layers[0].blend_mode, "multiply");
    assert_eq!(
        manifest.layers[0].mask_texture_path,
        Some("layer_1-mask.png".to_owned())
    );

    // Canvas None omission -> canvas is None
    assert!(manifest.canvas.is_none());

    // Canvas Some -> CanvasVO (uses l1 so timeline actions can resolve it)
    let manifest_with_canvas = writer
        .generate_manifest(
            &timeline,
            std::slice::from_ref(&l1),
            Some((1920.0, 1080.0)),
            Some("fallback/doc.psd"),
            Some(FrameRate::new(30.0)),
        )
        .expect("manifest with canvas");
    assert_eq!(
        manifest_with_canvas.canvas,
        Some(CanvasVO {
            width: 1920.0,
            height: 1080.0
        })
    );

    // Write failure when parent path is a regular file.
    let dir = tempfile::tempdir().expect("tempdir");
    let blocker = dir.path().join("blocker");
    std::fs::write(&blocker, b"x").expect("write blocker");
    let bad_out = ManifestPathVO::new(format!("{}/child/manifest.json", blocker.display()));
    let write_err = writer
        .create_scripting_manifest(&manifest, Some(&bad_out), None)
        .unwrap_err();
    assert!(matches!(
        write_err,
        ScriptingError::ScriptingManifest { .. }
    ));

    // ScriptingManifest::from_json / from_file error handling.
    assert!(matches!(
        ScriptingManifest::from_json("{not json"),
        Err(ScriptingError::ScriptingManifest { .. })
    ));
    assert!(matches!(
        ScriptingManifest::from_file(dir.path().join("does-not-exist.json")),
        Err(ScriptingError::ScriptingManifest { .. })
    ));
}

#[test]
fn integration_timeline_calculator_rejects_layer_classification_count_mismatch() {
    let calc = CapabilitiesTimelineCalculator::new();
    let l1 = make_layer("L1", "l1", ZLayer::Middle);
    let err = calc.build_timeline(&[l1], &[], None).unwrap_err();
    assert!(matches!(err, ScriptingError::TimelineCalculation(_)));
    assert!(err
        .to_string()
        .contains("layers (1) and classifications (0) must have the same length"));
}
