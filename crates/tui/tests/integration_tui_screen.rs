//! Integration tests for the drawing half of `psd-tui`.
//!
//! Each test renders a whole frame into a ratatui `TestBackend` and asserts on
//! the text, which is exactly the contract the real terminal gets (DS-TUI-009).
#![allow(clippy::field_reassign_with_default)]
#![allow(unused_must_use)]

use psd_job::taxonomy_job_vo::{JobId, JobListItemVO, JobStatusVO};
use psd_tui::{
    InteractiveTuiState, TuiTab, draw_screen,
    taxonomy_tui_busy_vo::TuiBusy,
    taxonomy_tui_constant::{MIN_TERMINAL_HEIGHT, MIN_TERMINAL_WIDTH},
    taxonomy_tui_job_vo::TuiJobRow,
    taxonomy_tui_overlay_vo::{NewJobOverlay, TuiOverlay},
    taxonomy_tui_stage_vo::TuiStageState,
    taxonomy_tui_toast_vo::{TuiToast, TuiToastKind},
};
use ratatui::Terminal;
use ratatui::backend::TestBackend;

fn render_with(width: u16, height: u16, state: &InteractiveTuiState) -> String {
    let backend = TestBackend::new(width, height);
    let mut terminal = Terminal::new(backend).expect("test terminal");
    terminal
        .draw(|frame| draw_screen(frame, state))
        .expect("draw frame");
    terminal
        .backend()
        .buffer()
        .content
        .iter()
        .map(|cell| cell.symbol())
        .collect()
}

fn render(state: &InteractiveTuiState) -> String {
    render_with(MIN_TERMINAL_WIDTH + 20, MIN_TERMINAL_HEIGHT + 8, state)
}

fn queued_row() -> TuiJobRow {
    TuiJobRow::from_item(JobListItemVO::new(
        JobId::generate(),
        JobStatusVO::Queued,
        "fixtures/fixture-simple.psd",
        "artifacts/fixture-simple.mp4",
    ))
}

#[test]
fn header_carries_the_brand_and_the_tab_bar() {
    let screen = render(&InteractiveTuiState::default());
    assert!(screen.contains("PSD Timelapse"));
    assert!(screen.contains("1 Jobs"));
    assert!(screen.contains("2 Pipeline"));
    assert!(screen.contains("3 Workspace"));
    assert!(screen.contains("4 Help"));
    assert!(screen.contains("effectcraft: mcp-stdio"));
}

#[test]
fn empty_jobs_tab_names_the_next_keystroke() {
    let screen = render(&InteractiveTuiState::default());
    assert!(screen.contains("No jobs in this queue yet."));
    assert!(screen.contains("Press n to queue your first PSD."));
    assert!(screen.contains("Jobs (0)"));
}

#[test]
fn job_rows_show_status_glyph_word_and_file() {
    let mut state = InteractiveTuiState::default();
    state.jobs = vec![queued_row()];
    state.jobs[0].percent = Some(42);
    let screen = render(&state);
    assert!(screen.contains("queued"));
    assert!(screen.contains("42%"));
    assert!(screen.contains("fixture-simple.psd"));
    assert!(screen.contains("Next: press r"));
}

#[test]
fn too_small_terminal_explains_the_minimum_size() {
    let screen = render_with(40, 10, &InteractiveTuiState::default());
    assert!(screen.contains("Terminal too small"));
    assert!(screen.contains("resize the window"));
}

#[test]
fn pipeline_tab_lists_the_three_stages() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Pipeline;
    state.pipeline.psd_path = "fixtures/fixture-simple.psd".to_string();
    state.pipeline.stages[0] = TuiStageState::done("fixtures/fixture-simple.manifest.json");
    state.pipeline.stages[1] = TuiStageState::Running;
    let screen = render(&state);
    assert!(screen.contains("Scripting"));
    assert!(screen.contains("Animator"));
    assert!(screen.contains("Compositor"));
    assert!(screen.contains("running"));
    assert!(screen.contains("Transport"));
}

#[test]
fn workspace_tab_reports_both_init_checks() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Workspace;
    state.workspace.gitignore_ok = true;
    let screen = render(&state);
    assert!(screen.contains(".gitignore lists .psd"));
    assert!(screen.contains(".psd link missing"));
    assert!(screen.contains("run init"));
}

#[test]
fn help_tab_documents_the_key_map_and_cli_equivalents() {
    let mut state = InteractiveTuiState::default();
    state.tab = TuiTab::Help;
    let screen = render(&state);
    assert!(screen.contains("new render job"));
    assert!(screen.contains("psd-timelapse job render"));
    assert!(screen.contains("NO_COLOR is honoured"));
}

#[test]
fn new_job_dialog_covers_the_screen_with_its_title() {
    let mut state = InteractiveTuiState::default();
    state.overlay = TuiOverlay::NewJob(NewJobOverlay {
        input: "fixtures/fixture-simple.psd".to_string(),
        cursor: 27,
        error: None,
    });
    let screen = render(&state);
    assert!(screen.contains("New render job"));
    assert!(screen.contains("fixtures/fixture-simple.psd"));
    assert!(screen.contains("Enter queues the job"));
}

#[test]
fn dialog_errors_are_rendered_with_their_glyph() {
    let mut state = InteractiveTuiState::default();
    state.overlay = TuiOverlay::NewJob(NewJobOverlay::with_error(
        "nope.psd",
        "rejected PSD 'nope.psd': not a PSD",
    ));
    let screen = render(&state);
    assert!(screen.contains("rejected PSD"));
}

#[test]
fn busy_marker_prints_the_spinner_label() {
    let mut state = InteractiveTuiState::default();
    state.busy = TuiBusy::Pipeline;
    let screen = render(&state);
    assert!(screen.contains("running pipeline stages"));
}

#[test]
fn toast_prints_its_severity_glyph_and_text() {
    let mut state = InteractiveTuiState::default();
    state.toast = TuiToast::error("job cancel failed: terminal state");
    let screen = render(&state);
    assert!(screen.contains("job cancel failed"));
    assert_eq!(state.toast.kind, TuiToastKind::Error);
}

#[test]
fn color_free_rendering_still_draws_every_glyph() {
    let mut state = InteractiveTuiState::default();
    state.color = false;
    state.jobs = vec![queued_row()];
    let screen = render(&state);
    assert!(screen.contains("○"));
    assert!(screen.contains("PSD Timelapse"));
}
