//! Contract tests verifying all 6 `ISystem*Protocol` implementations and `ISystemAggregate`.

use std::sync::Arc;

use psd_compositor::root_compositor_container::CompositorContainer;
use psd_render::root_render_container::RenderContainer;
use psd_shared::taxonomy_common_vo::Uuid;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage, PsdToMp4Config};
use psd_system::{
    CapabilitiesSystemConfiguration, CapabilitiesSystemEvidence, CapabilitiesSystemLogging,
    CapabilitiesSystemPipeline, CapabilitiesSystemProgress, CapabilitiesSystemWorkspace,
    ISystemAggregate, ISystemConfigurationProtocol, ISystemEvidenceProtocol,
    ISystemLoggingProtocol, ISystemPipelineProtocol, ISystemProgressProtocol,
    ISystemWorkspaceProtocol, MessageVO, SystemContainer, SystemOperationVO, SystemRequestVO,
};

#[test]
fn contract_all_six_system_protocols_have_concrete_implementations() {
    let dir = tempfile::tempdir().expect("tempdir");
    let log_path = dir.path().join("app.log");

    let cfg: Arc<dyn ISystemConfigurationProtocol> =
        Arc::new(CapabilitiesSystemConfiguration::new(None));
    let ws: Arc<dyn ISystemWorkspaceProtocol> = Arc::new(CapabilitiesSystemWorkspace::new());
    let prog: Arc<dyn ISystemProgressProtocol> = Arc::new(CapabilitiesSystemProgress::new());
    let logging: Arc<dyn ISystemLoggingProtocol> = Arc::new(CapabilitiesSystemLogging::new(
        "contract_test",
        Some(&log_path),
        1,
    ));
    let evidence: Arc<dyn ISystemEvidenceProtocol> =
        Arc::new(CapabilitiesSystemEvidence::new(Arc::clone(&logging)));

    let compositor = CompositorContainer::default();
    let renderer = RenderContainer::new("ffmpeg", Some("cpu"));
    let pipeline: Arc<dyn ISystemPipelineProtocol> = Arc::new(CapabilitiesSystemPipeline::new(
        compositor.orchestrator(),
        renderer.aggregate(),
        PsdToMp4Config::default(),
    ));

    assert!(cfg.load().is_ok());
    let run_id = Uuid::new();
    let snap = prog.snapshot(
        run_id,
        PipelineProgress::new(PipelineStage::Planning, 1, 2, "plan"),
    );
    assert!(snap.percent() > 0.0);
    prog.reset(run_id);

    logging.info("contract test log line");
    let _ = evidence.record_error(run_id, &MessageVO::new("probe"), "TEST", "planning");
    assert!(!pipeline.active());
    let _ = ws;
}

#[test]
fn contract_system_aggregate_single_execute_entry_point() {
    let container = SystemContainer::default();
    let agg: Arc<dyn ISystemAggregate> = container.aggregate();

    let cfg_resp = agg
        .execute(SystemRequestVO::load_config())
        .expect("LoadConfig");
    assert_eq!(cfg_resp.operation, SystemOperationVO::LoadConfig);
    assert!(cfg_resp.config.is_some());

    let state_resp = agg
        .execute(SystemRequestVO::get_state(None))
        .expect("GetState");
    assert_eq!(state_resp.state, Some(PipelineStage::Idle));
}
