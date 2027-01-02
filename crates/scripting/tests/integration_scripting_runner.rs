//! Integration tests for `ScriptingCapability`, `ScriptingOrchestrator`, and manifest writer edge cases.

use std::collections::HashMap;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use psd_scripting::{
    CLIP_MASK_DURATION_SECONDS, CapabilitiesLayerClassifier, CapabilitiesManifestWriter,
    CapabilitiesTimelineCalculator, DRAG_DURATION, ILayerClassifierProtocol,
    IManifestWriterProtocol, INTRO_DURATION, INTRO_ZOOM_DURATION, ITimelineCalculatorProtocol,
    LayerClassificationVO, LayerId, LayerVO, ManifestContextVO, MotionAxis, RevealStyleVO,
    ScriptingAggregate, ScriptingContainer, ScriptingError, ScriptingManifest,
    ScriptingOperationVO, ScriptingRequestVO, SourceDirection, StageProgressCallback,
    TimelineAction, TimelineConfigVO, TimelineEntity, ZLayer,
};
use psd_shared::taxonomy_common_vo::{BlendMode, Bounds, Duration, FrameRate, Opacity, Rect2D};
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
fn integration_aggregate_executes_all_six_operations() {
    let container = ScriptingContainer::new();
    let orchestrator = container.orchestrator();
    let psd = fixture_vo("fixture-simple.psd");

    // 1. ValidatePsd
    let validate_resp = orchestrator
        .execute(ScriptingRequestVO::validate_psd(psd.clone()))
        .expect("validate");
    let info = validate_resp.psd_info.expect("psd_info");
    assert_eq!(info.top_level_count, 3);

    // 2. ParsePsd
    let parse_resp = orchestrator
        .execute(ScriptingRequestVO::parse_psd(psd.clone()))
        .expect("parse");
    let layers = parse_resp.layers.expect("layers");
    assert_eq!(layers.len(), 3);

    // 3. ClassifyLayers
    let classify_resp = orchestrator
        .execute(ScriptingRequestVO::classify_layers(layers.clone()))
        .expect("classify");
    let classifications = classify_resp.classifications.expect("classifications");
    assert_eq!(classifications.len(), 3);
    assert_eq!(classifications[0].reveal_style, RevealStyleVO::None);
    assert_eq!(classifications[1].reveal_style, RevealStyleVO::Brush);
    // classifications[2] is also Brush (Layer 3)

    // 4. GenerateTimeline
    let timeline_resp = orchestrator
        .execute(
            ScriptingRequestVO::generate_timeline(layers.clone())
                .with_config(TimelineConfigVO::default()),
        )
        .expect("timeline");
    let timeline = timeline_resp.timeline.expect("timeline");
    assert_eq!(timeline.actions().len(), 3);

    // 5. GenerateManifest with full ManifestContextVO (preserving names, visibility, blend modes, masks)
    let dir = tempfile::tempdir().expect("tempdir");
    let out_file = dir.path().join("manual-manifest.json");
    let mut ctx = ManifestContextVO::from_layers(&layers);
    if let Some(vis) = ctx.visibility.as_mut() {
        vis.insert(layers[0].layer_id.value.clone(), false);
    }
    if let Some(blends) = ctx.blend_modes.as_mut() {
        blends.insert(layers[0].layer_id.value.clone(), "multiply".to_owned());
    }
    if let Some(masks) = ctx.mask_paths.as_mut() {
        masks.insert(
            layers[0].layer_id.value.clone(),
            "layer_1-mask.png".to_owned(),
        );
    }
    let manifest_resp = orchestrator
        .execute(
            ScriptingRequestVO::generate_manifest(timeline, ctx)
                .with_output_path(ManifestPathVO::new(out_file.to_string_lossy().into_owned()))
                .with_psd_path(psd.clone()),
        )
        .expect("manifest");
    let manual_path = manifest_resp.manifest_path.expect("path");
    let manual_manifest = ScriptingManifest::from_file(&manual_path.value).expect("read manifest");
    assert_eq!(manual_manifest.layers[0].name, "Layer 1");
    assert!(!manual_manifest.layers[0].visible);
    assert_eq!(manual_manifest.layers[0].blend_mode, "multiply");
    assert_eq!(
        manual_manifest.layers[0].mask_texture_path.as_deref(),
        Some("layer_1-mask.png")
    );

    // 6. Orchestrate with stage progress callback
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
        ScriptingOperationVO::ParsePsd,
        ScriptingOperationVO::ValidatePsd,
        ScriptingOperationVO::ClassifyLayers,
        ScriptingOperationVO::GenerateTimeline,
        ScriptingOperationVO::GenerateManifest,
        ScriptingOperationVO::Orchestrate,
    ] {
        let err = orchestrator
            .execute(ScriptingRequestVO::new(op))
            .unwrap_err();
        assert!(matches!(err, ScriptingError::InvalidRequest { .. }));
    }

    // GenerateManifest with timeline: Some(...) but neither manifest_context nor layer_bounds.
    let mut req = ScriptingRequestVO::new(ScriptingOperationVO::GenerateManifest);
    req.timeline = Some(TimelineEntity::default());
    let err = orchestrator.execute(req).unwrap_err();
    assert!(matches!(err, ScriptingError::InvalidRequest { .. }));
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

// ── Stub protocol tests for ScriptingCapability & ManifestWriter edge cases ──

struct StubClassifier {
    motion: String,
    source_direction: SourceDirection,
}

impl ILayerClassifierProtocol for StubClassifier {
    fn classify_layer(&self, layer: &LayerVO) -> LayerClassificationVO {
        LayerClassificationVO {
            category: layer.name.clone(),
            reveal_style: RevealStyleVO::Brush,
            reason: "stub".to_owned(),
            motion: self.motion.clone(),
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
                classification.motion.clear();
                classification.source_direction = SourceDirection::Center;
                results.push(classification);
                continue;
            }
            if classification.motion.is_empty() {
                classification.motion = "vertical".to_owned();
            }
            let axis = classification
                .motion
                .parse::<MotionAxis>()
                .map_err(ScriptingError::layer_classification)?;
            classification.source_direction =
                self.resolve_source_direction(layer, axis, last_source.get(&axis).copied());
            last_source.insert(axis, classification.source_direction);
            results.push(classification);
        }
        Ok(results)
    }
}

#[test]
fn integration_stub_classifier_defaults_empty_motion_alternates_and_rejects_invalid_motion() {
    // Empty motion defaults to "vertical" and empty source_direction triggers alternation.
    let layers = vec![
        make_layer("a", "l1", ZLayer::Middle),
        make_layer("b", "l2", ZLayer::Middle),
    ];
    // classify_layers now lives on ILayerClassifierProtocol (default impl).
    let stub: Arc<dyn ILayerClassifierProtocol> = Arc::new(StubClassifier {
        motion: String::new(),
        source_direction: SourceDirection::Bottom,
    });
    let res = stub.classify_layers(&layers).expect("classify with stub");
    assert_eq!(res[0].motion, "vertical");
    assert_eq!(res[0].source_direction, SourceDirection::Bottom);
    assert_eq!(res[1].motion, "vertical");
    assert_eq!(res[1].source_direction, SourceDirection::Top);

    // Invalid motion returns ScriptingError::LayerClassification.
    let bad_stub: Arc<dyn ILayerClassifierProtocol> = Arc::new(StubClassifier {
        motion: "spiral".to_owned(),
        source_direction: SourceDirection::Top,
    });
    let err = bad_stub.classify_layers(&layers).unwrap_err();
    assert!(matches!(err, ScriptingError::LayerClassification { .. }));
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
    // Actions come out in z-order (bottom first).
    assert_eq!(actions[0].layer_id, "l_bg");
    assert_eq!(actions[1].layer_id, "l_mid");
    assert_eq!(actions[2].layer_id, "l_top");

    // BE-S3-009: each action keeps its OWN classification even though the
    // input order was unsorted (bg is static background; mid/top are Drag
    // with alternating vertical source directions assigned in input order).
    let by_id = |id: &str| {
        classifications
            .iter()
            .zip(layers.iter())
            .find(|(_, layer)| layer.layer_id.value == id)
            .map(|(c, _)| c.clone())
            .expect("classification for layer")
    };
    for action in actions {
        let own = by_id(&action.layer_id);
        assert_eq!(
            action.reveal_style, own.reveal_style,
            "{} reveal",
            action.layer_id
        );
        assert_eq!(action.motion, own.motion, "{} motion", action.layer_id);
        assert_eq!(
            action.source_direction, own.source_direction,
            "{} direction",
            action.layer_id
        );
    }

    // Timing with each layer's own classification: bg is static (no reveal),
    // so mid starts at the intro beat; top follows one Drag reveal later.
    // The negative hold_after_reveal is clamped to 0.0.
    let first_start = INTRO_DURATION + INTRO_ZOOM_DURATION;
    let step = DRAG_DURATION + CLIP_MASK_DURATION_SECONDS;
    assert!(
        (actions[0].start_time - first_start).abs() < 1e-9,
        "l_bg start"
    );
    assert_eq!(
        actions[0].duration, 0.0,
        "background has no reveal duration"
    );
    assert!(
        (actions[1].start_time - first_start).abs() < 1e-9,
        "l_mid start"
    );
    assert!(
        (actions[2].start_time - (first_start + step)).abs() < 1e-9,
        "l_top start"
    );
}

#[test]
fn integration_manifest_writer_edge_cases_and_manifest_io_helpers() {
    let writer = CapabilitiesManifestWriter::new();

    // Missing layer_bounds returns ScriptingError::ScriptingManifest.
    let timeline = TimelineEntity::new(
        Some(FrameRate::new(30.0)),
        Some(Duration::from_seconds(5.0)),
        vec![
            TimelineAction {
                layer_id: "l1".to_owned(),
                start_time: 1.0,
                duration: 1.5,
                reveal_style: RevealStyleVO::Brush,
                motion: "horizontal".to_owned(),
                source_direction: SourceDirection::Left,
                clip_duration: 0.25,
            },
            TimelineAction {
                layer_id: "l1".to_owned(),
                start_time: 2.0,
                duration: 2.0,
                reveal_style: RevealStyleVO::Brush,
                motion: "horizontal".to_owned(),
                source_direction: SourceDirection::Left,
                clip_duration: 0.5,
            },
        ],
    );
    let err = writer
        .generate_manifest(&timeline, &ManifestContextVO::default(), None, None)
        .unwrap_err();
    assert!(matches!(err, ScriptingError::ScriptingManifest { .. }));

    // Multi-action grouping per layer_id + context.psd_path fallback when psd_path arg is None.
    let mut bounds = HashMap::new();
    bounds.insert(
        "l1".to_owned(),
        Rect2D {
            x: 0.0,
            y: 0.0,
            width: 50.0,
            height: 50.0,
        },
    );
    let ctx = ManifestContextVO {
        psd_path: Some("fallback/doc.psd".to_owned()),
        layer_bounds: bounds,
        ..ManifestContextVO::default()
    };
    let manifest = writer
        .generate_manifest(&timeline, &ctx, Some(FrameRate::new(30.0)), None)
        .expect("grouped manifest");
    assert_eq!(manifest.psd_path.as_deref(), Some("fallback/doc.psd"));
    assert_eq!(manifest.layers.len(), 1);
    // min_start=1.0 (frame 30), reveal_end=4.0, clip=0.5 -> window_end=4.5 (frame 135), dur=3.0
    assert_eq!(manifest.layers[0].visible_range, (30, 135));
    assert_eq!(manifest.layers[0].duration, 3.0);
    assert_eq!(manifest.layers[0].clip_duration, 0.5);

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
fn final_animated_layer_gets_configured_hold_before_outro() {
    let layers = vec![
        make_layer("background", "bg", ZLayer::Bottom),
        make_layer("design", "fg", ZLayer::Topmost),
    ];
    let classes = CapabilitiesLayerClassifier::new()
        .classify_layers(&layers)
        .unwrap();
    let calc = CapabilitiesTimelineCalculator::new();
    for hold in [0.0, 1.75] {
        let timeline = calc
            .build_timeline(
                &layers,
                &classes,
                Some(TimelineConfigVO {
                    fps: 30.0,
                    hold_after_reveal: hold,
                }),
            )
            .unwrap();
        let last = timeline
            .actions()
            .iter()
            .rev()
            .find(|a| a.reveal_style != RevealStyleVO::None)
            .unwrap();
        assert!(
            (timeline.duration()
                - (last.start_time
                    + last.duration
                    + last.clip_duration
                    + hold
                    + psd_scripting::OUTRO_DURATION))
                .abs()
                < 1e-9
        );
    }
}
