//! `psd-tui` — Compile-time constants for the interactive TUI surface.
//!
//! AES401: a `taxonomy_*_constant` file carries `pub const` items only, so the
//! layout tokens, cadences, and help text stay free of runtime state.

use std::time::Duration;

/// Smallest terminal width the layout agrees to draw (DS-TUI-010).
pub const MIN_TERMINAL_WIDTH: u16 = 78;

/// Smallest terminal height the layout agrees to draw (DS-TUI-010).
pub const MIN_TERMINAL_HEIGHT: u16 = 22;

/// Event-loop tick: the redraw cadence and the worker-report drain cadence.
pub const TUI_TICK: Duration = Duration::from_millis(200);

/// Jobs tab auto-refresh cadence (re-runs `job list` plus a `job status` poll).
pub const TUI_REFRESH_INTERVAL: Duration = Duration::from_secs(2);

/// Spinner frames cycled by the busy marker and by a running stage row.
pub const SPINNER_FRAMES: [&str; 4] = ["⠋", "⠙", "⠹", "⠸"];

/// Stage labels of the Pipeline tab, in run order (DS-TUI-005).
pub const PIPELINE_STAGES: [&str; 3] = ["Scripting", "Animator", "Compositor"];

/// Width of the `█░` progress bar drawn in the job detail pane.
pub const PROGRESS_BAR_WIDTH: usize = 24;

/// Label column width shared by every `label value` detail line.
pub const DETAIL_LABEL_WIDTH: usize = 10;

/// Character budget of the workspace root rendered in the header.
pub const HEADER_PATH_BUDGET: usize = 40;

/// Character budget of a job id rendered as a short handle.
pub const SHORT_JOB_ID_LEN: usize = 8;

/// Usage text printed by `psd-timelapse tui --help` (DS-TUI-002).
pub const TUI_USAGE: &str = concat!(
    "tui — interactive terminal UI for job, pipeline, and workspace control\n\n",
    "usage: psd-timelapse tui\n\n",
    "tabs    1 Jobs · 2 Pipeline · 3 Workspace · 4 Help   (Tab / Shift-Tab cycles)\n",
    "keys    n new job · r render · c cancel · s refresh · e edit PSD path · t transport\n",
    "        Enter confirm/run · Esc close dialog · ? help · q quit\n",
    "notes   requires an interactive terminal (stdin and stdout must be TTYs);\n",
    "        the non-interactive commands stay available: help, job, init, debug",
);
