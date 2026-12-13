//! Monotonic progress aggregation for the local P0 controller.

use std::collections::HashMap;
use std::sync::Mutex;

use psd_shared::taxonomy_common_vo::Uuid;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};

use crate::contract_system_protocol::ISystemProgressProtocol;
use crate::taxonomy_system_constant::STAGE_COUNT;
use crate::taxonomy_system_vo::{MessageVO, ProgressSnapshotVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────────────

/// Aggregate progress monotonically for each run identity.
#[derive(Debug, Default)]
pub struct CapabilitiesSystemProgress {
    last_percent: Mutex<HashMap<Uuid, f64>>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────────────

impl ISystemProgressProtocol for CapabilitiesSystemProgress {
    fn snapshot(&self, run_id: Uuid, progress: PipelineProgress) -> ProgressSnapshotVO {
        let mut guard = match self.last_percent.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        if matches!(
            progress.stage,
            PipelineStage::Failed | PipelineStage::Cancelled
        ) {
            let frozen = guard.get(&run_id).copied().unwrap_or(0.0).clamp(0.0, 100.0);
            let message = MessageVO::new(progress.message.clone());
            return ProgressSnapshotVO {
                run_id,
                progress,
                message,
                overall_percent: frozen,
            };
        }

        let overall_percent = if matches!(progress.stage, PipelineStage::Completed) {
            100.0
        } else {
            let stage_pct = progress.percent();
            let idx = stage_index(progress.stage).unwrap_or(0) as f64;
            ((idx + stage_pct / 100.0) / (STAGE_COUNT as f64)) * 100.0
        };

        let previous = guard.get(&run_id).copied().unwrap_or(0.0);
        let monotonic_percent = previous.max(overall_percent).clamp(0.0, 100.0);
        guard.insert(run_id, monotonic_percent);
        let message = MessageVO::new(progress.message.clone());
        ProgressSnapshotVO {
            run_id,
            progress,
            message,
            overall_percent: monotonic_percent,
        }
    }

    fn reset(&self, run_id: Uuid) {
        let mut guard = match self.last_percent.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        guard.remove(&run_id);
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────────────

impl CapabilitiesSystemProgress {
    /// Construct a new monotonic progress tracker.
    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }
}

const fn stage_index(stage: PipelineStage) -> Option<usize> {
    match stage {
        PipelineStage::Idle | PipelineStage::Queued => Some(0),
        PipelineStage::Validating => Some(1),
        PipelineStage::Planning => Some(2),
        PipelineStage::Animating => Some(3),
        PipelineStage::Compositing => Some(4),
        PipelineStage::Encoding => Some(5),
        PipelineStage::Completed => Some(6),
        PipelineStage::Failed | PipelineStage::Cancelled => None,
    }
}
