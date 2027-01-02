//! `psd-tui` — Key handling: keys become state changes plus one intent.
//!
//! Pure: no I/O, no aggregate calls, no terminal access (DS-TUI-008). Everything
//! a key does to the *view* happens here; everything it does to the *world* is
//! the returned [`TuiIntent`], which only the session controller executes.

use crossterm::event::{KeyCode, KeyEvent, KeyEventKind, KeyModifiers};
use psd_job::taxonomy_job_vo::RenderFormatVO;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

use crate::taxonomy_tui_intent_request::TuiIntent;
use crate::taxonomy_tui_overlay_vo::{
    ConfirmCancelOverlay, NewJobOverlay, RenderJobOverlay, TuiOverlay,
};
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_tab_vo::TuiTab;
use crate::taxonomy_tui_toast_vo::TuiToast;
use crate::utility_tui_text_edit::edit_text;

/// Translate one key press into a state change plus an optional intent.
#[must_use]
pub fn handle_key(state: &mut InteractiveTuiState, key: KeyEvent) -> TuiIntent {
    if key.kind != KeyEventKind::Press {
        return TuiIntent::None;
    }
    if key.modifiers.contains(KeyModifiers::CONTROL) && key.code == KeyCode::Char('c') {
        return request_quit(state);
    }
    match state.overlay.clone() {
        TuiOverlay::None => handle_normal_key(state, key),
        TuiOverlay::NewJob(overlay) => handle_new_job_key(state, overlay, key),
        TuiOverlay::RenderJob(overlay) => handle_render_job_key(state, overlay, key),
        TuiOverlay::ConfirmCancel(overlay) => handle_confirm_cancel_key(state, overlay, key),
        TuiOverlay::ConfirmQuit => handle_confirm_quit_key(state, key),
    }
}

/// `q` / `Ctrl-C`: quit at once when idle, otherwise ask first (DS-TUI-012).
fn request_quit(state: &mut InteractiveTuiState) -> TuiIntent {
    if state.busy.is_idle() {
        state.should_quit = true;
        TuiIntent::Quit
    } else {
        state.overlay = TuiOverlay::ConfirmQuit;
        TuiIntent::None
    }
}

/// Keys with no modal open: global navigation first, then the tab's own map.
fn handle_normal_key(state: &mut InteractiveTuiState, key: KeyEvent) -> TuiIntent {
    if state.tab == TuiTab::Pipeline && state.pipeline.editing {
        return handle_pipeline_key(state, key);
    }
    match key.code {
        KeyCode::Char('q') => return request_quit(state),
        KeyCode::Char('?') => {
            if state.tab != TuiTab::Help {
                state.previous_tab = state.tab;
                state.tab = TuiTab::Help;
            }
            return TuiIntent::None;
        }
        KeyCode::Char(digit) => {
            if let Some(tab) = TuiTab::from_digit(digit) {
                state.tab = tab;
                return TuiIntent::None;
            }
        }
        KeyCode::Tab => {
            state.tab = state.tab.next_tab();
            return TuiIntent::None;
        }
        KeyCode::BackTab => {
            state.tab = state.tab.previous_tab();
            return TuiIntent::None;
        }
        KeyCode::Esc => {
            if state.tab == TuiTab::Help {
                state.tab = state.previous_tab;
            }
            return TuiIntent::None;
        }
        _ => {}
    }
    match state.tab {
        TuiTab::Jobs => handle_jobs_key(state, key),
        TuiTab::Pipeline => handle_pipeline_key(state, key),
        TuiTab::Workspace => handle_workspace_key(key),
        TuiTab::Help => TuiIntent::None,
    }
}

/// Jobs tab keys (DS-TUI-004): move, new, render, cancel, refresh.
fn handle_jobs_key(state: &mut InteractiveTuiState, key: KeyEvent) -> TuiIntent {
    match key.code {
        KeyCode::Down | KeyCode::Char('j') => {
            select_relative(state, 1);
            TuiIntent::None
        }
        KeyCode::Up | KeyCode::Char('k') => {
            select_relative(state, -1);
            TuiIntent::None
        }
        KeyCode::Home | KeyCode::Char('g') => {
            select_relative(state, i32::MIN / 2);
            TuiIntent::None
        }
        KeyCode::End | KeyCode::Char('G') => {
            select_relative(state, i32::MAX / 2);
            TuiIntent::None
        }
        KeyCode::Char('s') | KeyCode::F(5) => TuiIntent::RefreshJobs,
        KeyCode::Char('n') => {
            if !state.busy.is_idle() {
                state.toast = TuiToast::error("busy — wait for the running operation to finish");
                return TuiIntent::None;
            }
            state.overlay = TuiOverlay::NewJob(NewJobOverlay::default());
            TuiIntent::None
        }
        KeyCode::Char('r') => open_render_overlay(state),
        KeyCode::Char('c') => open_cancel_overlay(state),
        _ => TuiIntent::None,
    }
}

/// Move the selection by `delta`, clamped to the list; an empty list keeps 0.
fn select_relative(state: &mut InteractiveTuiState, delta: i32) {
    let Some(last) = state.jobs.len().checked_sub(1) else {
        state.selected = 0;
        return;
    };
    let max = i32::try_from(last).unwrap_or(i32::MAX);
    let current = i32::try_from(state.selected).unwrap_or(0);
    let next = current.saturating_add(delta).clamp(0, max);
    state.selected = usize::try_from(next).unwrap_or(0);
}

/// `r` on the selected job: only queued, failed, or cancelled jobs can be rendered, and only while idle.
fn open_render_overlay(state: &mut InteractiveTuiState) -> TuiIntent {
    let Some(row) = state.selected_job().cloned() else {
        state.toast = TuiToast::info("no job selected — press n to queue a PSD");
        return TuiIntent::None;
    };
    if !row.is_renderable() {
        state.toast = TuiToast::error(format!(
            "job {} is {} — only queued, failed, or cancelled jobs can be rendered (press n to queue a new run)",
            row.short_id(),
            row.status.label()
        ));
        return TuiIntent::None;
    }
    if !state.busy.is_idle() {
        state.toast = TuiToast::error("busy — wait for the running operation to finish");
        return TuiIntent::None;
    }
    state.overlay = TuiOverlay::RenderJob(RenderJobOverlay {
        job_id: row.job_id,
        short_id: row.short_id(),
        format: RenderFormatVO::Mp4,
    });
    TuiIntent::None
}

/// `c` on the selected job: only queued/running jobs cancel, after a confirm.
fn open_cancel_overlay(state: &mut InteractiveTuiState) -> TuiIntent {
    let Some(row) = state.selected_job().cloned() else {
        state.toast = TuiToast::info("no job selected — press n to queue a PSD");
        return TuiIntent::None;
    };
    if !row.is_cancellable() {
        state.toast = TuiToast::error(format!(
            "job {} is {} — only queued or running jobs can be cancelled",
            row.short_id(),
            row.status.label()
        ));
        return TuiIntent::None;
    }
    state.overlay = TuiOverlay::ConfirmCancel(ConfirmCancelOverlay {
        job_id: row.job_id,
        short_id: row.short_id(),
    });
    TuiIntent::None
}

/// New job dialog keys: single-line editing plus submit.
fn handle_new_job_key(
    state: &mut InteractiveTuiState,
    mut overlay: NewJobOverlay,
    key: KeyEvent,
) -> TuiIntent {
    match key.code {
        KeyCode::Esc => state.overlay = TuiOverlay::None,
        KeyCode::Enter => {
            let path = overlay.input.trim().to_string();
            if path.is_empty() {
                overlay.error = Some("type a path to a .psd file first".to_string());
                state.overlay = TuiOverlay::NewJob(overlay);
            } else {
                state.overlay = TuiOverlay::None;
                return TuiIntent::NewJob { input: path };
            }
        }
        _ => {
            edit_text(&mut overlay.input, &mut overlay.cursor, &key);
            overlay.error = None;
            state.overlay = TuiOverlay::NewJob(overlay);
        }
    }
    TuiIntent::None
}

/// Render dialog keys: format toggle plus confirm.
fn handle_render_job_key(
    state: &mut InteractiveTuiState,
    mut overlay: RenderJobOverlay,
    key: KeyEvent,
) -> TuiIntent {
    match key.code {
        KeyCode::Esc => {
            state.overlay = TuiOverlay::None;
            TuiIntent::None
        }
        KeyCode::Tab | KeyCode::Left | KeyCode::Right | KeyCode::Char(' ') => {
            overlay.format = toggle_format(overlay.format);
            state.overlay = TuiOverlay::RenderJob(overlay);
            TuiIntent::None
        }
        KeyCode::Enter => {
            state.overlay = TuiOverlay::None;
            TuiIntent::RenderJob {
                job_id: overlay.job_id,
                format: overlay.format,
            }
        }
        _ => TuiIntent::None,
    }
}

/// Confirm-cancel dialog keys: `y` confirms, `n`/`Esc` backs out.
fn handle_confirm_cancel_key(
    state: &mut InteractiveTuiState,
    overlay: ConfirmCancelOverlay,
    key: KeyEvent,
) -> TuiIntent {
    match key.code {
        KeyCode::Char('y' | 'Y') => {
            state.overlay = TuiOverlay::None;
            TuiIntent::CancelJob {
                job_id: overlay.job_id,
            }
        }
        KeyCode::Char('n' | 'N') | KeyCode::Esc => {
            state.overlay = TuiOverlay::None;
            TuiIntent::None
        }
        _ => TuiIntent::None,
    }
}

/// Confirm-quit dialog keys: `y` quits, `n`/`Esc` keeps the worker running.
fn handle_confirm_quit_key(state: &mut InteractiveTuiState, key: KeyEvent) -> TuiIntent {
    match key.code {
        KeyCode::Char('y' | 'Y') => {
            state.overlay = TuiOverlay::None;
            state.should_quit = true;
            TuiIntent::Quit
        }
        KeyCode::Char('n' | 'N') | KeyCode::Esc => {
            state.overlay = TuiOverlay::None;
            TuiIntent::None
        }
        _ => TuiIntent::None,
    }
}

/// Switch `mp4` ↔ `png-sequence`.
fn toggle_format(format: RenderFormatVO) -> RenderFormatVO {
    match format {
        RenderFormatVO::Mp4 => RenderFormatVO::PngSequence,
        RenderFormatVO::PngSequence => RenderFormatVO::Mp4,
    }
}

/// Switch `mcp-stdio` ↔ `fake` (`debug compositor --effectcraft-transport`).
fn toggle_transport(config: EffectcraftTransportConfig) -> EffectcraftTransportConfig {
    match config {
        EffectcraftTransportConfig::McpStdio => EffectcraftTransportConfig::Fake,
        EffectcraftTransportConfig::Fake => EffectcraftTransportConfig::McpStdio,
    }
}

/// Pipeline tab keys while the path field is not being edited.
fn handle_pipeline_key(state: &mut InteractiveTuiState, key: KeyEvent) -> TuiIntent {
    if state.pipeline.editing {
        return handle_pipeline_path_key(state, key);
    }
    match key.code {
        KeyCode::Char('e') => {
            state.pipeline.begin_edit();
            TuiIntent::None
        }
        KeyCode::Char('t') => {
            state.transport = toggle_transport(state.transport);
            state.toast = TuiToast::info(format!(
                "EffectCraft transport: {}",
                state.transport.as_cli_value()
            ));
            TuiIntent::None
        }
        KeyCode::Enter => submit_pipeline(state),
        _ => TuiIntent::None,
    }
}

/// Pipeline path editing: type, then `Enter` or `Esc` leaves edit mode.
fn handle_pipeline_path_key(state: &mut InteractiveTuiState, key: KeyEvent) -> TuiIntent {
    match key.code {
        KeyCode::Enter | KeyCode::Esc => {
            state.pipeline.end_edit();
            TuiIntent::None
        }
        _ => {
            let mut path = std::mem::take(&mut state.pipeline.psd_path);
            let mut cursor = state.pipeline.edit_cursor;
            edit_text(&mut path, &mut cursor, &key);
            state.pipeline.psd_path = path;
            state.pipeline.edit_cursor = cursor;
            TuiIntent::None
        }
    }
}

/// `Enter` on the Pipeline tab: refuse with a hint when there is no path or a
/// worker is busy, otherwise ask the session controller to start the stage run.
fn submit_pipeline(state: &mut InteractiveTuiState) -> TuiIntent {
    let psd_path = state.pipeline.psd_path.trim().to_string();
    if psd_path.is_empty() {
        state.toast = TuiToast::error("set a PSD path first — press e to type one");
        return TuiIntent::None;
    }
    if !state.busy.is_idle() {
        state.toast = TuiToast::error("busy — wait for the running operation to finish");
        return TuiIntent::None;
    }
    TuiIntent::RunPipeline { psd_path }
}

/// Workspace tab keys: `i` or `Enter` runs `init`.
fn handle_workspace_key(key: KeyEvent) -> TuiIntent {
    match key.code {
        KeyCode::Char('i') | KeyCode::Enter => TuiIntent::RunInit,
        _ => TuiIntent::None,
    }
}
