//! Agent orchestrator for the Job feature.
//!
//! Coordinates the run/render/list/status/cancel capabilities into the
//! `IJobAggregate` single-entry-point surface (AES402/AES405). Owns the
//! queue-time validation and render auto-prepare policy (ARCH-S2-001) and
//! emits the FRD job domain events through an optional sink (SA-S5-002).

use std::path::{Path, PathBuf};
use std::sync::Arc;

use crate::contract_job_aggregate::IJobAggregate;
use crate::contract_job_protocol::{
    IJobCancelProtocol, IJobListProtocol, IJobPrepareProtocol, IJobRegistryProtocol,
    IJobRenderProtocol, IJobRunProtocol, IJobStatusProtocol, JobEventSink,
};
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_event::{JobCancelled, JobCompleted, JobCreated, JobEvent, JobFailed};
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_response::JobResponseVO;
use crate::taxonomy_job_vo::{
    JobConfigVO, JobErrorDetailVO, JobId, JobOperationVO, JobProgressVO, JobStatusVO,
};
use crate::utility_job_paths::{job_ecproj_path, job_scene_dir};
use crate::utility_job_persistence as persistence;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Job orchestrator implementing the `IJobAggregate` contract.
///
/// Owns one shared [`IJobRegistryProtocol`] and the capability seams
/// (AES405: exactly one capability seam per verb family, no storage-only
/// fields beyond the coordination state).
pub struct JobOrchestrator {
    runner: Arc<dyn IJobRunProtocol>,
    lister: Arc<dyn IJobListProtocol>,
    statuser: Arc<dyn IJobStatusProtocol>,
    canceller: Arc<dyn IJobCancelProtocol>,
    renderer: Arc<dyn IJobRenderProtocol>,
    registry: Arc<dyn IJobRegistryProtocol>,
    config: JobConfigVO,
    prepare: Option<Arc<dyn IJobPrepareProtocol>>,
    event_sink: Option<JobEventSink>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobAggregate for JobOrchestrator {
    fn execute(&self, request: JobRequestVO) -> Result<JobResponseVO, JobError> {
        match request.operation {
            JobOperationVO::Run => {
                // Queue-time PSD validation (moved off the surface, ARCH-S2-001).
                if let Some(prepare) = &self.prepare
                    && let Some(input_path) = request.input_path.as_deref()
                {
                    prepare.validate_psd(input_path)?;
                }
                let mut run = if self.prepare.is_some() {
                    self.runner.create_job(&request, &self.config)?
                } else {
                    self.runner
                        .run_job(self.registry.as_ref(), &request, &self.config)?
                };
                // Do not publish a queued job until its scene is ready. This also
                // prevents another process from rendering a half-written scene.
                if let Some(prepare) = &self.prepare {
                    let output = Path::new(&run.output_path.0);
                    let work_dir = output.parent().unwrap_or_else(|| Path::new("."));
                    let scene_dir = job_scene_dir(work_dir, &run.job_id);
                    let preparation = prepare
                        .prepare_scene(Path::new(&run.input_path.0), &scene_dir, request.transport)
                        .and_then(|_| {
                            if job_ecproj_path(work_dir, &run.job_id).is_file() {
                                Ok(())
                            } else {
                                Err(JobError::domain("preparation did not produce .ecproj"))
                            }
                        });
                    if let Err(err) = preparation {
                        let detail = err.to_string();
                        run.status = JobStatusVO::Failed;
                        run.progress = Some(JobProgressVO::new(run.job_id, "failed", 0, &detail));
                        run.error = Some(JobErrorDetailVO::new(&detail));
                        self.publish_prepared_run(&run)?;
                        self.emit(JobEvent::Failed(JobFailed::new(run.job_id, detail.clone())));
                        return Err(JobError::domain(format!(
                            "job {} preparation failed: {detail}",
                            run.job_id
                        )));
                    }
                }
                if self.prepare.is_some() {
                    self.publish_prepared_run(&run)?;
                } else {
                    persistence::save_job_record(Some(run.clone()))?;
                }
                self.emit(JobEvent::Created(JobCreated::new(run.job_id, run.status)));
                Ok(JobResponseVO::RunCreated(run))
            }
            JobOperationVO::Render => {
                let job_id: JobId = request.job_id.ok_or_else(|| {
                    JobError::domain("render operation requires a job_id".to_owned())
                })?;
                // Auto-prepare the per-job scene when missing (ARCH-S2-001).
                if let Some(prepare) = &self.prepare
                    && self
                        .registry
                        .get(&job_id)
                        .is_some_and(|run| run.status == JobStatusVO::Queued)
                {
                    self.ensure_job_scene(prepare.as_ref(), &job_id, request.transport)?;
                }
                let result = self.renderer.render_job(
                    self.registry.as_ref(),
                    job_id,
                    request.render_format.as_deref(),
                    request.frame,
                );
                match result {
                    Ok(run) => {
                        let duration = run.duration_s.map(|d| d.0).unwrap_or(0.0);
                        self.emit(JobEvent::Completed(JobCompleted::new(job_id, duration)));
                        Ok(JobResponseVO::Rendered(run))
                    }
                    Err(err) => {
                        self.emit(JobEvent::Failed(JobFailed::new(job_id, err.to_string())));
                        Err(err)
                    }
                }
            }
            JobOperationVO::List => {
                let items = self.lister.list_jobs(self.registry.as_ref())?;
                Ok(JobResponseVO::JobList(items))
            }
            JobOperationVO::Status => {
                let job_id: JobId = request.job_id.ok_or_else(|| {
                    JobError::domain("status operation requires a job_id".to_owned())
                })?;
                let progress = self.statuser.status(self.registry.as_ref(), job_id)?;
                Ok(JobResponseVO::JobStatus(progress))
            }
            JobOperationVO::Cancel => {
                let job_id: JobId = request.job_id.ok_or_else(|| {
                    JobError::domain("cancel operation requires a job_id".to_owned())
                })?;
                let _control = persistence::lock_job_control()?;
                self.registry.refresh()?;
                let previous = self
                    .registry
                    .get(&job_id)
                    .map(|run| run.status)
                    .unwrap_or(JobStatusVO::Queued);
                let item = self.canceller.cancel_job(self.registry.as_ref(), job_id)?;
                persistence::save_job_record(self.registry.get(&job_id))?;
                self.emit(JobEvent::Cancelled(JobCancelled::new(job_id, previous)));
                Ok(JobResponseVO::Cancelled(item))
            }
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl JobOrchestrator {
    /// Construct the orchestrator from its capability seams.
    #[must_use]
    pub fn new(
        runner: Arc<dyn IJobRunProtocol>,
        lister: Arc<dyn IJobListProtocol>,
        statuser: Arc<dyn IJobStatusProtocol>,
        canceller: Arc<dyn IJobCancelProtocol>,
        renderer: Arc<dyn IJobRenderProtocol>,
        registry: Arc<dyn IJobRegistryProtocol>,
        config: JobConfigVO,
    ) -> Self {
        Self {
            runner,
            lister,
            statuser,
            canceller,
            renderer,
            registry,
            config,
            prepare: None,
            event_sink: None,
        }
    }

    /// Inject the prepare/validate seam (production container).
    #[must_use]
    pub fn with_prepare(mut self, prepare: Arc<dyn IJobPrepareProtocol>) -> Self {
        self.prepare = Some(prepare);
        self
    }

    /// Inject the domain-event sink (production logs; tests record).
    #[must_use]
    pub fn with_event_sink(mut self, sink: JobEventSink) -> Self {
        self.event_sink = Some(sink);
        self
    }

    /// Emit one domain event when a sink is wired.
    fn emit(&self, event: JobEvent) {
        if let Some(sink) = &self.event_sink {
            sink(event);
        }
    }

    /// Publish only after preparation, and never overwrite a concurrent cancellation.
    fn publish_prepared_run(&self, run: &crate::taxonomy_job_vo::JobRunVO) -> Result<(), JobError> {
        let _control = persistence::lock_job_control()?;
        persistence::save_job_record(Some(run.clone()))?;
        // Persistent registries reload the published record, including any
        // cancellation made by another process. In-memory test registries do
        // not reload; insert only when the record is absent.
        self.registry.refresh()?;
        if self.registry.get(&run.job_id).is_none() {
            self.registry.insert(run.clone());
        }
        Ok(())
    }

    /// Ensure the per-job `.ecproj` exists, auto-preparing the scene into the
    /// job's isolated scene directory when missing (BE-S3-003).
    fn ensure_job_scene(
        &self,
        prepare: &dyn IJobPrepareProtocol,
        job_id: &JobId,
        transport: Option<
            psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig,
        >,
    ) -> Result<PathBuf, JobError> {
        let run = self
            .registry
            .get(job_id)
            .ok_or_else(|| JobError::not_found(job_id.to_string()))?;
        let input_path = PathBuf::from(&run.input_path.0);
        let output_path = PathBuf::from(&run.output_path.0);
        let work_dir = output_path
            .parent()
            .filter(|parent| !parent.as_os_str().is_empty())
            .or_else(|| {
                input_path
                    .parent()
                    .filter(|parent| !parent.as_os_str().is_empty())
            })
            .map(Path::to_path_buf)
            .unwrap_or_else(|| PathBuf::from("."));
        let ecproj_path = job_ecproj_path(&work_dir, job_id);
        if !ecproj_path.is_file() {
            let scene_dir = job_scene_dir(&work_dir, job_id);
            prepare.prepare_scene(&input_path, &scene_dir, transport)?;
        }
        Ok(ecproj_path)
    }
}
