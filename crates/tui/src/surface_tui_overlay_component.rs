//! `psd-tui` — Modal dialogs drawn over the active tab (DS-TUI-007).
//!
//! AES406 smart surface: one component per dialog shape, all rendered through
//! [`draw_overlay`] over a cleared rectangle so the tab underneath never bleeds
//! through. Each dialog is confirmable with `Enter`/`y` and dismissible with
//! `Esc`, which is why `draw_hints` can promise the same two keys everywhere.

use psd_job::taxonomy_job_vo::RenderFormatVO;
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, Clear, Paragraph, Wrap};

use crate::taxonomy_tui_overlay_vo::{NewJobOverlay, RenderJobOverlay, TuiOverlay};
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::utility_tui_display_format::split_at_cursor;
use crate::utility_tui_style_palette::{accent, dim, paint};

/// Draw the active modal over a cleared rectangle, if any is open.
pub fn draw_overlay(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let (rect, title, lines) = match &state.overlay {
        TuiOverlay::None => return,
        TuiOverlay::NewJob(overlay) => (
            crate::surface_tui_layout::centered_rect(70, 8, area),
            " New render job ".to_string(),
            new_job_lines(state, overlay),
        ),
        TuiOverlay::RenderJob(overlay) => (
            crate::surface_tui_layout::centered_rect(70, 9, area),
            format!(" Render job {} ", overlay.short_id),
            render_job_lines(state, overlay),
        ),
        TuiOverlay::ConfirmCancel(overlay) => (
            crate::surface_tui_layout::centered_rect(56, 7, area),
            format!(" Cancel job {}? ", overlay.short_id),
            confirm_cancel_lines(state),
        ),
        TuiOverlay::ConfirmQuit => (
            crate::surface_tui_layout::centered_rect(56, 7, area),
            " Quit while a render is running? ".to_string(),
            confirm_quit_lines(state),
        ),
    };
    frame.render_widget(Clear, rect);
    let modal = Paragraph::new(lines)
        .block(Block::bordered().title(title).border_style(accent(state)))
        .wrap(Wrap { trim: false });
    frame.render_widget(modal, rect);
}

/// New job dialog body: the path input with a block cursor, plus feedback.
fn new_job_lines(state: &InteractiveTuiState, overlay: &NewJobOverlay) -> Vec<Line<'static>> {
    let mut body = vec![Line::styled("PSD path", dim(state)), input_line(state, overlay)];
    body.push(Line::raw(""));
    body.push(match &overlay.error {
        Some(err) => Line::styled(
            format!("✗ {err}"),
            ratatui::style::Style::new().fg(paint(state, ratatui::style::Color::Red)),
        ),
        None => Line::styled(
            "Enter queues the job · Esc cancels · Backspace edits the path",
            dim(state),
        ),
    });
    body.push(Line::styled(
        "Relative or absolute path; the PSD is validated before the job is queued.",
        dim(state),
    ));
    body
}

/// The typed path with the character under the cursor highlighted.
fn input_line(state: &InteractiveTuiState, overlay: &NewJobOverlay) -> Line<'static> {
    let (before, at, after) = split_at_cursor(&overlay.input, overlay.cursor);
    let mut spans = vec![
        Span::styled("› ", accent(state)),
        Span::raw(before),
    ];
    match at {
        Some(character) => {
            spans.push(Span::styled(character.to_string(), accent(state)));
            spans.push(Span::raw(after));
        }
        None => spans.push(Span::styled("▌", accent(state))),
    }
    Line::from(spans)
}

/// Render dialog body: the job id, the format chips, and the format contract.
fn render_job_lines(state: &InteractiveTuiState, overlay: &RenderJobOverlay) -> Vec<Line<'static>> {
    let mp4_active = overlay.format == RenderFormatVO::Mp4;
    vec![
        Line::from(vec![
            Span::styled("Job       ", dim(state)),
            Span::raw(overlay.job_id.to_string()),
        ]),
        Line::from(vec![
            Span::styled("Format    ", dim(state)),
            format_chip(state, "mp4", mp4_active),
            Span::raw("  "),
            format_chip(state, "png-sequence", !mp4_active),
        ]),
        Line::raw(""),
        Line::styled(
            "Tab / ← → switches format · Enter starts the render · Esc goes back",
            dim(state),
        ),
        Line::styled(
            "mp4 = H.264 1080x1920 30fps CRF 18 · png-sequence = frames under <output_dir>/frames/",
            dim(state),
        ),
    ]
}

/// One selectable format label; the active one is bracketed and accented.
fn format_chip(state: &InteractiveTuiState, label: &str, active: bool) -> Span<'static> {
    if active {
        Span::styled(format!("[ {label} ]"), accent(state))
    } else {
        Span::raw(format!("  {label}  "))
    }
}

/// Confirm-cancel body: what cancelling does, then the two keys.
fn confirm_cancel_lines(state: &InteractiveTuiState) -> Vec<Line<'static>> {
    vec![
        Line::raw("The job is marked cancelled; a running render is interrupted."),
        Line::raw(""),
        Line::from(vec![
            Span::styled(" y ", accent(state)),
            Span::raw("cancel this job     "),
            Span::styled(" n / Esc ", accent(state)),
            Span::raw("keep it"),
        ]),
    ]
}

/// Confirm-quit body: what closing the window does to the worker, then the keys.
fn confirm_quit_lines(state: &InteractiveTuiState) -> Vec<Line<'static>> {
    vec![
        Line::raw("The in-flight worker stops when this window closes."),
        Line::raw(""),
        Line::from(vec![
            Span::styled(" y ", accent(state)),
            Span::raw("quit anyway     "),
            Span::styled(" n / Esc ", accent(state)),
            Span::raw("stay"),
        ]),
    ]
}
