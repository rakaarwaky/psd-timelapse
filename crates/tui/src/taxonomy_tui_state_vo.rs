//! `psd-tui` — Complete TUI state: tabs, jobs, overlays, busy marker, views.
//!
//! The state holds value objects only (no aggregate handles, no I/O), which is
//! what makes `handle_key`, `apply_worker_report`, and `draw` testable without
//! a terminal: a test builds a state literal and asserts on the next state.

use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

use crate::taxonomy_tui_busy_vo::TuiBusy;
use crate::taxonomy_tui_constant::SPINNER_FRAMES;
use crate::taxonomy_tui_job_vo::TuiJobRow;
use crate::taxonomy_tui_overlay_vo::TuiOverlay;
use crate::taxonomy_tui_stage_vo::TuiStageState;
use crate::taxonomy_tui_tab_vo::TuiTab;
use crate::taxonomy_tui_toast_vo::TuiToast;

/// Pipeline tab state: the PSD path, its edit mode, and the three stage rows.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct PipelineViewState {
    /// PSD path the stages run against.
    pub psd_path: String,
    /// Whether the path field is focused for typing (`e` enters, `Esc` leaves).
    pub editing: bool,
    /// Cursor position (character index) while `editing` is true.
    pub edit_cursor: usize,
    /// One row per entry of `PIPELINE_STAGES`, in run order.
    ///
    /// The literal length is asserted against `PIPELINE_STAGES` by the
    /// `pipeline_slots_match_stage_labels` unit test.
    pub stages: [TuiStageState; 3],
}

impl PipelineViewState {
    /// Mark every stage row pending again; the first row is started by the caller.
    pub fn reset_stages(&mut self) {
        self.stages = std::array::from_fn(|_| TuiStageState::Pending);
    }

    /// Enter edit mode with the cursor at the end of the current path.
    pub fn begin_edit(&mut self) {
        self.editing = true;
        self.edit_cursor = self.psd_path.chars().count();
    }

    /// Leave edit mode, keeping whatever text was typed.
    pub fn end_edit(&mut self) {
        self.editing = false;
    }
}

/// Workspace tab state, derived read-only from the filesystem and refreshed
/// after each `init` run.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct WorkspaceViewState {
    /// Workspace root directory (the process working directory at launch).
    pub root: String,
    /// `.gitignore` exists and lists a `.psd` entry.
    pub gitignore_ok: bool,
    /// The `.psd` entry (symlink or file) exists in the workspace root.
    pub psd_link_ok: bool,
    /// Symlink target of `.psd`, when it is a symlink.
    pub psd_link_target: Option<String>,
}

/// Complete state of the interactive TUI.
#[derive(Debug, Clone)]
pub struct InteractiveTuiState {
    /// Active tab.
    pub tab: TuiTab,
    /// Tab to return to when leaving Help.
    pub previous_tab: TuiTab,
    /// Jobs shown on the Jobs tab.
    pub jobs: Vec<TuiJobRow>,
    /// Selected row index into [`Self::jobs`], clamped to the list length.
    pub selected: usize,
    /// Modal currently covering the screen.
    pub overlay: TuiOverlay,
    /// One-line status message.
    pub toast: TuiToast,
    /// Background worker marker.
    pub busy: TuiBusy,
    /// Pipeline tab state.
    pub pipeline: PipelineViewState,
    /// Workspace tab state.
    pub workspace: WorkspaceViewState,
    /// EffectCraft transport used for compositor preparation.
    pub transport: EffectcraftTransportConfig,
    /// Whether colour may be emitted (`NO_COLOR` unset, DS-TUI-011).
    pub color: bool,
    /// Free-running tick used for the spinner frame.
    pub spinner: usize,
    /// Set once the operator confirmed quit; the event loop stops on the next pass.
    pub should_quit: bool,
}

impl InteractiveTuiState {
    /// Build a state for the given workspace root, transport, and colour mode.
    ///
    /// Does no I/O: the event loop refreshes jobs and workspace right after.
    #[must_use]
    pub fn new(
        workspace_root: impl Into<String>,
        transport: EffectcraftTransportConfig,
        color: bool,
    ) -> Self {
        Self {
            tab: TuiTab::Jobs,
            previous_tab: TuiTab::Jobs,
            jobs: Vec::new(),
            selected: 0,
            overlay: TuiOverlay::None,
            toast: TuiToast::default(),
            busy: TuiBusy::Idle,
            pipeline: PipelineViewState::default(),
            workspace: WorkspaceViewState {
                root: workspace_root.into(),
                ..WorkspaceViewState::default()
            },
            transport,
            color,
            spinner: 0,
            should_quit: false,
        }
    }

    /// Currently selected job row, if the list is non-empty.
    #[must_use]
    pub fn selected_job(&self) -> Option<&TuiJobRow> {
        self.jobs.get(self.selected)
    }

    /// Current spinner frame for the busy marker and running stage rows.
    #[must_use]
    pub fn spinner_frame(&self) -> &'static str {
        SPINNER_FRAMES[self.spinner % SPINNER_FRAMES.len()]
    }
}

impl Default for InteractiveTuiState {
    fn default() -> Self {
        Self::new(".", EffectcraftTransportConfig::McpStdio, true)
    }
}
