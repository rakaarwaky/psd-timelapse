//! Unit tests for the pure state half of `psd-tui`.
//!
//! Every test drives `handle_key`, `merge_job_rows`, `apply_job_progress`, or
//! `apply_worker_report` directly: no terminal, no aggregate, no clock.
#![allow(clippy::field_reassign_with_default)]
#![allow(unused_must_use)]

use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
use psd_job::taxonomy_job_vo::{JobId, JobListItemVO, JobProgressVO, JobStatusVO, RenderFormatVO};
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_tui::{
    InteractiveTuiState, TuiIntent, TuiTab, apply_worker_report, handle_key, merge_job_rows,
    surface_tui_store::apply_job_progress,
    taxonomy_tui_busy_vo::TuiBusy,
    taxonomy_tui_constant::PIPELINE_STAGES,
    taxonomy_tui_job_vo::TuiJobRow,
    taxonomy_tui_outcome_vo::{TuiDetailVO, TuiRunOutcomeVO, TuiStepOutcomeVO},
    taxonomy_tui_overlay_vo::{ConfirmCancelOverlay, NewJobOverlay, RenderJobOverlay, TuiOverlay},
    taxonomy_tui_report_event::TuiWorkerReport,
    taxonomy_tui_stage_vo::{TuiStageIndexVO, TuiStageState},
    taxonomy_tui_toast_vo::TuiToastKind,
    utility_tui_display_format::short_job_id,
};

fn press(code: KeyCode) -> KeyEvent {
    KeyEvent::new(code, KeyModifiers::NONE)
}

fn typed(text: &str) -> Vec<KeyEvent> {
    text.chars().map(|ch| press(KeyCode::Char(ch))).collect()
}

fn row(status: JobStatusVO) -> TuiJobRow {
    TuiJobRow::from_item(JobListItemVO::new(
        JobId::generate(),
        status,
        "fixtures/fixture-simple.psd",
        "artifacts/fixture-simple.mp4",
    ))
}

fn state_with_jobs(statuses: &[JobStatusVO]) -> InteractiveTuiState {
    let mut state = InteractiveTuiState::default();
    state.jobs = statuses.iter().map(|status| row(*status)).collect();
    state
}

#[test]
fn pipeline_slots_match_stage_labels() {
    assert_eq!(
        InteractiveTuiState::default().pipeline.stages.len(),
        PIPELINE_STAGES.len()
    );
}

#[test]
fn q_when_idle_quits_immediately() {
    let mut state = InteractiveTuiState::default();
    let intent = handle_key(&mut state, press(KeyCode::Char('q')));
    assert_eq!(intent, TuiIntent::Quit);
    assert!(state.should_quit);
}

#[test]
fn q_while_busy_asks_before_quitting() {
    let mut state = InteractiveTuiState::default();
    state.busy = TuiBusy::Pipeline;
    let intent = handle_key(&mut state, press(KeyCode::Char('q')));
    assert_eq!(intent, TuiIntent::None);
    assert_eq!(state.overlay, TuiOverlay::ConfirmQuit);
    assert!(!state.should_quit);
}

#[test]
fn confirm_quit_with_y_quits() {
    let mut state = InteractiveTuiState::default();
    state.overlay = TuiOverlay::ConfirmQuit;
    let intent = handle_key(&mut state, press(KeyCode::Char('y')));
    assert_eq!(intent, TuiIntent::Quit);
    assert!(state.should_quit);
    assert_eq!(state.overlay, TuiOverlay::None);
}

#[test]
fn digit_keys_select_tabs() {
    for (digit, expected) in [
        ('1', TuiTab::Jobs),
        ('2', TuiTab::Pipeline),
        ('3', TuiTab::Workspace),
        ('4', TuiTab::Help),
    ] {
        let mut state = InteractiveTuiState::default();
        let intent = handle_key(&mut state, press(KeyCode::Char(digit)));
        assert_eq!(intent, TuiIntent::None);
        assert_eq!(state.tab, expected);
    }
}

#[test]
fn tab_and_backtab_wrap_around() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Help;
    handle_key(&mut state, press(KeyCode::Tab));
    assert_eq!(state.tab, TuiTab::Jobs);
    handle_key(&mut state, press(KeyCode::BackTab));
    assert_eq!(state.tab, TuiTab::Help);
}

#[test]
fn help_remembers_the_previous_tab() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Pipeline;
    handle_key(&mut state, press(KeyCode::Char('?')));
    assert_eq!(state.tab, TuiTab::Help);
    assert_eq!(state.previous_tab, TuiTab::Pipeline);
    handle_key(&mut state, press(KeyCode::Esc));
    assert_eq!(state.tab, TuiTab::Pipeline);
}

#[test]
fn job_selection_clamps_to_the_list() {
    let mut state = state_with_jobs(&[JobStatusVO::Queued, JobStatusVO::Queued]);
    handle_key(&mut state, press(KeyCode::Char('j')));
    assert_eq!(state.selected, 1);
    handle_key(&mut state, press(KeyCode::Char('j')));
    assert_eq!(state.selected, 1);
    handle_key(&mut state, press(KeyCode::Char('k')));
    handle_key(&mut state, press(KeyCode::Char('k')));
    assert_eq!(state.selected, 0);
}

#[test]
fn empty_queue_keeps_selection_at_zero() {
    let mut state = InteractiveTuiState::default();
    handle_key(&mut state, press(KeyCode::Char('G')));
    assert_eq!(state.selected, 0);
}

#[test]
fn render_dialog_opens_only_for_queued_jobs() {
    let mut state = state_with_jobs(&[JobStatusVO::Completed]);
    let intent = handle_key(&mut state, press(KeyCode::Char('r')));
    assert_eq!(intent, TuiIntent::None);
    assert_eq!(state.overlay, TuiOverlay::None);
    assert_eq!(state.toast.kind, TuiToastKind::Error);

    let mut queued = state_with_jobs(&[JobStatusVO::Queued]);
    handle_key(&mut queued, press(KeyCode::Char('r')));
    assert!(matches!(queued.overlay, TuiOverlay::RenderJob(_)));
}

#[test]
fn render_dialog_confirm_returns_the_chosen_format() {
    let mut state = state_with_jobs(&[JobStatusVO::Queued]);
    let job_id = state.jobs[0].job_id;
    state.overlay = TuiOverlay::RenderJob(RenderJobOverlay {
        job_id,
        short_id: short_job_id(&job_id),
        format: RenderFormatVO::Mp4,
    });
    let toggled = handle_key(&mut state, press(KeyCode::Tab));
    assert_eq!(toggled, TuiIntent::None);
    assert_eq!(
        state.overlay,
        TuiOverlay::RenderJob(RenderJobOverlay {
            job_id,
            short_id: short_job_id(&job_id),
            format: RenderFormatVO::PngSequence,
        })
    );
    let intent = handle_key(&mut state, press(KeyCode::Enter));
    assert_eq!(
        intent,
        TuiIntent::RenderJob {
            job_id,
            format: RenderFormatVO::PngSequence,
        }
    );
}

#[test]
fn cancel_requires_a_confirm_dialog() {
    let mut state = state_with_jobs(&[JobStatusVO::Running]);
    let job_id = state.jobs[0].job_id;
    handle_key(&mut state, press(KeyCode::Char('c')));
    assert_eq!(
        state.overlay,
        TuiOverlay::ConfirmCancel(ConfirmCancelOverlay {
            job_id,
            short_id: short_job_id(&job_id),
        })
    );
    let intent = handle_key(&mut state, press(KeyCode::Char('y')));
    assert_eq!(intent, TuiIntent::CancelJob { job_id });
}

#[test]
fn cancel_is_refused_for_a_completed_job() {
    let mut state = state_with_jobs(&[JobStatusVO::Completed]);
    let intent = handle_key(&mut state, press(KeyCode::Char('c')));
    assert_eq!(intent, TuiIntent::None);
    assert_eq!(state.toast.kind, TuiToastKind::Error);
}

#[test]
fn new_job_dialog_types_a_path_and_returns_an_intent() {
    let mut state = InteractiveTuiState::default();
    handle_key(&mut state, press(KeyCode::Char('n')));
    for key in typed("fixtures/a.psd") {
        handle_key(&mut state, key);
    }
    let intent = handle_key(&mut state, press(KeyCode::Enter));
    assert_eq!(
        intent,
        TuiIntent::NewJob {
            input: "fixtures/a.psd".to_string(),
        }
    );
    assert_eq!(state.overlay, TuiOverlay::None);
}

#[test]
fn new_job_dialog_rejects_an_empty_path() {
    let mut state = InteractiveTuiState::default();
    state.overlay = TuiOverlay::NewJob(NewJobOverlay::default());
    let intent = handle_key(&mut state, press(KeyCode::Enter));
    assert_eq!(intent, TuiIntent::None);
    assert!(matches!(
        &state.overlay,
        TuiOverlay::NewJob(NewJobOverlay { error: Some(_), .. })
    ));
}

#[test]
fn pipeline_path_edit_keeps_the_typed_text() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Pipeline;
    handle_key(&mut state, press(KeyCode::Char('e')));
    assert!(state.pipeline.editing);
    for key in typed("x.psd") {
        handle_key(&mut state, key);
    }
    handle_key(&mut state, press(KeyCode::Esc));
    assert!(!state.pipeline.editing);
    assert_eq!(state.pipeline.psd_path, "x.psd");
}

#[test]
fn typing_in_the_pipeline_field_does_not_quit() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Pipeline;
    handle_key(&mut state, press(KeyCode::Char('e')));
    for key in typed("aq.psd") {
        handle_key(&mut state, key);
    }
    assert!(
        !state.should_quit,
        "typed characters must not reach the global key map"
    );
    assert_eq!(state.pipeline.psd_path, "aq.psd");
}

#[test]
fn pipeline_run_needs_a_path_and_an_idle_worker() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Pipeline;
    let empty = handle_key(&mut state, press(KeyCode::Enter));
    assert_eq!(empty, TuiIntent::None);
    assert_eq!(state.toast.kind, TuiToastKind::Error);

    state.pipeline.psd_path = "fixtures/fixture-simple.psd".to_string();
    state.busy = TuiBusy::Pipeline;
    let busy = handle_key(&mut state, press(KeyCode::Enter));
    assert_eq!(busy, TuiIntent::None);

    state.busy = TuiBusy::Idle;
    let ready = handle_key(&mut state, press(KeyCode::Enter));
    assert_eq!(
        ready,
        TuiIntent::RunPipeline {
            psd_path: "fixtures/fixture-simple.psd".to_string(),
        }
    );
}

#[test]
fn transport_toggle_round_trips() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Pipeline;
    assert_eq!(state.transport, EffectcraftTransportConfig::McpStdio);
    handle_key(&mut state, press(KeyCode::Char('t')));
    assert_eq!(state.transport, EffectcraftTransportConfig::Fake);
    handle_key(&mut state, press(KeyCode::Char('t')));
    assert_eq!(state.transport, EffectcraftTransportConfig::McpStdio);
}

#[test]
fn workspace_tab_runs_init_on_enter_or_i() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Workspace;
    assert_eq!(
        handle_key(&mut state, press(KeyCode::Char('i'))),
        TuiIntent::RunInit
    );
    assert_eq!(
        handle_key(&mut state, press(KeyCode::Enter)),
        TuiIntent::RunInit
    );
}

#[test]
fn merge_keeps_telemetry_of_surviving_jobs() {
    let mut state = state_with_jobs(&[JobStatusVO::Running, JobStatusVO::Queued]);
    state.jobs[0].percent = Some(40);
    state.jobs[0].stage = Some("compositor".to_string());
    state.selected = 1;
    let kept = state.jobs[0].clone();
    let dropped = state.jobs[1].clone();
    merge_job_rows(&mut state, vec![kept.clone()]);
    assert_eq!(state.jobs.len(), 1);
    assert_eq!(state.jobs[0].percent, Some(40));
    assert_eq!(state.jobs[0].stage.as_deref(), Some("compositor"));
    assert_eq!(state.selected, 0);
    assert_ne!(kept.job_id, dropped.job_id);
}

#[test]
fn job_status_progress_lands_on_the_matching_row() {
    let mut state = state_with_jobs(&[JobStatusVO::Running]);
    let job_id = state.jobs[0].job_id;
    let progress = JobProgressVO::new(job_id, "animator", 62, "keyframes");
    apply_job_progress(&mut state, &progress);
    assert_eq!(state.jobs[0].percent, Some(62));
    assert_eq!(state.jobs[0].stage.as_deref(), Some("animator"));
}

#[test]
fn pipeline_reports_walk_the_stage_rows() {
    let mut state = InteractiveTuiState::default();
    state.busy = TuiBusy::Pipeline;
    state.pipeline.stages[0] = TuiStageState::Running;

    let report = |index: usize, outcome: TuiStepOutcomeVO| TuiWorkerReport::StageFinished {
        index: TuiStageIndexVO::new(index),
        outcome,
    };
    apply_worker_report(
        &mut state,
        report(0, TuiStepOutcomeVO::succeeded("out.manifest.json")),
    );
    assert_eq!(
        state.pipeline.stages[0],
        TuiStageState::Done(TuiDetailVO::new("out.manifest.json"))
    );
    assert!(state.pipeline.stages[1].is_running());

    apply_worker_report(&mut state, report(1, TuiStepOutcomeVO::failed("no layers")));
    assert!(matches!(state.pipeline.stages[1], TuiStageState::Failed(_)));
    assert_eq!(
        state.pipeline.stages[2],
        TuiStageState::Pending,
        "a failed stage must not advance the run"
    );

    apply_worker_report(
        &mut state,
        TuiWorkerReport::PipelineFinished {
            outcome: TuiRunOutcomeVO::failed("no layers"),
        },
    );
    assert!(state.busy.is_idle());
    assert_eq!(state.toast.kind, TuiToastKind::Error);
}

#[test]
fn render_report_clears_the_busy_marker() {
    let mut state = InteractiveTuiState::default();
    let job_id = JobId::generate();
    state.busy = TuiBusy::Rendering {
        job_id,
        short_id: short_job_id(&job_id),
    };
    apply_worker_report(
        &mut state,
        TuiWorkerReport::RenderFinished {
            job_id,
            outcome: TuiStepOutcomeVO::succeeded("artifacts/out.mp4"),
        },
    );
    assert!(state.busy.is_idle());
    assert_eq!(state.toast.kind, TuiToastKind::Success);
}

#[test]
fn intents_report_whether_they_start_a_worker() {
    let job_id = JobId::generate();
    assert!(
        TuiIntent::RenderJob {
            job_id,
            format: RenderFormatVO::Mp4,
        }
        .starts_worker()
    );
    assert!(
        TuiIntent::RunPipeline {
            psd_path: "a.psd".to_string(),
        }
        .starts_worker()
    );
    assert!(
        TuiIntent::NewJob {
            input: "a.psd".to_string()
        }
        .starts_worker()
    );
    assert!(!TuiIntent::RefreshJobs.starts_worker());
    assert!(!TuiIntent::None.has_effect());
}

#[test]
fn new_job_is_refused_while_worker_is_busy() {
    let mut state = InteractiveTuiState::default();
    state.busy = TuiBusy::Preparing;
    assert_eq!(
        handle_key(&mut state, press(KeyCode::Char('n'))),
        TuiIntent::None
    );
    assert_eq!(state.overlay, TuiOverlay::None);
    assert_eq!(state.toast.kind, TuiToastKind::Error);
}
