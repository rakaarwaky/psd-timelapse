//! Integration tests for `SystemOrchestrator` lifecycle, queueing, cancel, and retry.

use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use std::time::Duration as StdDuration;

use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_system::{
    ISystemConfigurationProtocol, ISystemPipelineProtocol, PipelineProgressCallback,
    RenderRequestVO, SystemConfigVO, SystemContainer, SystemContainerOverrides, SystemDomainError,
    SystemOperationVO, SystemPipelineResultVO, SystemRequestVO, ToggleVO,
};

struct TestConfig {
    cfg: SystemConfigVO,
}

impl ISystemConfigurationProtocol for TestConfig {
    fn load(&self) -> Result<SystemConfigVO, SystemDomainError> {
        Ok(self.cfg.clone())
    }
}

struct StubPipeline {
    calls: AtomicUsize,
    cancelled: AtomicBool,
    gate: Option<(Mutex<bool>, Condvar)>,
}

impl StubPipeline {
    fn immediate() -> Self {
        Self {
            calls: AtomicUsize::new(0),
            cancelled: AtomicBool::new(false),
            gate: None,
        }
    }

    fn blocking() -> Self {
        Self {
            calls: AtomicUsize::new(0),
            cancelled: AtomicBool::new(false),
            gate: Some((Mutex::new(false), Condvar::new())),
        }
    }

    fn release(&self) {
        if let Some((lock, cvar)) = &self.gate {
            let mut started = lock.lock().expect("lock");
            *started = true;
            cvar.notify_all();
        }
    }
}

impl ISystemPipelineProtocol for StubPipeline {
    fn active(&self) -> bool {
        false
    }

    fn render(
        &self,
        _run_id: Uuid,
        request: &RenderRequestVO,
        progress_callback: PipelineProgressCallback,
    ) -> Result<SystemPipelineResultVO, SystemDomainError> {
        self.calls.fetch_add(1, Ordering::SeqCst);
        progress_callback(PipelineProgress::new(
            PipelineStage::Compositing,
            1,
            2,
            "compositing",
        ));
        if let Some((lock, cvar)) = &self.gate {
            let mut released = lock.lock().expect("lock");
            while !*released && !self.cancelled.load(Ordering::SeqCst) {
                let (g, _) = cvar
                    .wait_timeout(released, StdDuration::from_millis(20))
                    .expect("wait");
                released = g;
            }
        }
        if self.cancelled.load(Ordering::SeqCst) {
            return Err(SystemDomainError::Pipeline("cancelled".into()));
        }
        let out = request.output_path.clone().expect("prepared output_path");
        std::fs::write(&out.value, b"stub-mp4").expect("write stub output");
        Ok(SystemPipelineResultVO {
            video_path: out,
            scripting_manifest_path: FilePath::new("scripting.json"),
            animator_manifest_path: FilePath::new("animator.json"),
            total_frames: FrameCount::new(4),
            frame_rate: FrameRate::new(30.0),
            png_sequence: request.png_sequence,
        })
    }

    fn cancel(&self) -> ToggleVO {
        self.cancelled.store(true, Ordering::SeqCst);
        self.release();
        ToggleVO::new(true)
    }
}

#[test]
fn integration_orchestrator_start_wait_and_retry() {
    let dir = tempfile::tempdir().expect("tempdir");
    let psd = dir.path().join("demo.psd");
    std::fs::write(&psd, b"8BPS").expect("write psd");

    let cfg = SystemConfigVO {
        output_dir: FilePath::from(dir.path().join("out")),
        workspace_dir: FilePath::from(dir.path().join("ws")),
        ..SystemConfigVO::default()
    };

    let stub = Arc::new(StubPipeline::immediate());
    let container = SystemContainer::new(SystemContainerOverrides {
        configuration: Some(Arc::new(TestConfig { cfg })),
        pipeline: Some(stub.clone()),
        ..SystemContainerOverrides::default()
    });
    let agg = container.aggregate();

    let req = RenderRequestVO::new(psd).expect("valid req");
    let start_resp = agg
        .execute(SystemRequestVO::start_render(req, None))
        .expect("start_render");
    let handle = start_resp.handle.expect("handle");
    assert!(!handle.queued);

    let wait_resp = agg
        .execute(SystemRequestVO::wait_for_completion(handle.run_id))
        .expect("wait_for_completion");
    let res = wait_resp.result.expect("result");
    assert!(res.completed());
    assert_eq!(res.state, PipelineStage::Completed);
    assert_eq!(stub.calls.load(Ordering::SeqCst), 1);

    // Retry immediately after terminal state
    let retry_resp = agg
        .execute(SystemRequestVO {
            operation: SystemOperationVO::RetryRender,
            run_id: Some(handle.run_id),
            ..SystemRequestVO::default()
        })
        .expect("retry_render");
    let retry_handle = retry_resp.handle.expect("retry handle");
    let retry_res = container
        .orchestrator
        .wait_for_completion(retry_handle.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait retry");
    assert!(retry_res.completed());
    assert_eq!(stub.calls.load(Ordering::SeqCst), 2);
}

#[test]
fn integration_orchestrator_queues_and_cancels_active_run() {
    let dir = tempfile::tempdir().expect("tempdir");
    let psd = dir.path().join("demo.psd");
    std::fs::write(&psd, b"8BPS").expect("write psd");

    let cfg = SystemConfigVO {
        output_dir: FilePath::from(dir.path().join("out")),
        workspace_dir: FilePath::from(dir.path().join("ws")),
        ..SystemConfigVO::default()
    };

    let stub = Arc::new(StubPipeline::blocking());
    let container = SystemContainer::new(SystemContainerOverrides {
        configuration: Some(Arc::new(TestConfig { cfg })),
        pipeline: Some(stub.clone()),
        ..SystemContainerOverrides::default()
    });

    let req = RenderRequestVO::new(psd).expect("req");
    let h1 = container
        .orchestrator
        .start_render(req.clone(), None)
        .expect("first start");
    assert!(!h1.queued);

    let h2 = container
        .orchestrator
        .start_render(req, None)
        .expect("second queued");
    assert!(h2.queued);
    assert_eq!(h2.state, PipelineStage::Queued);

    // Cancel queued job first
    assert!(container.orchestrator.cancel_render(Some(h2.run_id)).value);
    // Cancel active job
    assert!(container.orchestrator.cancel_render(Some(h1.run_id)).value);

    let r1 = container
        .orchestrator
        .wait_for_completion(h1.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait cancelled");
    assert_eq!(r1.state, PipelineStage::Cancelled);
    assert!(!r1.completed());
}
