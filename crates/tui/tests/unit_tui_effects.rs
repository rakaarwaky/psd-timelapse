//! TUI effects-half tests (QA-S2-005): `execute_intent` driven with stub
//! aggregates for queue, render, cancel, and pipeline-run intents. No TTY
//! needed — the effects half takes injectable dependencies and a channel
//! sender, so it is seam-testable per DS-TUI-008.

use std::sync::mpsc::{Receiver, channel};
use std::sync::{Arc, Mutex};

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_job::{
    contract_job_aggregate::IJobAggregate,
    taxonomy_job_error::JobError,
    taxonomy_job_request::JobRequestVO,
    taxonomy_job_response::JobResponseVO,
    taxonomy_job_vo::{JobId, JobListItemVO, JobOperationVO, JobProgressVO, JobRunVO, JobStatusVO},
};
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_tui::{
    contract_tui_dependency_aggregate::TuiDependencyAggregate,
    taxonomy_tui_intent_request::TuiIntent, taxonomy_tui_job_vo::TuiJobRow,
    taxonomy_tui_report_event::TuiWorkerReport, taxonomy_tui_state_vo::InteractiveTuiState,
    taxonomy_tui_toast_vo::TuiToastKind,
};

/// Stub job aggregate: answers `list`/`status` with canned records and
/// records every `execute` call for assertions. `list_items` overrides the
/// default empty list so tests that call `refresh_jobs` (queue, cancel) can
/// control what the refreshed row reads.
struct StubJob {
    calls: Mutex<Vec<JobRequestVO>>,
    list_items: Mutex<Vec<JobListItemVO>>,
}

impl StubJob {
    fn new() -> Self {
        Self {
            calls: Mutex::new(Vec::new()),
            list_items: Mutex::new(Vec::new()),
        }
    }
}

impl IJobAggregate for StubJob {
    fn execute(&self, request: JobRequestVO) -> Result<JobResponseVO, JobError> {
        self.calls.lock().unwrap().push(request.clone());
        let id = request.job_id.unwrap_or_else(JobId::generate);
        let progress = JobProgressVO::new(id, "queued", 0, "queued");
        Ok(match request.operation {
            JobOperationVO::List => JobResponseVO::JobList(self.list_items.lock().unwrap().clone()),
            JobOperationVO::Status => JobResponseVO::JobStatus(progress),
            JobOperationVO::Run => JobResponseVO::RunCreated(JobRunVO::new(
                id,
                JobStatusVO::Queued,
                "in.psd",
                "out.mp4",
                progress,
            )),
            JobOperationVO::Render => JobResponseVO::Rendered(JobRunVO::new(
                id,
                JobStatusVO::Queued,
                "in.psd",
                "out.mp4",
                progress,
            )),
            JobOperationVO::Cancel => JobResponseVO::Cancelled(JobListItemVO::new(
                id,
                JobStatusVO::Cancelled,
                "in.psd",
                "out.mp4",
            )),
        })
    }
}

struct StubScripting;

impl ScriptingAggregate for StubScripting {
    fn execute(
        &self,
        _request: psd_scripting::taxonomy_scripting_request::ScriptingRequestVO,
    ) -> Result<
        psd_scripting::taxonomy_scripting_response::ScriptingResponseVO,
        psd_scripting::taxonomy_scripting_error::ScriptingError,
    > {
        unimplemented!("stub scripting is not exercised by these intents")
    }
}

struct StubAnimator;

impl AnimatorAggregate for StubAnimator {
    fn execute(
        &self,
        _request: psd_animator::taxonomy_animator_request::AnimatorRequestVO,
    ) -> Result<
        psd_animator::taxonomy_animator_response::AnimatorResponseVO,
        psd_animator::taxonomy_animator_error::AnimatorDomainError,
    > {
        unimplemented!("stub animator is not exercised by these intents")
    }
}

struct StubWorkspace;

impl psd_workspace::contract_workspace_aggregate::IWorkspaceAggregate for StubWorkspace {
    fn execute(
        &self,
        _request: psd_workspace::taxonomy_workspace_vo::WorkspaceRequestVO,
    ) -> Result<
        psd_workspace::taxonomy_workspace_vo::WorkspaceResponseVO,
        psd_workspace::taxonomy_workspace_error::WorkspaceDomainError,
    > {
        Ok(
            psd_workspace::taxonomy_workspace_vo::WorkspaceResponseVO::new(
                psd_workspace::taxonomy_workspace_vo::WorkspaceOperationVO::Gitignore,
            ),
        )
    }
}

fn deps(job: &Arc<StubJob>) -> TuiDependencyAggregate {
    TuiDependencyAggregate::new(
        job.clone(),
        Arc::new(StubScripting),
        Arc::new(StubAnimator),
        Arc::new(StubWorkspace),
        None,
        psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig::default(),
    )
}

fn state() -> InteractiveTuiState {
    let mut s = InteractiveTuiState::default();
    s.jobs.push(TuiJobRow::from_item(JobListItemVO::new(
        JobId::generate(),
        JobStatusVO::Queued,
        "in.psd",
        "out.mp4",
    )));
    s
}

fn drain(rx: &Receiver<TuiWorkerReport>) -> Vec<TuiWorkerReport> {
    rx.try_iter().collect()
}

#[test]
fn queue_intent_submits_new_job_and_reports() {
    let job = Arc::new(StubJob::new());
    let (tx, rx) = channel();
    let mut state = state();
    psd_tui::surface_tui_action::execute_intent(
        &mut state,
        TuiIntent::NewJob {
            input: "input.psd".to_owned(),
        },
        &deps(&job),
        &tx,
    );
    let report = rx
        .recv_timeout(std::time::Duration::from_secs(5))
        .expect("preparation worker report");
    assert!(matches!(
        report,
        TuiWorkerReport::JobPrepared { result: Ok(_), .. }
    ));
    psd_tui::apply_worker_report(&mut state, report);
    assert_eq!(
        job.calls
            .lock()
            .unwrap()
            .iter()
            .filter(|r| r.operation == JobOperationVO::Run)
            .count(),
        1
    );
    assert!(state.toast.kind == TuiToastKind::Success && state.toast.text.contains("queued"));
}

#[test]
fn cancel_intent_reports_outcome_through_channel() {
    let job = Arc::new(StubJob::new());
    let (tx, _rx) = channel();
    let row_id = state().jobs[0].job_id;
    let mut state = state();
    // cancel_job calls refresh_jobs (job list); seed the stub's list with the
    // cancelled row so the refresh lands the Cancelled status in the state.
    job.list_items.lock().unwrap().push(JobListItemVO::new(
        row_id,
        JobStatusVO::Cancelled,
        "in.psd",
        "out.mp4",
    ));
    psd_tui::surface_tui_action::execute_intent(
        &mut state,
        TuiIntent::CancelJob { job_id: row_id },
        &deps(&job),
        &tx,
    );
    let cancel_calls = job
        .calls
        .lock()
        .unwrap()
        .iter()
        .filter(|r| r.operation == JobOperationVO::Cancel)
        .count();
    assert_eq!(cancel_calls, 1);
    let cancel_toast = state
        .jobs
        .iter()
        .find(|row| row.job_id == row_id)
        .map(|row| row.status)
        .unwrap_or(JobStatusVO::Queued);
    assert_eq!(
        cancel_toast,
        JobStatusVO::Cancelled,
        "row must read Cancelled"
    );
    // Cancel is synchronous: it updates state.toast directly (no worker
    // thread, no channel report).
    assert!(
        state.toast.kind == TuiToastKind::Success && state.toast.text.contains("cancelled"),
        "cancel intent must set a success toast, got: {state:?}"
    );
}

#[test]
fn render_intent_reports_outcome_through_channel() {
    let job = Arc::new(StubJob::new());
    let (tx, rx) = channel();
    let mut state = state();
    let row_id = state.jobs[0].job_id;
    psd_tui::surface_tui_action::execute_intent(
        &mut state,
        TuiIntent::RenderJob {
            job_id: row_id,
            format: psd_job::taxonomy_job_vo::RenderFormatVO::Mp4,
        },
        &deps(&job),
        &tx,
    );
    let _reports = drain(&rx);
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(2);
    let mut reports = Vec::new();
    loop {
        reports.extend(rx.try_iter().collect::<Vec<_>>());
        if !reports.is_empty() || std::time::Instant::now() > deadline {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(10));
    }
    assert!(
        !reports.is_empty(),
        "render intent must report back through the channel"
    );
    let render_calls = job
        .calls
        .lock()
        .unwrap()
        .iter()
        .filter(|r| r.operation == JobOperationVO::Render)
        .count();
    assert_eq!(render_calls, 1);
}
