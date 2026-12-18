//! Single polled run view for the local PSD Timelapse API surface.
//!
//! `GET /api/renders/{run_id}/view` answers where a run is, how far it got, and
//! what it produced, so a dashboard ticks once per poll instead of reconciling
//! the progress and result endpoints itself. Reads through `ISystemAggregate`
//! only.

use std::sync::Arc;

use axum::Json;
use axum::extract::{Path as AxumPath, State};

use psd_shared::taxonomy_common_vo::Uuid;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::SystemDomainError;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;
use psd_system::taxonomy_system_vo::{ProgressSnapshotVO, RunResultVO};

use crate::surface_api_response_view::{
    ApiTransportError, invalid_run_id, parse_run_id, run_error_detail, run_not_found,
    transport_error,
};
use crate::surface_api_schema_view::{ListRunsItemResponse, RunListResponse, RunViewResponse};

/// Expose one combined view of a run's state, progress, and evidence.
#[derive(Clone)]
pub struct RunViewController {
    orchestrator: Arc<dyn ISystemAggregate>,
}

impl RunViewController {
    /// Construct a `RunViewController` backed by `ISystemAggregate`.
    #[must_use]
    pub fn new(orchestrator: Arc<dyn ISystemAggregate>) -> Self {
        Self { orchestrator }
    }

    /// Return the terminal runs recorded on disk, newest first.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` if the System aggregate fails.
    pub fn list_runs(&self) -> Result<RunListResponse, ApiTransportError> {
        let response = self
            .orchestrator
            .execute(SystemRequestVO::list_runs())
            .map_err(|err| transport_error(&err))?;
        let items = response
            .runs_list
            .unwrap_or_default()
            .into_iter()
            .map(|item| ListRunsItemResponse {
                run_id: item.run_id,
                state: item.state,
                input_path: item.input_path,
                duration_s: item.duration_s,
            })
            .collect();
        Ok(RunListResponse { items })
    }

    /// Return where the run is and what it produced so far.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` when `run_id` is invalid (400), unknown (404),
    /// or when the System aggregate fails with a genuine error.
    pub fn get_view(&self, run_id: &str) -> Result<RunViewResponse, ApiTransportError> {
        let identifier = parse_run_id(run_id).ok_or_else(|| invalid_run_id(run_id))?;
        let result_response = self
            .orchestrator
            .execute(SystemRequestVO::get_run_result(Some(identifier)))
            .map_err(|err| transport_error(&err))?;
        let result = result_response.result;
        let snapshot = self.snapshot_for(identifier)?;
        if result.is_none() && snapshot.is_none() {
            return Err(run_not_found(run_id));
        }
        run_view_payload(identifier, snapshot.as_ref(), result.as_ref())
    }

    fn snapshot_for(&self, run_id: Uuid) -> Result<Option<ProgressSnapshotVO>, ApiTransportError> {
        match self
            .orchestrator
            .execute(SystemRequestVO::get_progress(Some(run_id)))
        {
            Ok(resp) => match resp.progress {
                Some(snapshot) if snapshot.run_id == run_id => Ok(Some(snapshot)),
                _ => Ok(None),
            },
            Err(SystemDomainError::UnknownRun(_)) => Ok(None),
            Err(err) => Err(transport_error(&err)),
        }
    }
}

/// Serialize the five documented view fields from controller evidence.
///
/// # Errors
///
/// Returns `ApiTransportError` (404) if both `snapshot` and `result` are `None`.
pub fn run_view_payload(
    run_id: Uuid,
    snapshot: Option<&ProgressSnapshotVO>,
    result: Option<&RunResultVO>,
) -> Result<RunViewResponse, ApiTransportError> {
    let stage = if let Some(res) = result {
        res.state.as_str().to_owned()
    } else if let Some(snap) = snapshot {
        snap.progress.stage.as_str().to_owned()
    } else {
        return Err(run_not_found(&run_id.value.to_string()));
    };

    Ok(RunViewResponse {
        run_id: run_id.value.to_string(),
        stage,
        progress: progress_percent(snapshot, result),
        output_path: output_path(result),
        error: result.and_then(run_error_detail),
    })
}

fn progress_percent(snapshot: Option<&ProgressSnapshotVO>, result: Option<&RunResultVO>) -> f64 {
    if let Some(snap) = snapshot
        && result.is_none_or(|res| snap.run_id == res.run_id)
    {
        return snap.percent();
    }
    if let Some(res) = result {
        return if res.completed() { 100.0 } else { 0.0 };
    }
    0.0
}

fn output_path(result: Option<&RunResultVO>) -> Option<String> {
    let res = result?;
    if !res.completed() {
        return None;
    }
    res.video_path.as_ref().map(|path| path.value.clone())
}

/// Axum handler for `GET /api/renders`.
///
/// # Errors
///
/// Returns `ApiTransportError` if the System aggregate fails.
#[utoipa::path(
    get,
    path = "/api/renders",
    responses(
        (status = 200, description = "Terminal and active runs list", body = RunListResponse),
        (status = 500, description = "Unexpected controller failure", body = crate::surface_api_schema_view::ErrorResponse)
    )
)]
pub async fn list_runs_handler(
    State(controller): State<RunViewController>,
) -> Result<Json<RunListResponse>, ApiTransportError> {
    let response = controller.list_runs()?;
    Ok(Json(response))
}

/// Axum handler for `GET /api/renders/{run_id}/view`.
///
/// # Errors
///
/// Returns `ApiTransportError` when `run_id` is malformed or unknown.
#[utoipa::path(
    get,
    path = "/api/renders/{run_id}/view",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "Combined run state, progress, and evidence view", body = RunViewResponse),
        (status = 400, description = "Malformed run id", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 404, description = "Unknown run", body = crate::surface_api_schema_view::ErrorResponse)
    )
)]
pub async fn get_view_handler(
    State(controller): State<RunViewController>,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Json<RunViewResponse>, ApiTransportError> {
    let view = controller.get_view(&run_id)?;
    Ok(Json(view))
}
