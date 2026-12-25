//! `psd-tui` — The one-line status message (toast) drawn under the key hints.
//!
//! DS-TUI-011: severity is carried by a glyph *and* a word, never by colour
//! alone, so the line still reads on a monochrome terminal.

/// Severity of the one-line status message.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum TuiToastKind {
    /// Neutral information.
    #[default]
    Info,
    /// The last action succeeded.
    Success,
    /// The last action failed; the text names what to try next.
    Error,
}

impl TuiToastKind {
    /// Glyph prefixed to the message for this severity.
    #[must_use]
    pub const fn glyph(self) -> &'static str {
        match self {
            TuiToastKind::Info => "·",
            TuiToastKind::Success => "✓",
            TuiToastKind::Error => "✗",
        }
    }
}

/// One-line status message shown in the bottom row of the screen.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct TuiToast {
    /// Severity of the message.
    pub kind: TuiToastKind,
    /// Message text.
    pub text: String,
}

impl TuiToast {
    /// Build a neutral message.
    #[must_use]
    pub fn info(text: impl Into<String>) -> Self {
        Self {
            kind: TuiToastKind::Info,
            text: text.into(),
        }
    }

    /// Build a success message.
    #[must_use]
    pub fn success(text: impl Into<String>) -> Self {
        Self {
            kind: TuiToastKind::Success,
            text: text.into(),
        }
    }

    /// Build an error message naming the next step.
    #[must_use]
    pub fn error(text: impl Into<String>) -> Self {
        Self {
            kind: TuiToastKind::Error,
            text: text.into(),
        }
    }
}
