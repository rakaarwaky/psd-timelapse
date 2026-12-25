//! `psd-tui` — The Help tab: the key map, the CLI equivalents, accessibility.
//!
//! AES406 smart surface: passive by design (DS-TUI-013). Every action on every
//! other tab is reachable from the keyboard, so the map is the complete
//! reference — and each keystroke names the CLI command it mirrors, so an
//! operator can leave the TUI and script the same step.

use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::style::{Modifier, Style};
use ratatui::text::Line;
use ratatui::widgets::{Block, Paragraph, Wrap};

use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::utility_tui_style_palette::dim;

/// Help tab: keyboard map, CLI equivalents, accessibility notes.
pub fn draw_help_tab(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let block = Block::bordered().title(" Help — keys, CLI equivalents ");
    let bold = Style::new().add_modifier(Modifier::BOLD);
    let lines = vec![
        Line::styled(" Keyboard map", bold),
        Line::raw("  1 2 3 4            Jobs · Pipeline · Workspace · Help"),
        Line::raw("  Tab / Shift-Tab    cycle tabs            Esc  close dialog / leave Help"),
        Line::raw("  ↑ ↓  /  j k        move the job selection  g G Home End  first / last job"),
        Line::raw("  n                  new render job (PSD path dialog)"),
        Line::raw("  r                  render the selected queued job (format dialog)"),
        Line::raw("  c                  cancel the selected job (confirm dialog)"),
        Line::raw("  s / F5             refresh the job list (also every 2 s)"),
        Line::raw("  e / t              Pipeline: edit the PSD path / toggle the transport"),
        Line::raw("  Enter              confirm dialog · run stages · Workspace: run init"),
        Line::raw("  ?  help            q  quit (asks first while a render is running)"),
        Line::raw(""),
        Line::styled(" CLI equivalents — same aggregates, scriptable", bold),
        Line::raw("  psd-timelapse job run <input.psd>"),
        Line::raw("  psd-timelapse job render <job_id> [--format mp4|png-sequence]"),
        Line::raw("  psd-timelapse job list | job status <job_id> | job cancel <job_id>"),
        Line::raw("  psd-timelapse init"),
        Line::raw("  psd-timelapse debug scripting|animator|compositor <input.psd>"),
        Line::raw(""),
        Line::styled(" Accessibility", bold),
        Line::raw("  NO_COLOR is honoured; every state carries a glyph and a word, never colour"),
        Line::raw("  alone. Every action has a keyboard path. A full-screen TUI has no"),
        Line::raw("  screen-reader tree — use the CLI equivalents above, or `psd-timelapse help`."),
        Line::raw(""),
        Line::styled(
            format!(
                "  workspace root: {}",
                crate::utility_tui_display_format::display_path(&state.workspace.root, 64)
            ),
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
