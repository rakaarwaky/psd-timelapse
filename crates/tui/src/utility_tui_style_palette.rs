//! `psd-tui` — Colour and text styles for every widget on the screen.
//!
//! AES404: stateless free functions that turn state plus a semantic role into a
//! ratatui `Style`. Colour resolves through [`paint`], so `NO_COLOR` (DS-TUI-011)
//! is honoured in exactly one place — a widget can never bypass it by picking a
//! `Color` itself.

use psd_job::taxonomy_job_vo::JobStatusVO;
use ratatui::style::{Color, Modifier, Style};
use ratatui::text::{Line, Span};

use crate::taxonomy_tui_constant::DETAIL_LABEL_WIDTH;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_toast_vo::TuiToastKind;

/// Resolve one colour, honouring `NO_COLOR` (DS-TUI-011).
#[must_use]
pub fn paint(state: &InteractiveTuiState, color: Color) -> Color {
    if state.color { color } else { Color::Reset }
}

/// Style for emphasised chrome: the brand, the active tab, dialog borders.
#[must_use]
pub fn accent(state: &InteractiveTuiState) -> Style {
    Style::new()
        .fg(paint(state, Color::Cyan))
        .add_modifier(Modifier::BOLD)
}

/// Style for secondary text: labels, hints, path annotations.
#[must_use]
pub fn dim(state: &InteractiveTuiState) -> Style {
    Style::new().fg(paint(state, Color::DarkGray))
}

/// Style carrying a job status (always paired with its glyph and word).
#[must_use]
pub fn status_style(state: &InteractiveTuiState, status: JobStatusVO) -> Style {
    let color = match status {
        JobStatusVO::Queued => Color::Cyan,
        JobStatusVO::Running => Color::Yellow,
        JobStatusVO::Completed => Color::Green,
        JobStatusVO::Failed => Color::Red,
        JobStatusVO::Cancelled => Color::DarkGray,
    };
    Style::new().fg(paint(state, color))
}

/// Style carrying a toast severity (always paired with its glyph).
#[must_use]
pub fn toast_style(state: &InteractiveTuiState, kind: TuiToastKind) -> Style {
    let color = match kind {
        TuiToastKind::Info => Color::Cyan,
        TuiToastKind::Success => Color::Green,
        TuiToastKind::Error => Color::Red,
    };
    Style::new().fg(paint(state, color))
}

/// Style for a success mark (`✓`) and its line.
#[must_use]
pub fn success_style(state: &InteractiveTuiState) -> Style {
    Style::new().fg(paint(state, Color::Green))
}

/// Style for a warning mark (`✗` on a non-fatal check) and its line.
#[must_use]
pub fn warning_style(state: &InteractiveTuiState) -> Style {
    Style::new().fg(paint(state, Color::Yellow))
}

/// A `label   value` line with a fixed [`DETAIL_LABEL_WIDTH`] label column.
#[must_use]
pub fn label_value_line(state: &InteractiveTuiState, label: &str, value: String) -> Line<'static> {
    let padded = format!("{label:<width$}", width = DETAIL_LABEL_WIDTH);
    Line::from(vec![Span::styled(padded, dim(state)), Span::raw(value)])
}
