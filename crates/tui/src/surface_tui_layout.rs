//! `psd-tui` — Screen frame: header, tab bar, key hints, status line.
//!
//! AES406 smart surface: these are the passive surfaces of the screen. They read
//! state and emit spans; they never call an aggregate and never mutate anything,
//! which is what lets the `TestBackend` tests assert on whole frames.

use ratatui::Frame;
use ratatui::layout::{Alignment, Constraint, Layout, Rect};
use ratatui::style::{Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::{Paragraph, Tabs, Wrap};

use crate::taxonomy_tui_constant::{HEADER_PATH_BUDGET, MIN_TERMINAL_HEIGHT, MIN_TERMINAL_WIDTH};
use crate::taxonomy_tui_overlay_vo::TuiOverlay;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_tab_vo::TuiTab;
use crate::utility_tui_display_format::display_path;
use crate::utility_tui_style_palette::{accent, dim, paint, toast_style};

/// Header row: brand and version on the left, workspace root and transport right.
pub fn draw_header(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let right = format!(
        " {} · effectcraft: {} ",
        display_path(&state.workspace.root, HEADER_PATH_BUDGET),
        state.transport.as_cli_value()
    );
    let right_width = u16::try_from(right.chars().count()).unwrap_or(u16::MAX);
    let chunks =
        Layout::horizontal([Constraint::Min(20), Constraint::Length(right_width)]).areas::<2>(area);
    let title = Line::from(vec![
        Span::styled(" PSD Timelapse ", accent(state)),
        Span::styled(format!("v{}", env!("CARGO_PKG_VERSION")), dim(state)),
    ]);
    frame.render_widget(Paragraph::new(title), chunks[0]);
    frame.render_widget(
        Paragraph::new(Line::from(Span::raw(right))).alignment(Alignment::Right),
        chunks[1],
    );
}

/// Tab bar: `1 Jobs · 2 Pipeline · 3 Workspace · 4 Help`.
pub fn draw_tab_bar(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let titles = TuiTab::ALL
        .iter()
        .map(|tab| Line::from(format!(" {} {} ", tab.index() + 1, tab.label())));
    let tabs = Tabs::new(titles)
        .select(state.tab.index())
        .divider("·")
        .highlight_style(
            Style::new()
                .fg(paint(state, ratatui::style::Color::Cyan))
                .add_modifier(Modifier::BOLD | Modifier::UNDERLINED),
        );
    frame.render_widget(tabs, area);
}

/// Contextual key hints for the active tab, or for the open dialog.
pub fn draw_hints(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let pairs: &[(&str, &str)] = match &state.overlay {
        TuiOverlay::NewJob(_) => &[
            ("Enter", "queue job"),
            ("Esc", "cancel"),
            ("Backspace", "edit path"),
        ],
        TuiOverlay::RenderJob(_) => &[
            ("Tab", "switch format"),
            ("Enter", "start render"),
            ("Esc", "back"),
        ],
        TuiOverlay::ConfirmCancel(_) => &[("y", "cancel job"), ("n / Esc", "keep job")],
        TuiOverlay::ConfirmQuit => &[("y", "quit anyway"), ("n / Esc", "stay")],
        TuiOverlay::None => match state.tab {
            TuiTab::Jobs => &[
                ("n", "new"),
                ("r", "render"),
                ("c", "cancel"),
                ("s", "refresh"),
                ("Tab", "tabs"),
                ("?", "help"),
                ("q", "quit"),
            ],
            TuiTab::Pipeline if state.pipeline.editing => &[
                ("Enter", "keep path"),
                ("Esc", "leave field"),
                ("Backspace", "edit path"),
            ],
            TuiTab::Pipeline => &[
                ("e", "edit PSD"),
                ("t", "transport"),
                ("Enter", "run stages"),
                ("Tab", "tabs"),
                ("q", "quit"),
            ],
            TuiTab::Workspace => &[("i", "run init"), ("Tab", "tabs"), ("q", "quit")],
            TuiTab::Help => &[("Esc", "back"), ("Tab", "tabs"), ("q", "quit")],
        },
    };
    let mut spans = vec![Span::raw(" ")];
    for (key, label) in pairs {
        spans.push(Span::styled(
            format!(" {key} "),
            Style::new()
                .fg(paint(state, ratatui::style::Color::Yellow))
                .add_modifier(Modifier::BOLD),
        ));
        spans.push(Span::styled(format!("{label}  "), dim(state)));
    }
    frame.render_widget(Paragraph::new(Line::from(spans)), area);
}

/// Status line: the last toast on the left, spinner plus busy label on the right.
pub fn draw_toast(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let right = state
        .busy
        .label()
        .map(|label| format!("{} {label} ", state.spinner_frame()))
        .unwrap_or_default();
    let right_width = u16::try_from(right.chars().count()).unwrap_or(u16::MAX);
    let chunks =
        Layout::horizontal([Constraint::Min(10), Constraint::Length(right_width)]).areas::<2>(area);
    let left = Line::from(vec![
        Span::raw(" "),
        Span::styled(
            format!("{} ", state.toast.kind.glyph()),
            toast_style(state, state.toast.kind),
        ),
        Span::raw(state.toast.text.clone()),
    ]);
    frame.render_widget(Paragraph::new(left), chunks[0]);
    frame.render_widget(
        Paragraph::new(Line::from(Span::styled(
            right,
            Style::new().fg(paint(state, ratatui::style::Color::Yellow)),
        )))
        .alignment(Alignment::Right),
        chunks[1],
    );
}

/// Center `width`×`height` inside `area` (never larger than the area itself).
#[must_use]
pub fn centered_rect(width: u16, height: u16, area: Rect) -> Rect {
    let resolved_width = width.min(area.width);
    let resolved_height = height.min(area.height);
    Rect {
        x: area.x + (area.width - resolved_width) / 2,
        y: area.y + (area.height - resolved_height) / 2,
        width: resolved_width,
        height: resolved_height,
    }
}

/// Explain the minimum size instead of drawing a corrupted layout (DS-TUI-010).
pub fn draw_too_small(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let message = vec![
        Line::styled(
            "Terminal too small",
            Style::new().add_modifier(Modifier::BOLD),
        ),
        Line::raw(""),
        Line::styled(
            format!(
                "need at least {}x{}, now {}x{}",
                MIN_TERMINAL_WIDTH, MIN_TERMINAL_HEIGHT, area.width, area.height
            ),
            dim(state),
        ),
        Line::raw("resize the window — press q to quit"),
    ];
    frame.render_widget(
        Paragraph::new(message)
            .alignment(Alignment::Center)
            .wrap(Wrap { trim: true }),
        area,
    );
}
