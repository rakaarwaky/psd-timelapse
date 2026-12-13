//! End-to-end test: full Scripting request lifecycle through `ScriptingContainer` (AES704).

use std::path::PathBuf;

use psd_scripting::{
    ManifestContextVO, RevealStyleVO, ScriptingAggregate, ScriptingContainer, ScriptingError,
    ScriptingManifest, ScriptingRequestVO,
};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn fixture_vo(name: &str) -> PsdFilePathVO {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

#[test]
fn e2e_scripting_full_request_lifecycle() {
    let container = ScriptingContainer::new();
    let orchestrator = container.orchestrator();
    let psd = fixture_vo("sycan-front-shirt.psd");

    let info = orchestrator
        .execute(ScriptingRequestVO::validate_psd(psd.clone()))
        .expect("validate")
        .psd_info
        .expect("psd_info");
    assert_eq!((info.width, info.height), (1500, 1500));
    assert_eq!(info.top_level_count, 5);

    let layers = orchestrator
        .execute(ScriptingRequestVO::parse_psd(psd.clone()))
        .expect("parse")
        .layers
        .expect("layers");
    assert_eq!(layers.len(), 5);
    assert_eq!(layers[0].name, "mockup only hoodie");

    let classifications = orchestrator
        .execute(ScriptingRequestVO::classify_layers(layers.clone()))
        .expect("classify")
        .classifications
        .expect("classifications");
    assert_eq!(classifications[0].reveal_style, RevealStyleVO::None);
    assert_eq!(classifications[1].reveal_style, RevealStyleVO::Brush);
    assert_eq!(classifications[3].reveal_style, RevealStyleVO::Drag);

    let timeline = orchestrator
        .execute(ScriptingRequestVO::generate_timeline(layers.clone()))
        .expect("timeline")
        .timeline
        .expect("timeline");
    assert_eq!(timeline.actions().len(), 5);

    let dir = tempfile::tempdir().expect("tempdir");
    let manual_out = dir.path().join("e2e-manual.json");
    let ctx = ManifestContextVO::from_layers(&layers);
    let manual_path = orchestrator
        .execute(
            ScriptingRequestVO::generate_manifest(timeline, ctx)
                .with_output_path(ManifestPathVO::new(
                    manual_out.to_string_lossy().into_owned(),
                ))
                .with_psd_path(psd.clone()),
        )
        .expect("generate_manifest")
        .manifest_path
        .expect("manifest_path");
    let manual_manifest =
        ScriptingManifest::from_file(&manual_path.value).expect("read manual manifest");
    assert_eq!(manual_manifest.layers.len(), 5);
    assert_eq!(manual_manifest.layers[0].name, "mockup only hoodie");

    let orch_out = dir.path().join("e2e-orchestrated.json");
    let orch_path = orchestrator
        .execute(
            ScriptingRequestVO::orchestrate(psd)
                .with_output_path(ManifestPathVO::new(orch_out.to_string_lossy().into_owned())),
        )
        .expect("orchestrate")
        .manifest_path
        .expect("manifest_path");
    let orch_manifest =
        ScriptingManifest::from_file(&orch_path.value).expect("read orchestrated manifest");
    assert_eq!(manual_manifest, orch_manifest);
}

#[test]
fn e2e_scripting_error_lifecycle() {
    let container = ScriptingContainer::new();
    let orchestrator = container.orchestrator();

    let err_empty = orchestrator
        .execute(ScriptingRequestVO::orchestrate(fixture_vo("empty.psd")))
        .unwrap_err();
    assert!(matches!(err_empty, ScriptingError::PsdValidation { .. }));

    let err_corrupt = orchestrator
        .execute(ScriptingRequestVO::orchestrate(fixture_vo("corrupt.psd")))
        .unwrap_err();
    assert!(matches!(err_corrupt, ScriptingError::PsdParse { .. }));
}
