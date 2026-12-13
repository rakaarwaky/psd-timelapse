//! Integration tests for `ScriptingCapability` and `ScriptingOrchestrator` DI wiring.

use std::collections::HashMap;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use psd_scripting::{
    CapabilitiesCraftPsdAdapter, CapabilitiesLayerClassifier, CapabilitiesScriptingManifestWriter,
    CapabilitiesTimelineCalculator, ILayerClassifierProtocol, IManifestWriterProtocol,
    IPsdInputProtocol, IScriptingProtocol, ITimelineCalculatorProtocol, RevealStyleVO,
    ScriptingAggregate, ScriptingCapability, ScriptingError, ScriptingManifest,
    ScriptingOperationVO, ScriptingOrchestrator, ScriptingRequestVO, StageProgressCallback,
    TimelineConfigVO,
};
use psd_shared::taxonomy_common_vo::Rect2D;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn fixture_vo(name: &str) -> PsdFilePathVO {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

fn build_orchestrator() -> ScriptingOrchestrator {
    let psd_adapter: Arc<dyn IPsdInputProtocol> = Arc::new(CapabilitiesCraftPsdAdapter::new());
    let layer_classifier: Arc<dyn ILayerClassifierProtocol> =
        Arc::new(CapabilitiesLayerClassifier::new());
    let timeline_calculator: Arc<dyn ITimelineCalculatorProtocol> =
        Arc::new(CapabilitiesTimelineCalculator::new());
    let manifest_writer: Arc<dyn IManifestWriterProtocol> =
        Arc::new(CapabilitiesScriptingManifestWriter::new());
    let capability: Arc<dyn IScriptingProtocol> = Arc::new(ScriptingCapability::new(
        Arc::clone(&psd_adapter),
        layer_classifier,
        timeline_calculator,
        manifest_writer,
    ));
    ScriptingOrchestrator::new(psd_adapter, capability)
}

#[test]
fn integration_aggregate_executes_all_six_operations() {
    let orchestrator = build_orchestrator();
    let psd = fixture_vo("sycan-front-shirt.psd");

    // 1. ValidatePsd
    let mut validate_req = ScriptingRequestVO::new(ScriptingOperationVO::ValidatePsd);
    validate_req.psd_path = Some(psd.clone());
    let validate_resp = orchestrator.execute(validate_req).expect("validate");
    let info = validate_resp.psd_info.expect("psd_info");
    assert_eq!(info.top_level_count, 5);

    // 2. ParsePsd
    let mut parse_req = ScriptingRequestVO::new(ScriptingOperationVO::ParsePsd);
    parse_req.psd_path = Some(psd.clone());
    let parse_resp = orchestrator.execute(parse_req).expect("parse");
    let layers = parse_resp.layers.expect("layers");
    assert_eq!(layers.len(), 5);

    // 3. ClassifyLayers
    let mut classify_req = ScriptingRequestVO::new(ScriptingOperationVO::ClassifyLayers);
    classify_req.layers = Some(layers.clone());
    let classify_resp = orchestrator.execute(classify_req).expect("classify");
    let classifications = classify_resp.classifications.expect("classifications");
    assert_eq!(classifications.len(), 5);
    assert_eq!(classifications[0].reveal_style, RevealStyleVO::None);
    assert_eq!(classifications[1].reveal_style, RevealStyleVO::Brush);
    assert_eq!(classifications[3].reveal_style, RevealStyleVO::Drag);

    // 4. GenerateTimeline
    let mut timeline_req = ScriptingRequestVO::new(ScriptingOperationVO::GenerateTimeline);
    timeline_req.layers = Some(layers.clone());
    timeline_req.config = Some(TimelineConfigVO::default());
    let timeline_resp = orchestrator.execute(timeline_req).expect("timeline");
    let timeline = timeline_resp.timeline.expect("timeline");
    assert_eq!(timeline.actions().len(), 5);

    // 5. GenerateManifest
    let dir = tempfile::tempdir().expect("tempdir");
    let out_file = dir.path().join("manual-manifest.json");
    let mut bounds_map = HashMap::new();
    for layer in &layers {
        bounds_map.insert(
            layer.layer_id.value.clone(),
            Rect2D {
                x: layer.bounds.x,
                y: layer.bounds.y,
                width: layer.bounds.width,
                height: layer.bounds.height,
            },
        );
    }
    let mut manifest_req = ScriptingRequestVO::new(ScriptingOperationVO::GenerateManifest);
    manifest_req.timeline = Some(timeline);
    manifest_req.layer_bounds = Some(bounds_map);
    manifest_req.output_path = Some(ManifestPathVO::new(out_file.to_string_lossy().into_owned()));
    manifest_req.psd_path = Some(psd.clone());
    let manifest_resp = orchestrator.execute(manifest_req).expect("manifest");
    assert!(PathBuf::from(&manifest_resp.manifest_path.expect("path").value).is_file());

    // 6. Orchestrate with stage progress callback
    let stages: Arc<Mutex<Vec<String>>> = Arc::new(Mutex::new(Vec::new()));
    let stages_clone = Arc::clone(&stages);
    let callback = StageProgressCallback::new(move |stage: &str| {
        if let Ok(mut guard) = stages_clone.lock() {
            guard.push(stage.to_owned());
        }
    });

    let orch_out = dir.path().join("orchestrated-manifest.json");
    let mut orch_req = ScriptingRequestVO::new(ScriptingOperationVO::Orchestrate);
    orch_req.psd_path = Some(psd);
    orch_req.output_path = Some(ManifestPathVO::new(orch_out.to_string_lossy().into_owned()));
    orch_req.stage_progress = Some(callback);
    let orch_resp = orchestrator.execute(orch_req).expect("orchestrate");
    let orch_path = orch_resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&orch_path.value).expect("read manifest");
    let parsed: ScriptingManifest = serde_json::from_str(&raw).expect("parse manifest");
    assert_eq!(parsed.layers.len(), 5);

    let recorded = stages.lock().expect("lock stages").clone();
    assert_eq!(recorded, vec!["parse", "classify", "timeline", "manifest"]);
}

#[test]
fn integration_aggregate_rejects_missing_required_request_fields() {
    let orchestrator = build_orchestrator();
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
}

#[test]
fn integration_directory_output_path_writes_named_manifest() {
    let orchestrator = build_orchestrator();
    let dir = tempfile::tempdir().expect("tempdir");
    let psd = fixture_vo("sycan-pants.psd");
    let written = orchestrator
        .orchestrate(
            &psd,
            None,
            Some(&ManifestPathVO::new(
                dir.path().to_string_lossy().into_owned(),
            )),
            None,
        )
        .expect("orchestrate into dir");
    assert!(
        written
            .value
            .ends_with("scripting-manifest-sycan-pants.json"),
        "unexpected manifest path: {}",
        written.value
    );
    assert!(PathBuf::from(&written.value).is_file());
}
