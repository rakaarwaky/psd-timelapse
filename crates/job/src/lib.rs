//! `psd-job` — Job orchestration capabilities for PSD Timelapse.
//!
//! AES 7-layer crate exposing six capabilities:
//! - `capabilities_job_run` — queue a new job
//! - `capabilities_job_render` — render a queued job to MP4 or a PNG sequence via EffectCraft
//! - `capabilities_job_list` — list all jobs (reloads the persisted ledger)
//! - `capabilities_job_status` — query live telemetry for a running job
//! - `capabilities_job_cancel` — cancel a running/queued job
//! - `capabilities_job_prepare` — validate a PSD and prepare its EffectCraft scene
//!
//! Surfaces call the `IJobAggregate::execute` verb only; queue-time validation
//! and render auto-prepare policy live in the orchestrator (ARCH-S2-001).

#![forbid(unsafe_code)]

pub mod agent_job_orchestrator;
pub mod capabilities_job_cancel;
pub mod capabilities_job_list;
pub mod capabilities_job_prepare;
pub mod capabilities_job_registry;
pub mod capabilities_job_render;
pub mod capabilities_job_run;
pub mod capabilities_job_status;
pub mod contract_job_aggregate;
pub mod contract_job_protocol;
pub mod root_job_container;
pub mod taxonomy_job_constant;
pub mod taxonomy_job_error;
pub mod taxonomy_job_event;
pub mod taxonomy_job_request;
pub mod taxonomy_job_response;
pub mod taxonomy_job_vo;
pub mod utility_job_paths;
pub mod utility_job_persistence;

pub use agent_job_orchestrator::JobOrchestrator;
pub use capabilities_job_cancel::CapabilitiesJobCancel;
pub use capabilities_job_list::CapabilitiesJobList;
pub use capabilities_job_prepare::CapabilitiesJobPrepare;
pub use capabilities_job_registry::JobRegistry;
pub use capabilities_job_render::CapabilitiesJobRender;
pub use capabilities_job_run::CapabilitiesJobRun;
pub use capabilities_job_status::CapabilitiesJobStatus;
pub use contract_job_aggregate::IJobAggregate;
pub use root_job_container::{JobContainer, build_job_orchestrator};
pub use taxonomy_job_constant::JOB_REGISTRY_MAX_SIZE;
pub use taxonomy_job_error::JobError;
pub use taxonomy_job_event::{JobCancelled, JobCompleted, JobCreated, JobEvent, JobFailed};
pub use taxonomy_job_request::JobRequestVO;
pub use taxonomy_job_response::JobResponseVO;
pub use taxonomy_job_vo::{
    InputPathVO, JobConfigVO, JobDurationVO, JobErrorDetailVO, JobId, JobListItemVO,
    JobOperationVO, JobProgressVO, JobRunVO, JobStageVO, JobStatusVO, OutputPathVO, RenderFormatVO,
};
