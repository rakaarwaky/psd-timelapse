//! `psd-tui` — The root screen: frame chunks, tab dispatch, and the modal layer.
//!
//! AES406 smart surface: it composes the passive screens and owns the one place
//! where the vertical rhythm of the frame is decided (DS-TUI-009). Drawing is a
//! pure function of the state, so the tests render whole frames into a
//! `TestBackend` and assert on the text.

use ratatui::Frame;
use ratatui::layout::{Constraint, Layout};

use crate::surface_help_screen::draw_help_tab;
use crate::surface_jobs_screen::draw_jobs_tab;
use crate::surface_pipeline_screen::draw_pipeline_tab;
use crate::surface_tui_layout::{
    draw_header, draw_hints, draw_tab_bar, draw_toast, draw_too_small,
};
use crate::surface_tui_overlay_component::draw_overlay;
use crate::surface_workspace_screen::draw_workspace_tab;
use crate::taxonomy_tui_constant::{MIN_TERMINAL_HEIGHT, MIN_TERMINAL_WIDTH};
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_tab_vo::TuiTab;

/// Render the whole screen for `state` into `frame`.
pub fn draw_screen(frame: &mut Frame, state: &InteractiveTuiState) {
    let area = frame.area();
    if area.width < MIN_TERMINAL_WIDTH || area.height < MIN_TERMINAL_HEIGHT {
        draw_too_small(frame, area, state);
        return;
    }
    let chunks = Layout::vertical([
        Constraint::Length(1),
        Constraint::Length(1),
        Constraint::Min(8),
        Constraint::Length(1),
        Constraint::Length(1),
    ])
    .areas::<5>(area);
    draw_header(frame, chunks[0], state);
    draw_tab_bar(frame, chunks[1], state);
    match state.tab {
        TuiTab::Jobs => draw_jobs_tab(frame, chunks[2], state),
        TuiTab::Pipeline => draw_pipeline_tab(frame, chunks[2], state),
        TuiTab::Workspace => draw_workspace_tab(frame, chunks[2], state),
        TuiTab::Help => draw_help_tab(frame, chunks[2], state),
    }
    draw_hints(frame, chunks[3], state);
    draw_toast(frame, chunks[4], state);
    draw_overlay(frame, area, state);
}
