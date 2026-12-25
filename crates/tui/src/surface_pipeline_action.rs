//! `psd-tui` — The Pipeline tab's staged run (DS-TUI-005).
//!
//! AES406 smart surface: the three stages are the same verbs `debug scripting`,
//! `debug animator`, and `debug compositor` run, executed in order on a worker
//! thread so each row can turn green while the next stage is still working.
//! A failing stage stops the run; the later rows stay pending.

use std::path::Path;
use std::sync::mpsc::Sender;

use psd_animator::taxonomy_animator_request::AnimatorRequestVO;
use psd_compositor::taxonomy_compositor_request::CompositorRequestVO;
use psd_scripting::taxonomy_scripting_request::ScriptingRequestVO;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::contract_tui_dependency_aggregate::TuiDependencyAggregate;
use crate::taxonomy_tui_busy_vo::TuiBusy;
use crate::taxonomy_tui_outcome_vo::{TuiRunOutcomeVO, TuiStepOutcomeVO};
use crate::taxonomy_tui_report_event::TuiWorkerReport;
use crate::taxonomy_tui_stage_vo::{TuiStageIndexVO, TuiStageState};
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_toast_vo::TuiToast;
use crate::utility_tui_pipeline_paths::{manifest_path_for, pipeline_work_dir};
use crate::utility_tui_report_channel::send_report;

/// One stage of the run: it consumes the bundle plus the PSD path and returns
/// the artifact path (or the error text) it produced.
type StageStep = fn(&TuiDependencyAggregate, &str) -> Result<String, String>;

/// Start a staged run on a worker thread and reset the Pipeline tab rows.
pub fn start_pipeline(
    state: &mut InteractiveTuiState,
    psd_path: String,
    dependencies: &TuiDependencyAggregate,
    sender: &Sender<TuiWorkerReport>,
) {
    state.busy = TuiBusy::Pipeline;
    state.pipeline.psd_path = psd_path.clone();
    state.pipeline.end_edit();
    state.pipeline.reset_stages();
    if let Some(first) = state.pipeline.stages.first_mut() {
        *first = TuiStageState::Running;
    }
    state.toast = TuiToast::info(format!("pipeline started for {psd_path}"));
    let worker_dependencies = dependencies.clone();
    let worker_sender = sender.clone();
    std::thread::spawn(move || {
        run_pipeline_worker(&psd_path, &worker_dependencies, &worker_sender);
    });
}

/// Run the stages in order, reporting each row and then the run outcome.
fn run_pipeline_worker(
    psd_path: &str,
    dependencies: &TuiDependencyAggregate,
    sender: &Sender<TuiWorkerReport>,
) {
    let steps: [StageStep; 3] = [scripting_step, animator_step, compositor_step];
    let mut failure: Option<String> = None;
    for (index, step) in steps.iter().enumerate() {
        if failure.is_some() {
            break;
        }
        let outcome = step(dependencies, psd_path);
        failure = outcome.as_ref().err().cloned();
        let report = match outcome {
            Ok(detail) => TuiStepOutcomeVO::succeeded(detail),
            Err(detail) => TuiStepOutcomeVO::failed(detail),
        };
        send_report(
            sender,
            TuiWorkerReport::StageFinished {
                index: TuiStageIndexVO::new(index),
                outcome: report,
            },
        );
    }
    let outcome = match failure {
        Some(detail) => TuiRunOutcomeVO::failed(detail),
        None => TuiRunOutcomeVO::Completed,
    };
    send_report(sender, TuiWorkerReport::PipelineFinished { outcome });
}

/// Stage 1 — scripting: parse, classify, time, and write the manifest.
fn scripting_step(
    dependencies: &TuiDependencyAggregate,
    psd_path: &str,
) -> Result<String, String> {
    let request = ScriptingRequestVO::orchestrate(PsdFilePathVO::new(psd_path))
        .with_output_path(ManifestPathVO::new(manifest_path_for(psd_path)));
    let response = dependencies
        .scripting()
        .execute(request)
        .map_err(|err| err.to_string())?;
    response
        .manifest_path
        .map(|path| path.value)
        .ok_or_else(|| "no manifest path returned".to_string())
}

/// Stage 2 — animator: turn the manifest into motion keyframes.
fn animator_step(dependencies: &TuiDependencyAggregate, psd_path: &str) -> Result<String, String> {
    let work_dir = pipeline_work_dir(psd_path);
    std::fs::create_dir_all(&work_dir)
        .map_err(|err| format!("cannot create {}: {err}", work_dir.display()))?;
    let request = AnimatorRequestVO::orchestrate(FilePath::new(manifest_path_for(psd_path)))
        .with_output_path(FilePath::new(
            work_dir
                .join("animator-manifest.json")
                .to_string_lossy()
                .into_owned(),
        ))
        .with_psd_path(FilePath::new(psd_path));
    dependencies
        .animator()
        .execute(request)
        .map_err(|err| err.to_string())?;
    Ok(work_dir.to_string_lossy().into_owned())
}

/// Stage 3 — compositor: build the `.ecproj` through EffectCraft.
fn compositor_step(
    dependencies: &TuiDependencyAggregate,
    psd_path: &str,
) -> Result<String, String> {
    let work_dir = pipeline_work_dir(psd_path);
    prepare_scene(Path::new(psd_path), &work_dir, dependencies)
}

/// Build the `.ecproj` for one PSD in one work directory and return its path.
///
/// Shared with the render worker's auto-prepare, so a render started from the
/// TUI prepares exactly the project a pipeline run would.
pub fn prepare_scene(
    psd_path: &Path,
    work_dir: &Path,
    dependencies: &TuiDependencyAggregate,
) -> Result<String, String> {
    let orchestrator = dependencies
        .compositor()
        .ok_or_else(|| "compositor aggregate is not wired in this build".to_string())?;
    std::fs::create_dir_all(work_dir)
        .map_err(|err| format!("cannot create {}: {err}", work_dir.display()))?;
    let request = CompositorRequestVO::prepare_scene(
        psd_path.to_path_buf(),
        work_dir.to_path_buf(),
    )
    .with_effectcraft_transport(dependencies.transport());
    let response = orchestrator
        .execute(request)
        .map_err(|err| format!("compositor prepare_scene failed: {err}"))?;
    match response.into_scene() {
        Some(scene) => Ok(scene.ecproj_path.to_string_lossy().into_owned()),
        None => Err("compositor returned no scene".to_string()),
    }
}
