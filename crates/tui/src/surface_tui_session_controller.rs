//! `psd-tui` — Terminal lifecycle and the event loop.
//!
//! AES406 smart surface: this is the effects half of the surface. It owns raw
//! mode, the alternate screen, the tick, and the worker channel; the keys, the
//! state folding, and the drawing stay in their own modules so tests can drive
//! them without a terminal.

use std::io;
use std::sync::mpsc::{self, Receiver};
use std::time::Instant;

use crossterm::event::{self, Event};
use ratatui::DefaultTerminal;

use crate::contract_tui_dependency_aggregate::TuiDependencyAggregate;
use crate::surface_tui_action::{execute_intent, poll_selected_status, refresh_jobs};
use crate::surface_tui_controller::handle_key;
use crate::surface_tui_screen::draw_screen;
use crate::surface_tui_store::{apply_worker_report, sync_pipeline_path};
use crate::surface_workspace_action::refresh_workspace;
use crate::taxonomy_tui_constant::{TUI_REFRESH_INTERVAL, TUI_TICK};
use crate::taxonomy_tui_error::TuiError;
use crate::taxonomy_tui_report_event::TuiWorkerReport;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::utility_tui_environment::{no_color_requested, workspace_root};

/// Run one interactive session: guard the TTY, enter raw mode, loop, restore.
///
/// Returns `Err` only for the launch and terminal-lifecycle failures; aggregate
/// failures are reported inside the screen as toasts so the operator can retry.
pub fn run_session(dependencies: TuiDependencyAggregate) -> Result<(), TuiError> {
    if !std::io::IsTerminal::is_terminal(&io::stdout())
        || !std::io::IsTerminal::is_terminal(&io::stdin())
    {
        return Err(TuiError::not_interactive(
            "`psd-timelapse tui` requires an interactive terminal (stdin and stdout must be TTYs); \
             use `psd-timelapse help` for the non-interactive commands",
        ));
    }
    let mut terminal = ratatui::try_init().map_err(terminal_error)?;
    let mut guard = TerminalRestoreGuard::default();
    let result = run_event_loop(&mut terminal, dependencies);
    guard.restore();
    result
}

/// Map a terminal `io::Error` into the surface error type.
fn terminal_error(err: io::Error) -> TuiError {
    TuiError::terminal(format!("terminal session failed: {err}"))
}

/// Restores raw mode and the alternate screen on every exit path.
///
/// A `Drop` guard alone is not enough: the loop returns through several `?`
/// sites, and a panic-free early return must still hand the terminal back.
struct TerminalRestoreGuard {
    /// False once the terminal has been restored, so `Drop` cannot restore twice.
    active: bool,
}

impl Default for TerminalRestoreGuard {
    fn default() -> Self {
        Self { active: true }
    }
}

impl TerminalRestoreGuard {
    /// Restore the terminal exactly once.
    fn restore(&mut self) {
        if self.active {
            self.active = false;
            let _ = ratatui::try_restore();
        }
    }
}

impl Drop for TerminalRestoreGuard {
    fn drop(&mut self) {
        self.restore();
    }
}

/// Build the initial state, load the aggregates once, then run the tick loop.
fn run_event_loop(
    terminal: &mut DefaultTerminal,
    dependencies: TuiDependencyAggregate,
) -> Result<(), TuiError> {
    let mut state = InteractiveTuiState::new(
        workspace_root(),
        dependencies.transport(),
        !no_color_requested(),
    );
    refresh_jobs(&mut state, &dependencies);
    refresh_workspace(&mut state);
    sync_pipeline_path(&mut state);

    let (sender, receiver) = mpsc::channel::<TuiWorkerReport>();
    let mut last_refresh = Instant::now();
    loop {
        terminal
            .draw(|frame| draw_screen(frame, &state))
            .map_err(terminal_error)?;
        if state.should_quit {
            return Ok(());
        }
        if event::poll(TUI_TICK).map_err(terminal_error)? {
            let pressed = event::read().map_err(terminal_error)?;
            if let Event::Key(key) = pressed {
                let intent = handle_key(&mut state, key);
                execute_intent(&mut state, intent, &dependencies, &sender);
            }
        }
        drain_worker_reports(&mut state, &dependencies, &receiver);
        if last_refresh.elapsed() >= TUI_REFRESH_INTERVAL {
            auto_refresh(&mut state, &dependencies);
            last_refresh = Instant::now();
        }
        state.spinner = state.spinner.wrapping_add(1);
    }
}

/// Fold every queued worker report into the state; reload the list on completion.
fn drain_worker_reports(
    state: &mut InteractiveTuiState,
    dependencies: &TuiDependencyAggregate,
    receiver: &Receiver<TuiWorkerReport>,
) {
    while let Ok(report) = receiver.try_recv() {
        let closes_worker = report.closes_worker();
        let prepared_job = match &report {
            TuiWorkerReport::JobPrepared {
                result: Ok(job_id), ..
            } => Some(*job_id),
            _ => None,
        };
        apply_worker_report(state, report);
        if closes_worker {
            refresh_jobs(state, dependencies);
            if let Some(job_id) = prepared_job
                && let Some(index) = state.jobs.iter().position(|row| row.job_id == job_id)
            {
                state.selected = index;
            }
        }
    }
}

/// Periodic Jobs-tab refresh: the equivalent of re-running `job list` and
/// `job status`, so jobs created by other CLI processes show up on their own.
fn auto_refresh(state: &mut InteractiveTuiState, dependencies: &TuiDependencyAggregate) {
    refresh_jobs(state, dependencies);
    poll_selected_status(state, dependencies);
}
