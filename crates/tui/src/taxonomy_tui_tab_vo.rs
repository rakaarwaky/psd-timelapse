//! `psd-tui` — Top-level TUI screens as a value object.
//!
//! One tab per operator workflow (DS-TUI-003): the job queue, the stage
//! pipeline, the workspace, and the keyboard map. The tab bar and the `1`..`4`
//! keys both read [`TuiTab::index`], so ordering lives in exactly one place.

/// Top-level TUI screens.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum TuiTab {
    /// Job queue list plus the selected-job detail (the landing screen).
    #[default]
    Jobs,
    /// Stage-by-stage pipeline view (`debug scripting|animator|compositor`).
    Pipeline,
    /// Workspace status plus the `init` action.
    Workspace,
    /// Keyboard map, CLI equivalents, accessibility notes.
    Help,
}

impl TuiTab {
    /// Every tab in display order.
    pub const ALL: [TuiTab; 4] = [
        TuiTab::Jobs,
        TuiTab::Pipeline,
        TuiTab::Workspace,
        TuiTab::Help,
    ];

    /// Zero-based tab position (drives the `1`..`4` keys and the tab bar).
    #[must_use]
    pub const fn index(self) -> usize {
        match self {
            TuiTab::Jobs => 0,
            TuiTab::Pipeline => 1,
            TuiTab::Workspace => 2,
            TuiTab::Help => 3,
        }
    }

    /// Human label shown in the tab bar.
    #[must_use]
    pub const fn label(self) -> &'static str {
        match self {
            TuiTab::Jobs => "Jobs",
            TuiTab::Pipeline => "Pipeline",
            TuiTab::Workspace => "Workspace",
            TuiTab::Help => "Help",
        }
    }

    /// Tab reached by `Tab`, wrapping Help → Jobs.
    #[must_use]
    pub const fn next_tab(self) -> TuiTab {
        Self::ALL[(self.index() + 1) % Self::ALL.len()]
    }

    /// Tab reached by `Shift-Tab`, wrapping Jobs → Help.
    #[must_use]
    pub const fn previous_tab(self) -> TuiTab {
        Self::ALL[(self.index() + Self::ALL.len() - 1) % Self::ALL.len()]
    }

    /// Resolve a `1`..`4` digit to its tab, or `None` for any other character.
    #[must_use]
    pub const fn from_digit(digit: char) -> Option<TuiTab> {
        match digit {
            '1' => Some(TuiTab::Jobs),
            '2' => Some(TuiTab::Pipeline),
            '3' => Some(TuiTab::Workspace),
            '4' => Some(TuiTab::Help),
            _ => None,
        }
    }
}
