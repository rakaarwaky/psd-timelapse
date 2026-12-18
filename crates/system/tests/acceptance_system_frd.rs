//! Acceptance tests covering FR-SYSTEM-001 through FR-SYSTEM-006.

use std::sync::Arc;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::{
    ISystemAggregate, RenderRequestVO, SystemContainer, SystemOperationVO, SystemRequestVO,
};

#[test]
fn acceptance_fr_system_001_006_validation_and_state_contracts() {
    let dir = tempfile::tempdir().expect("tempdir");
    let cfg_path = dir.path().join("config.json");
    std::fs::write(&cfg_path, r#"{"schema_version": 1, "preset": "ultrafast"}"#).expect("write");

    let container = SystemContainer::new(psd_system::SystemContainerOverrides {
        config_path: Some(FilePath::from(cfg_path)),
        ..psd_system::SystemContainerOverrides::default()
    });
    let agg: Arc<dyn ISystemAggregate> = container.aggregate();

    // FR-SYSTEM-001: Configuration
    let cfg = agg
        .execute(SystemRequestVO::load_config())
        .expect("load_config")
        .config
        .expect("config");
    assert_eq!(cfg.preset.value, "ultrafast");

    // FR-SYSTEM-006: Missing PSD rejected before workspace creation
    let missing_psd = dir.path().join("missing.psd");
    let bad_req = RenderRequestVO::new(missing_psd).expect("vo");
    let err = agg
        .execute(SystemRequestVO::start_render(bad_req, None))
        .expect_err("missing psd must fail");
    assert!(err.to_string().contains("not found"));

    // FR-SYSTEM-003 / 005: Idle progress and state
    let state = agg
        .execute(SystemRequestVO::get_state(None))
        .expect("get_state")
        .state
        .expect("state");
    assert_eq!(state, PipelineStage::Idle);

    let prog = agg
        .execute(SystemRequestVO {
            operation: SystemOperationVO::GetProgress,
            ..SystemRequestVO::default()
        })
        .expect("get_progress")
        .progress
        .expect("progress");
    assert!((prog.percent() - 0.0).abs() < f64::EPSILON);
}
