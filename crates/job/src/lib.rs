//! `psd-job` — Job orchestration capabilities for PSD Timelapse.
//!
//! AES 7-layer crate exposing four capabilities:
//! - `capabilities_job_run` — execute a new job end-to-end
//! - `capabilities_job_list` — list all jobs
//! - `capabilities_job_status` — query live telemetry for a running job
//! - `capabilities_job_cancel` — cancel a running/queued job

#![forbid(unsafe_code)]

pub mod agent_job_orchestrator;
pub mod capabilities_job_cancel;
pub mod capabilities_job_list;
pub mod capabilities_job_run;
pub mod capabilities_job_status;
pub mod contract_job_aggregate;
pub mod contract_job_protocol;
pub mod root_job_container;
pub mod taxonomy_job_constant;
pub mod taxonomy_job_entity;
pub mod taxonomy_job_error;
pub mod taxonomy_job_event;
pub mod taxonomy_job_identity;
pub mod taxonomy_job_request;
pub mod taxonomy_job_response;
pub mod taxonomy_job_vo;

pub use agent_job_orchestrator::JobOrchestrator;
pub use capabilities_job_cancel::CapabilitiesJobCancel;
pub use capabilities_job_list::CapabilitiesJobList;
pub use capabilities_job_run::CapabilitiesJobRun;
pub use capabilities_job_status::CapabilitiesJobStatus;
pub use contract_job_aggregate::IJobAggregate;
pub use root_job_container::{build_job_orchestrator, JobContainer};
pub use taxonomy_job_constant::JOB_REGISTRY_MAX_SIZE;
pub use taxonomy_job_entity::Job;
pub use taxonomy_job_error::JobError;
pub use taxonomy_job_event::{JobCancelled, JobCompleted, JobCreated, JobFailed};
pub use taxonomy_job_request::{JobRequest, JobRequestVO};
pub use taxonomy_job_response::{JobResponse, JobResponseVO};
pub use taxonomy_job_identity::{
    JobDurationVO, JobErrorDetailVO, JobId, InputPathVO, JobStageVO, OutputPathVO,
};
pub use taxonomy_job_vo::{
    JobConfigVO, JobListItemVO, JobOperationVO, JobProgressVO, JobRegistry, JobRunVO, JobStatusVO,
};
