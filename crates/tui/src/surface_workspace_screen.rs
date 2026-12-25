//! `psd-tui` — The Workspace tab: root plus the two `init` invariants.
//!
//! AES406 smart surface: it shows exactly what `psd-timelapse init` is supposed
//! to leave behind (a `.gitignore` entry for `.psd`, and a `.psd` link pointing
//! at the shared data directory), and names the keystroke that fixes a gap.

use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::Line;
use ratatui::widgets::{Block, Paragraph, Wrap};

use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::utility_tui_style_palette::{dim, label_value_line, success_style, warning_style};

/// Workspace tab: root path, the two checks, then the `init` action hint.
pub fn draw_workspace_tab(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let block = Block::bordered().title(" Workspace ");
    let gitignore = if state.workspace.gitignore_ok {
        Line::styled("✓ .gitignore lists .psd", success_style(state))
    } else {
        Line::styled("✗ .gitignore has no .psd entry", warning_style(state))
    };
    let link = if state.workspace.psd_link_ok {
        let target = state
            .workspace
            .psd_link_target
            .clone()
            .unwrap_or_else(|| "(a file, not a link)".to_string());
        Line::styled(
            format!("✓ .psd link present -> {target}"),
            success_style(state),
        )
    } else {
        Line::styled("✗ .psd link missing", warning_style(state))
    };
    let lines = vec![
        label_value_line(state, "Root", state.workspace.root.clone()),
        Line::raw(""),
        gitignore,
        link,
        Line::raw(""),
        Line::styled(
            "Press i (or Enter) to run init — same as `psd-timelapse init`.",
            dim(state),
        ),
    ];
    frame.render_widget(
        Paragraph::new(lines)
            .block(block)
            .wrap(Wrap { trim: false }),
        area,
    );
}
