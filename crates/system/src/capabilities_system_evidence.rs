//! Structured local run-evidence capability.
//!
//! Every record written here passes through `RunEvidenceRecordVO` (DEVOPS-11)
//! as newline-delimited JSON. Evidence writes are best-effort so observability
//! never fails a render.

use std::collections::{BTreeMap, HashMap};
use std::fs::{self, File, OpenOptions};
use std::io::{BufWriter, Write};
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::time::Instant;

use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::utility_common_request_context::current_request_id;
use serde_json::{Value, json};

use crate::contract_system_protocol::{ISystemEvidenceProtocol, ISystemLoggingProtocol};
use crate::taxonomy_system_constant::TERMINAL_STAGE_VALUES;
use crate::taxonomy_system_error::SystemDomainError;
use crate::taxonomy_system_vo::{
    MessageVO, ProgressSnapshotVO, RunEvidenceRecordVO, RunPathsVO, Timestamp, ToggleVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────────────

#[derive(Default)]
struct EvidenceState {
    paths: HashMap<Uuid, FilePath>,
    handles: HashMap<Uuid, BufWriter<File>>,
    opened_at: HashMap<Uuid, Instant>,
}

/// Write lifecycle evidence as newline-delimited JSON records.
pub struct CapabilitiesSystemEvidence {
    logger: Arc<dyn ISystemLoggingProtocol>,
    state: Mutex<EvidenceState>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────────────

impl ISystemEvidenceProtocol for CapabilitiesSystemEvidence {
    fn initialize(&self, paths: &RunPathsVO) -> Result<ToggleVO, SystemDomainError> {
        let evidence_path = Path::new(&paths.log_path.value);
        if let Some(parent) = evidence_path.parent() {
            fs::create_dir_all(parent).map_err(|err| {
                SystemDomainError::Io(format!(
                    "failed to create evidence directory {}: {err}",
                    parent.display()
                ))
            })?;
        }
        let file = File::create(evidence_path).map_err(|err| {
            SystemDomainError::Io(format!(
                "failed to create evidence file {}: {err}",
                evidence_path.display()
            ))
        })?;
        let mut guard = match self.state.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        guard.paths.insert(paths.run_id, paths.log_path.clone());
        guard.handles.insert(paths.run_id, BufWriter::new(file));
        guard.opened_at.insert(paths.run_id, Instant::now());
        Ok(ToggleVO::new(true))
    }

    fn record_progress(&self, snapshot: &ProgressSnapshotVO) -> ToggleVO {
        let stage = snapshot.progress.stage.as_str().to_owned();
        let status = if TERMINAL_STAGE_VALUES.contains(&stage.as_str()) {
            stage.clone()
        } else {
            "progress".to_owned()
        };
        let duration = {
            let guard = match self.state.lock() {
                Ok(g) => g,
                Err(poisoned) => poisoned.into_inner(),
            };
            Self::elapsed_for(&guard, snapshot.run_id)
        };
        let mut details = BTreeMap::new();
        details.insert("current".into(), json!(snapshot.progress.current));
        details.insert("total".into(), json!(snapshot.progress.total));
        details.insert("percent".into(), json!(snapshot.percent()));
        details.insert("message".into(), json!(snapshot.message.value));

        let record = RunEvidenceRecordVO {
            run_id: snapshot.run_id,
            status,
            timestamp: Timestamp::now(),
            stage: Some(stage),
            error_code: None,
            error_detail: None,
            duration,
            request_id: current_request_id(),
            details,
        };
        self.append_record(snapshot.run_id, &record.to_json_value());
        ToggleVO::new(true)
    }

    fn record_error(&self, run_id: Uuid, message: &MessageVO, code: &str, stage: &str) -> ToggleVO {
        let duration = {
            let guard = match self.state.lock() {
                Ok(g) => g,
                Err(poisoned) => poisoned.into_inner(),
            };
            Self::elapsed_for(&guard, run_id)
        };
        let record = RunEvidenceRecordVO {
            run_id,
            status: "error".to_owned(),
            timestamp: Timestamp::now(),
            stage: if stage.is_empty() {
                None
            } else {
                Some(stage.to_owned())
            },
            error_code: if code.is_empty() {
                None
            } else {
                Some(code.to_owned())
            },
            error_detail: Some(message.value.clone()),
            duration,
            request_id: current_request_id(),
            details: BTreeMap::new(),
        };
        self.append_record(run_id, &record.to_json_value());
        ToggleVO::new(true)
    }

    fn log_path(&self, run_id: Uuid) -> Option<FilePath> {
        let guard = match self.state.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        guard.paths.get(&run_id).cloned()
    }

    fn flush(&self, run_id: Uuid) -> ToggleVO {
        let mut guard = match self.state.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        guard.opened_at.remove(&run_id);
        let Some(mut writer) = guard.handles.remove(&run_id) else {
            return ToggleVO::new(false);
        };
        drop(guard);
        if let Err(err) = writer.flush() {
            self.logger
                .warning(&format!("evidence flush failed for run {run_id}: {err}"));
            return ToggleVO::new(false);
        }
        ToggleVO::new(true)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────────────

impl std::fmt::Debug for CapabilitiesSystemEvidence {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("CapabilitiesSystemEvidence").finish()
    }
}

impl CapabilitiesSystemEvidence {
    /// Construct an evidence writer using the root-wired app logging port.
    #[must_use]
    pub fn new(logger: Arc<dyn ISystemLoggingProtocol>) -> Self {
        Self {
            logger,
            state: Mutex::new(EvidenceState::default()),
        }
    }

    fn elapsed_for(state: &EvidenceState, run_id: Uuid) -> Option<f64> {
        state.opened_at.get(&run_id).map(|opened| {
            let secs = opened.elapsed().as_secs_f64();
            (secs * 1000.0).round() / 1000.0
        })
    }

    fn append_record(&self, run_id: Uuid, value: &Value) {
        let Ok(encoded) = serde_json::to_string(value) else {
            self.logger
                .warning("evidence record dropped: JSON serialization failed");
            return;
        };
        let line = format!("{encoded}\n");
        let mut guard = match self.state.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        if let Some(writer) = guard.handles.get_mut(&run_id) {
            if writer.write_all(line.as_bytes()).is_ok() && writer.flush().is_ok() {
                return;
            }
            self.logger.warning(&format!(
                "evidence handle unusable for run {run_id}, reopening"
            ));
            guard.handles.remove(&run_id);
        }
        let Some(evidence_path) = guard.paths.get(&run_id).cloned() else {
            return;
        };
        match OpenOptions::new()
            .create(true)
            .append(true)
            .open(&evidence_path.value)
        {
            Ok(mut file) => {
                if let Err(err) = file.write_all(line.as_bytes()) {
                    self.logger
                        .warning(&format!("evidence record dropped for run {run_id}: {err}"));
                }
            }
            Err(err) => {
                self.logger
                    .warning(&format!("evidence record dropped for run {run_id}: {err}"));
            }
        }
    }
}
