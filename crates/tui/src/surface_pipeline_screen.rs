//! `psd-tui` — The Pipeline tab: PSD path, transport, and three stage rows.
//!
//! AES406 smart surface: the screen equivalent of running `debug scripting`,
//! `debug animator`, and `debug compositor` one after another (DS-TUI-005). Each
//! row shows its own state, so a failing stage names itself instead of leaving
//! the operator to read a log.

use ratatui::Frame;
use ratatui::layout::{Constraint, Layout, Rect};
use ratatui::style::Style;
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, List, ListItem, Paragraph};

use crate::taxonomy_tui_constant::PIPELINE_STAGES;
use crate::taxonomy_tui_stage_vo::TuiStageState;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::utility_tui_display_format::split_at_cursor;
use crate::utility_tui_style_palette::{accent, dim, paint, success_style};

/// Pipeline tab: the path/transport header, then one row per stage.
pub fn draw_pipeline_tab(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let block = Block::bordered().title(" Pipeline — stage debug ");
    let inner = block.inner(area);
    frame.render_widget(block, area);
    let chunks = Layout::vertical([Constraint::Length(3), Constraint::Min(3)]).areas::<2>(inner);
    frame.render_widget(
        Paragraph::new(vec![
            path_line(state),
            transport_line(state),
        ]),
        chunks[0],
    );
    let items: Vec<ListItem> = PIPELINE_STAGES
        .iter()
        .enumerate()
        .map(|(index, name)| stage_item(state, index, name))
        .collect();
    frame.render_widget(List::new(items), chunks[1]);
}

/// The PSD path row, with a block cursor while the field is focused.
fn path_line(state: &InteractiveTuiState) -> Line<'static> {
    if state.pipeline.editing {
        let (before, at, after) =
            split_at_cursor(&state.pipeline.psd_path, state.pipeline.edit_cursor);
        let mut spans = vec![
            Span::styled("PSD path   ", dim(state)),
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
        spans.push(Span::styled("  (Enter keeps · Esc leaves)", dim(state)));
        return Line::from(spans);
    }
    let shown = if state.pipeline.psd_path.is_empty() {
        "not set — press e to type a PSD path".to_string()
    } else {
        state.pipeline.psd_path.clone()
    };
    Line::from(vec![
        Span::styled("PSD path   ", dim(state)),
        Span::raw(shown),
        Span::styled("   (e edits)", dim(state)),
    ])
}

/// The transport row: the value plus a reminder of the flag it mirrors.
fn transport_line(state: &InteractiveTuiState) -> Line<'static> {
    Line::from(vec![
        Span::styled("Transport  ", dim(state)),
        Span::raw(state.transport.as_cli_value()),
        Span::styled(
            "   (t toggles — same as --effectcraft-transport)",
            dim(state),
        ),
    ])
}

/// One stage row: order, label, glyph, and whichever summary the state carries.
fn stage_item(state: &InteractiveTuiState, index: usize, name: &str) -> ListItem<'static> {
    let (glyph, style, summary) = match &state.pipeline.stages[index] {
        TuiStageState::Pending => ("·", dim(state), "pending".to_string()),
        TuiStageState::Running => (
            state.spinner_frame(),
            Style::new().fg(paint(state, ratatui::style::Color::Yellow)),
            "running…".to_string(),
        ),
        TuiStageState::Done(detail) => ("✓", success_style(state), detail.to_string()),
        TuiStageState::Failed(detail) => (
            "✗",
            Style::new().fg(paint(state, ratatui::style::Color::Red)),
            detail.to_string(),
        ),
    };
    ListItem::new(Line::from(vec![
        Span::raw(format!("  ({}) {name:<11} ", index + 1)),
        Span::styled(format!("{glyph} "), style),
        Span::raw(summary),
    ]))
}
