//! `psd-tui` — Outcome value objects reported by background workers.
//!
//! The event layer (`taxonomy_tui_report_event`) may not carry raw primitives
//! (AES401), so every worker message travels as one of these wrappers: a
//! [`TuiDetailVO`] is either the artifact path on success or the error text on
//! failure, and the two enums below say which.

use std::fmt;

/// Free-form detail line: an artifact path on success, an error text on failure.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct TuiDetailVO(String);

impl TuiDetailVO {
    /// Wrap one detail line.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }

    /// Borrow the wrapped line.
    #[must_use]
    pub fn value(&self) -> &str {
        &self.0
    }
}

impl fmt::Display for TuiDetailVO {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

/// Result of one unit of work (a render, or a single pipeline stage).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum TuiStepOutcomeVO {
    /// The unit finished; the detail is the artifact path or summary line.
    Succeeded(TuiDetailVO),
    /// The unit failed; the detail is the error text.
    Failed(TuiDetailVO),
}

impl TuiStepOutcomeVO {
    /// Build a successful outcome.
    #[must_use]
    pub fn succeeded(detail: impl Into<String>) -> Self {
        Self::Succeeded(TuiDetailVO::new(detail))
    }

    /// Build a failed outcome.
    #[must_use]
    pub fn failed(detail: impl Into<String>) -> Self {
        Self::Failed(TuiDetailVO::new(detail))
    }

    /// Borrow the detail line regardless of outcome.
    #[must_use]
    pub const fn detail(&self) -> &TuiDetailVO {
        match self {
            Self::Succeeded(detail) | Self::Failed(detail) => detail,
        }
    }
}

/// Result of a whole staged run (the three pipeline stages together).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum TuiRunOutcomeVO {
    /// Every stage finished.
    Completed,
    /// A stage failed and the run stopped; the detail is the error text.
    Failed(TuiDetailVO),
}

impl TuiRunOutcomeVO {
    /// Build a failed run outcome.
    #[must_use]
    pub fn failed(detail: impl Into<String>) -> Self {
        Self::Failed(TuiDetailVO::new(detail))
    }
}
