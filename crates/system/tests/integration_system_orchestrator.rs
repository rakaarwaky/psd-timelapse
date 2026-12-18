//! Integration tests for `SystemOrchestrator` lifecycle, queueing, cancel, and retry.

use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use std::time::Duration as StdDuration;

use psd_shared::taxonomy_common_error::CommonDomainError;
use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount, FrameRate, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_system::{
    ISystemConfigurationProtocol, ISystemPipelineProtocol, PipelineProgressCallback,
    RenderRequestVO, SystemConfigVO, SystemContainer, SystemContainerOverrides, SystemDomainError,
    SystemPipelineResultVO, SystemRequestVO,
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
    in_flight: AtomicBool,
    cancelled: AtomicBool,
    fail_next: AtomicBool,
    gate: Option<(Mutex<bool>, Condvar)>,
}

struct InFlightGuard<'a>(&'a AtomicBool);
impl Drop for InFlightGuard<'_> {
    fn drop(&mut self) {
        self.0.store(false, Ordering::SeqCst);
    }
}

impl StubPipeline {
    fn immediate() -> Self {
        Self {
            calls: AtomicUsize::new(0),
            in_flight: AtomicBool::new(false),
            cancelled: AtomicBool::new(false),
            fail_next: AtomicBool::new(false),
            gate: None,
        }
    }

    fn blocking() -> Self {
        Self {
            calls: AtomicUsize::new(0),
            in_flight: AtomicBool::new(false),
            cancelled: AtomicBool::new(false),
            fail_next: AtomicBool::new(false),
            gate: Some((Mutex::new(false), Condvar::new())),
        }
    }

    fn failing() -> Self {
        Self {
            calls: AtomicUsize::new(0),
            in_flight: AtomicBool::new(false),
            cancelled: AtomicBool::new(false),
            fail_next: AtomicBool::new(true),
            gate: None,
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
        self.in_flight.load(Ordering::SeqCst)
    }

    fn render(
        &self,
        _run_id: Uuid,
        request: &RenderRequestVO,
        progress_callback: PipelineProgressCallback,
    ) -> Result<SystemPipelineResultVO, SystemDomainError> {
        self.in_flight.store(true, Ordering::SeqCst);
        let _guard = InFlightGuard(&self.in_flight);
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
        if self.fail_next.swap(false, Ordering::SeqCst) {
            return Err(SystemDomainError::Pipeline("simulated failure".into()));
        }
        Ok(SystemPipelineResultVO {
            video_path: out,
            scripting_manifest_path: FilePath::new("scripting.json"),
            animator_manifest_path: FilePath::new("animator.json"),
            total_frames: FrameCount::new(4),
            frame_rate: FrameRate::new(30.0),
            png_sequence: request.png_sequence,
        })
    }

    fn cancel(&self) -> bool {
        self.cancelled.store(true, Ordering::SeqCst);
        self.release();
        true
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
        .execute(SystemRequestVO::retry_render(Some(handle.run_id), None))
        .expect("retry_render");
    let retry_handle = retry_resp.handle.expect("retry handle");
    let retry_res = agg
        .execute(SystemRequestVO::wait_for_completion_with_timeout(
            retry_handle.run_id,
            Duration::from_seconds(5.0),
        ))
        .expect("wait retry")
        .result
        .expect("retry result");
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
    assert!(container.orchestrator.cancel_render(Some(h2.run_id)));
    let queued = container
        .aggregate()
        .execute(SystemRequestVO::get_queued_count())
        .expect("get_queued_count");
    assert_eq!(queued.queued_count(), Some(0));

    // Cancel active job
    assert!(container.orchestrator.cancel_render(Some(h1.run_id)));

    let r1 = container
        .orchestrator
        .wait_for_completion(h1.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait cancelled");
    assert_eq!(r1.state, PipelineStage::Cancelled);
    assert!(!r1.completed());
}

#[test]
fn integration_wait_for_completion_timeout_returns_pipeline_timeout() {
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
    let agg = container.aggregate();

    let req = RenderRequestVO::new(psd).expect("req");
    let handle = container
        .orchestrator
        .start_render(req, None)
        .expect("start");

    let err = agg
        .execute(SystemRequestVO::wait_for_completion_with_timeout(
            handle.run_id,
            Duration::from_seconds(0.05),
        ))
        .expect_err("must time out");
    assert!(matches!(
        err,
        SystemDomainError::Common(CommonDomainError::PipelineTimeout(_))
    ));

    stub.release();
    let _ = container
        .orchestrator
        .wait_for_completion(handle.run_id, Some(Duration::from_seconds(5.0)));
}

#[test]
fn integration_drain_queue_executes_queued_job_after_active_finishes() {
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
    let h2 = container
        .orchestrator
        .start_render(req, None)
        .expect("second queued");
    assert!(h2.queued);

    // Release blocking gate so first finishes and drain_queue runs the second
    stub.release();

    let r1 = container
        .orchestrator
        .wait_for_completion(h1.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait r1");
    let r2 = container
        .orchestrator
        .wait_for_completion(h2.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait r2");
    assert!(r1.completed());
    assert!(r2.completed());
    assert_eq!(stub.calls.load(Ordering::SeqCst), 2);
}

#[test]
fn integration_retry_render_errors_and_retries_after_failure() {
    let dir = tempfile::tempdir().expect("tempdir");
    let psd = dir.path().join("demo.psd");
    std::fs::write(&psd, b"8BPS").expect("write psd");

    let cfg = SystemConfigVO {
        output_dir: FilePath::from(dir.path().join("out")),
        workspace_dir: FilePath::from(dir.path().join("ws")),
        ..SystemConfigVO::default()
    };

    let stub = Arc::new(StubPipeline::failing());
    let container = SystemContainer::new(SystemContainerOverrides {
        configuration: Some(Arc::new(TestConfig { cfg })),
        pipeline: Some(stub.clone()),
        ..SystemContainerOverrides::default()
    });

    // No prior run -> UnknownRun
    let err = container
        .orchestrator
        .retry_render(None, None)
        .expect_err("retry with no prior run must fail");
    assert!(matches!(err, SystemDomainError::UnknownRun(_)));

    let req = RenderRequestVO::new(psd).expect("req");
    let h1 = container
        .orchestrator
        .start_render(req, None)
        .expect("start failing");
    let r1 = container
        .orchestrator
        .wait_for_completion(h1.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait r1");
    assert_eq!(r1.state, PipelineStage::Failed);

    // Mismatched run_id -> UnknownRun
    let err = container
        .orchestrator
        .retry_render(Some(Uuid::new()), None)
        .expect_err("retry with unknown run_id must fail");
    assert!(matches!(err, SystemDomainError::UnknownRun(_)));

    // Retry matching failed run succeeds
    let h2 = container
        .orchestrator
        .retry_render(Some(h1.run_id), None)
        .expect("retry after failure");
    let r2 = container
        .orchestrator
        .wait_for_completion(h2.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait r2");
    assert!(r2.completed());
    assert_eq!(stub.calls.load(Ordering::SeqCst), 2);
}

#[test]
fn integration_get_progress_unknown_run_and_cancel_idle_or_unknown() {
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
        pipeline: Some(stub),
        ..SystemContainerOverrides::default()
    });

    // Cancel while idle -> false
    assert!(!container.orchestrator.cancel_render(None));
    assert!(!container.orchestrator.cancel_render(Some(Uuid::new())));

    let req = RenderRequestVO::new(psd).expect("req");
    let h1 = container
        .orchestrator
        .start_render(req, None)
        .expect("start");
    let _ = container
        .orchestrator
        .wait_for_completion(h1.run_id, Some(Duration::from_seconds(5.0)))
        .expect("wait");

    // get_progress with unknown run_id -> UnknownRun
    let err = container
        .orchestrator
        .get_progress(Some(Uuid::new()))
        .expect_err("unknown run_id must error");
    assert!(matches!(err, SystemDomainError::UnknownRun(_)));
}

#[test]
fn integration_cleanup_on_failure_toggles_partial_output_removal() {
    for cleanup_on_failure in [true, false] {
        let dir = tempfile::tempdir().expect("tempdir");
        let psd = dir.path().join("demo.psd");
        std::fs::write(&psd, b"8BPS").expect("write psd");

        let cfg = SystemConfigVO {
            output_dir: FilePath::from(dir.path().join("out")),
            workspace_dir: FilePath::from(dir.path().join("ws")),
            cleanup_on_failure,
            ..SystemConfigVO::default()
        };

        let stub = Arc::new(StubPipeline::failing());
        let container = SystemContainer::new(SystemContainerOverrides {
            configuration: Some(Arc::new(TestConfig { cfg })),
            pipeline: Some(stub),
            ..SystemContainerOverrides::default()
        });

        let req = RenderRequestVO::new(psd).expect("req");
        let handle = container
            .orchestrator
            .start_render(req, None)
            .expect("start");
        let out_path = handle.output_path.expect("output_path");
        let res = container
            .orchestrator
            .wait_for_completion(handle.run_id, Some(Duration::from_seconds(5.0)))
            .expect("wait");
        assert_eq!(res.state, PipelineStage::Failed);

        let exists = std::path::Path::new(&out_path.value).exists();
        assert_eq!(
            exists, !cleanup_on_failure,
            "cleanup_on_failure={cleanup_on_failure} partial output exists={exists}"
        );
    }
}
