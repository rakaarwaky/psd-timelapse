//! Dogfood test verifying state-only CLI command paths stay GPU-free and fast.

use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::{ISystemAggregate, SystemContainer, SystemOperationVO, SystemRequestVO};

#[test]
fn dogfood_state_only_paths_do_not_initialize_pipeline() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = SystemContainer::default();
    let agg: Arc<dyn ISystemAggregate> = container.aggregate();
    use std::sync::Arc;

    // 1. LoadConfig
    let cfg = agg
        .execute(SystemRequestVO::load_config())
        .expect("LoadConfig");
    assert!(cfg.config.is_some());

    // 2. GetState
    let state = agg
        .execute(SystemRequestVO::get_state(None))
        .expect("GetState");
    assert_eq!(state.state, Some(PipelineStage::Idle));

    // 3. InitWorkspace
    let init = agg
        .execute(SystemRequestVO {
            operation: SystemOperationVO::InitWorkspace,
            target_dir: Some(FilePath::from(dir.path().to_path_buf())),
            ..SystemRequestVO::default()
        })
        .expect("InitWorkspace");
    assert!(init.workspace_init.is_some());

    // 4. ListRuns & GetQueuedCount
    let runs = agg.execute(SystemRequestVO::list_runs()).expect("ListRuns");
    assert!(runs.runs_list.is_some());

    let queued = agg
        .execute(SystemRequestVO {
            operation: SystemOperationVO::GetQueuedCount,
            ..SystemRequestVO::default()
        })
        .expect("GetQueuedCount");
    assert_eq!(queued.runs_list.expect("list").len(), 0);

    // Pipeline must still be inactive (deferred container never constructed)
    assert!(!container.pipeline.active());
}
