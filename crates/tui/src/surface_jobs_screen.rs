//! `psd-tui` — The Jobs tab: queue list on the left, detail on the right.
//!
//! AES406 smart surface: the landing screen (DS-TUI-004). The list answers "what
//! is in the queue" at a glance, and the detail pane answers "what do I do next"
//! with the full job id, both paths, the live progress, and one next-step line.

use psd_job::taxonomy_job_vo::JobStatusVO;
use ratatui::Frame;
use ratatui::layout::{Constraint, Layout, Rect};
use ratatui::style::{Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, List, ListItem, ListState, Paragraph, Wrap};

use crate::taxonomy_tui_constant::PROGRESS_BAR_WIDTH;
use crate::taxonomy_tui_job_vo::TuiJobRow;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::utility_tui_display_format::{file_label, progress_bar, status_glyph};
use crate::utility_tui_style_palette::{dim, label_value_line, status_style};

/// Two-column Jobs tab: the list on the left, the selected job on the right.
pub fn draw_jobs_tab(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let chunks = Layout::horizontal([Constraint::Percentage(46), Constraint::Percentage(54)])
        .areas::<2>(area);
    draw_job_list(frame, chunks[0], state);
    draw_job_detail(frame, chunks[1], state);
}

/// The queue itself, with an empty state that names the next keystroke.
pub fn draw_job_list(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let block = Block::bordered().title(format!(" Jobs ({}) ", state.jobs.len()));
    if state.jobs.is_empty() {
        let empty = Paragraph::new(vec![
            Line::raw(""),
            Line::styled(
                " No jobs in this queue yet.",
                Style::new().add_modifier(Modifier::BOLD),
            ),
            Line::raw(""),
            Line::raw(" Press n to queue your first PSD."),
            Line::raw(" Press ? for the full keyboard map."),
        ])
        .block(block);
        frame.render_widget(empty, area);
        return;
    }
    let items: Vec<ListItem> = state
        .jobs
        .iter()
        .map(|row| ListItem::new(job_row_line(state, row)))
        .collect();
    let list = List::new(items)
        .block(block)
        .highlight_symbol("▸ ")
        .highlight_style(Style::new().add_modifier(Modifier::BOLD | Modifier::REVERSED));
    let mut list_state = ListState::default().with_selected(Some(state.selected));
    frame.render_stateful_widget(list, area, &mut list_state);
}

/// One list row: glyph, short id, status word, percent, and the PSD file name.
fn job_row_line(state: &InteractiveTuiState, row: &TuiJobRow) -> Line<'static> {
    let percent = row
        .percent
        .map_or_else(|| "   ".to_string(), |value| format!("{value:>3}%"));
    Line::from(vec![
        Span::styled(
            format!("{} ", status_glyph(row.status)),
            status_style(state, row.status),
        ),
        Span::styled(row.short_id(), Style::new().add_modifier(Modifier::BOLD)),
        Span::raw(format!(
            "  {:<9} {percent}  {}",
            row.status.label(),
            file_label(&row.input_path)
        )),
    ])
}

/// Everything `job status` knows about the selected job, plus the next step.
pub fn draw_job_detail(frame: &mut Frame, area: Rect, state: &InteractiveTuiState) {
    let block = Block::bordered().title(" Job detail ");
    let Some(row) = state.selected_job() else {
        let hint = Paragraph::new(vec![
            Line::raw(""),
            Line::raw(" Select a job on the left, or press n to queue one."),
        ])
        .block(block);
        frame.render_widget(hint, area);
        return;
    };
    let mut lines = vec![
        label_value_line(state, "Job", row.job_id.to_string()),
        Line::from(vec![
            Span::styled("Status    ", dim(state)),
            Span::styled(
                format!("{} {}", status_glyph(row.status), row.status.label()),
                status_style(state, row.status),
            ),
        ]),
        label_value_line(state, "Input", row.input_path.clone()),
        label_value_line(state, "Output", row.output_path.clone()),
    ];
    if let Some(stage) = &row.stage {
        lines.push(label_value_line(state, "Stage", stage.clone()));
    }
    let percent = row.display_percent();
    lines.push(Line::from(vec![
        Span::styled("Progress  ", dim(state)),
        Span::raw(format!(
            "{} {percent:>3}%",
            progress_bar(percent, PROGRESS_BAR_WIDTH)
        )),
    ]));
    lines.push(Line::raw(""));
    lines.push(Line::styled(next_step_hint(row.status), dim(state)));
    frame.render_widget(
        Paragraph::new(lines)
            .block(block)
            .wrap(Wrap { trim: false }),
        area,
    );
}

/// The single most useful next action for a job in this state.
fn next_step_hint(status: JobStatusVO) -> &'static str {
    match status {
        JobStatusVO::Queued => "Next: press r to render this job (choose mp4 or png-sequence).",
        JobStatusVO::Running => "Rendering — progress refreshes every 2 s; press c to cancel.",
        JobStatusVO::Completed => "Done — open the Output path above to view the result.",
        JobStatusVO::Failed => "Failed — press s to refresh, then n to queue a new run.",
        JobStatusVO::Cancelled => "Cancelled — press n to queue a new run.",
    }
}
