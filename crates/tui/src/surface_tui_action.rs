//! `psd-tui` — Effects: the intent → aggregate half of the surface (DS-TUI-008).
//!
//! AES406 smart surface: it consumes the contract bundle and nothing else, so it
//! can call `job list|run|render|status|cancel` and PSD validation without ever
//! naming a container. Long calls run on a worker thread and report back through
//! the channel, which is what keeps the screen responsive while a render runs.

use std::path::{Path, PathBuf};
use std::sync::mpsc::Sender;

use psd_compositor::taxonomy_compositor_constant::ECPROJ_FILE_NAME;
use psd_job::taxonomy_job_request::JobRequestVO;
use psd_job::taxonomy_job_response::JobResponseVO;
use psd_job::taxonomy_job_vo::{JobId, JobStatusVO, RenderFormatVO};
use psd_scripting::taxonomy_scripting_request::ScriptingRequestVO;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;

use crate::contract_tui_dependency_aggregate::TuiDependencyAggregate;
use crate::surface_pipeline_action::start_pipeline;
use crate::surface_tui_store::{apply_job_progress, merge_job_rows};
use crate::surface_workspace_action::run_workspace_init;
use crate::taxonomy_tui_busy_vo::TuiBusy;
use crate::taxonomy_tui_intent_request::TuiIntent;
use crate::taxonomy_tui_job_vo::TuiJobRow;
use crate::taxonomy_tui_outcome_vo::TuiStepOutcomeVO;
use crate::taxonomy_tui_overlay_vo::{NewJobOverlay, TuiOverlay};
use crate::taxonomy_tui_report_event::TuiWorkerReport;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_toast_vo::TuiToast;
use crate::utility_tui_display_format::short_job_id;
use crate::utility_tui_report_channel::send_report;

/// Execute one intent. The only place the TUI touches an aggregate or spawns a
/// worker; key handling never reaches this directly.
pub fn execute_intent(
    state: &mut InteractiveTuiState,
    intent: TuiIntent,
    dependencies: &TuiDependencyAggregate,
    sender: &Sender<TuiWorkerReport>,
) {
    match intent {
        TuiIntent::None => {}
        TuiIntent::Quit => state.should_quit = true,
        TuiIntent::RefreshJobs => {
            refresh_jobs(state, dependencies);
            poll_selected_status(state, dependencies);
        }
        TuiIntent::RenderJob { job_id, format } => {
            start_render(state, job_id, format, dependencies, sender);
        }
        TuiIntent::CancelJob { job_id } => cancel_job(state, job_id, dependencies),
        TuiIntent::NewJob { input } => submit_new_job(state, &input, dependencies),
        TuiIntent::RunPipeline { psd_path } => {
            start_pipeline(state, psd_path, dependencies, sender);
        }
        TuiIntent::RunInit => run_workspace_init(state, dependencies),
    }
}

/// Re-list jobs from the aggregate, which reloads the persisted registry, so
/// jobs created by other CLI processes show up on the next refresh.
pub fn refresh_jobs(state: &mut InteractiveTuiState, dependencies: &TuiDependencyAggregate) {
    match load_job_rows(dependencies) {
        Ok(rows) => merge_job_rows(state, rows),
        Err(err) => state.toast = TuiToast::error(format!("job list failed: {err}")),
    }
}

/// One `job list` round trip, mapped into Jobs-tab rows.
fn load_job_rows(dependencies: &TuiDependencyAggregate) -> Result<Vec<TuiJobRow>, String> {
    let response = dependencies
        .job()
        .execute(JobRequestVO::list())
        .map_err(|err| err.to_string())?;
    match response {
        JobResponseVO::JobList(items) => Ok(items.into_iter().map(TuiJobRow::from_item).collect()),
        _ => Err("unexpected response when listing jobs".to_string()),
    }
}

/// Refresh `percent`/`stage` for the selected job while it is queued or running.
pub fn poll_selected_status(
    state: &mut InteractiveTuiState,
    dependencies: &TuiDependencyAggregate,
) {
    let Some(row) = state.selected_job() else {
        return;
    };
    if !matches!(row.status, JobStatusVO::Queued | JobStatusVO::Running) {
        return;
    }
    let job_id = row.job_id;
    if let Ok(JobResponseVO::JobStatus(progress)) =
        dependencies.job().execute(JobRequestVO::status(job_id))
    {
        apply_job_progress(state, &progress);
    }
}

/// Validate the PSD (the same check `job run` does), then queue the job.
fn submit_new_job(
    state: &mut InteractiveTuiState,
    input: &str,
    dependencies: &TuiDependencyAggregate,
) {
    let psd_file = PsdFilePathVO::from(input);
    let validation = dependencies
        .scripting()
        .execute(ScriptingRequestVO::validate_psd(psd_file));
    if let Err(err) = validation {
        reopen_new_job_with_error(state, input, format!("rejected PSD '{input}': {err}"));
        return;
    }
    match dependencies.job().execute(JobRequestVO::run(input)) {
        Ok(JobResponseVO::RunCreated(run)) => {
            state.overlay = TuiOverlay::None;
            refresh_jobs(state, dependencies);
            if let Some(index) = state.jobs.iter().position(|row| row.job_id == run.job_id) {
                state.selected = index;
            }
            state.toast = TuiToast::success(format!(
                "job {} queued — press r to render it",
                short_job_id(&run.job_id)
            ));
        }
        Ok(_) => reopen_new_job_with_error(
            state,
            input,
            "unexpected response when queueing a job".to_string(),
        ),
        Err(err) => reopen_new_job_with_error(state, input, format!("job run failed: {err}")),
    }
}

/// Put the New job dialog back on screen with the typed path and the error.
fn reopen_new_job_with_error(state: &mut InteractiveTuiState, input: &str, message: String) {
    state.overlay = TuiOverlay::NewJob(NewJobOverlay::with_error(input, message));
}

/// Cancel a job through the `job cancel` verb, then refresh the list.
fn cancel_job(
    state: &mut InteractiveTuiState,
    job_id: JobId,
    dependencies: &TuiDependencyAggregate,
) {
    match dependencies.job().execute(JobRequestVO::cancel(job_id)) {
        Ok(JobResponseVO::Cancelled(item)) => {
            refresh_jobs(state, dependencies);
            state.toast =
                TuiToast::success(format!("job {} cancelled", short_job_id(&item.job_id)));
        }
        Ok(_) => state.toast = TuiToast::error("cancel failed: unexpected job response"),
        Err(err) => state.toast = TuiToast::error(format!("job cancel failed: {err}")),
    }
}

/// Spawn the render worker so the screen stays responsive while encoding runs.
fn start_render(
    state: &mut InteractiveTuiState,
    job_id: JobId,
    format: RenderFormatVO,
    dependencies: &TuiDependencyAggregate,
    sender: &Sender<TuiWorkerReport>,
) {
    state.busy = TuiBusy::Rendering {
        job_id,
        short_id: short_job_id(&job_id),
    };
    state.toast = TuiToast::info(format!(
        "rendering job {} as {} …",
        short_job_id(&job_id),
        format.label()
    ));
    let worker_dependencies = dependencies.clone();
    let worker_sender = sender.clone();
    std::thread::spawn(move || {
        let outcome = render_job_worker(job_id, format, &worker_dependencies);
        send_report(
            &worker_sender,
            TuiWorkerReport::RenderFinished { job_id, outcome },
        );
    });
}

/// Worker body for `job render`: locate the job, prepare the `.ecproj` when it
/// is missing (the same auto-prepare `job render` performs), then render.
fn render_job_worker(
    job_id: JobId,
    format: RenderFormatVO,
    dependencies: &TuiDependencyAggregate,
) -> TuiStepOutcomeVO {
    match prepare_and_render(job_id, format, dependencies) {
        Ok(path) => TuiStepOutcomeVO::succeeded(path),
        Err(err) => TuiStepOutcomeVO::failed(err),
    }
}

/// Prepare-then-render body: find the job, ensure the `.ecproj`, then render.
fn prepare_and_render(
    job_id: JobId,
    format: RenderFormatVO,
    dependencies: &TuiDependencyAggregate,
) -> Result<String, String> {
    let response = dependencies
        .job()
        .execute(JobRequestVO::list())
        .map_err(|err| err.to_string())?;
    let JobResponseVO::JobList(items) = response else {
        return Err("unexpected response when listing jobs".to_string());
    };
    let item = items
        .into_iter()
        .find(|item| item.job_id == job_id)
        .ok_or_else(|| format!("job {job_id} not found"))?;
    let input_path = PathBuf::from(&item.input_path.0);
    let work_dir = work_dir_for(&item.output_path.0, &input_path);
    if !work_dir.join(ECPROJ_FILE_NAME).is_file() {
        crate::surface_pipeline_action::prepare_scene(&input_path, &work_dir, dependencies)?;
    }
    let rendered = dependencies
        .job()
        .execute(JobRequestVO::render(
            job_id,
            Some(format.label().to_string()),
        ))
        .map_err(|err| err.to_string())?;
    match rendered {
        JobResponseVO::Rendered(run) => Ok(run.output_path.0),
        _ => Err("unexpected response when rendering a job".to_string()),
    }
}

/// Directory holding the `.ecproj`: the output's parent, else the input's.
fn work_dir_for(output_path: &str, input_path: &Path) -> PathBuf {
    let from_output = Path::new(output_path)
        .parent()
        .filter(|dir| !dir.as_os_str().is_empty())
        .map(Path::to_path_buf);
    let from_input = input_path
        .parent()
        .filter(|dir| !dir.as_os_str().is_empty())
        .map(Path::to_path_buf);
    from_output
        .or(from_input)
        .unwrap_or_else(|| PathBuf::from("."))
}
