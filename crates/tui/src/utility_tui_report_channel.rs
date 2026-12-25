//! `psd-tui` — The worker-report channel helper.
//!
//! AES404: one stateless function. A worker may outlive the session (the
//! operator can quit while a render runs), so sending a report has to tolerate a
//! closed channel without turning a finished render into a panic.

use std::sync::mpsc::Sender;

use crate::taxonomy_tui_report_event::TuiWorkerReport;

/// Send one report to the event loop, ignoring a closed channel.
pub fn send_report(sender: &Sender<TuiWorkerReport>, report: TuiWorkerReport) {
    let _ = sender.send(report);
}
