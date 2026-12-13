//! Server-sent progress events for the local PSD Timelapse API surface.
//!
//! `GET /api/renders/{run_id}/events` opens one stream per run and carries
//! `state`, `progress`, and `terminal` events from the controller to the
//! dashboard, then closes the stream at the terminal event.

use std::convert::Infallible;
use std::sync::Arc;
use std::time::Duration;

use axum::extract::{Path as AxumPath, State};
use axum::http::HeaderValue;
use axum::response::sse::{Event, KeepAlive, Sse};
use axum::response::{IntoResponse, Response};
use futures_util::stream::Stream;

use psd_shared::taxonomy_common_vo::Uuid;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;
use psd_system::taxonomy_system_vo::{ProgressSnapshotVO, RunResultVO};

use crate::surface_api_response_view::{
    ApiTransportError, invalid_run_id, parse_run_id, progress_payload, run_not_found,
    run_result_payload, state_payload,
};

const POLL_INTERVAL: Duration = Duration::from_millis(150);
const RETRY_INTERVAL: Duration = Duration::from_millis(150);

/// Stream one run's progress to the dashboard over server-sent events.
#[derive(Clone)]
pub struct EventsController {
    orchestrator: Arc<dyn ISystemAggregate>,
}

impl EventsController {
    /// Construct an `EventsController` backed by `ISystemAggregate`.
    #[must_use]
    pub fn new(orchestrator: Arc<dyn ISystemAggregate>) -> Self {
        Self { orchestrator }
    }

    /// Validate `run_id` and return `true` if the controller tracks it.
    ///
    /// # Errors
    ///
    /// Returns `ApiTransportError` for malformed (400) or unknown (404) `run_id`.
    pub fn validate_run(&self, run_id: &str) -> Result<Uuid, ApiTransportError> {
        let identifier = parse_run_id(run_id).ok_or_else(|| invalid_run_id(run_id))?;
        if !self.is_known(identifier) {
            return Err(run_not_found(run_id));
        }
        Ok(identifier)
    }

    fn is_known(&self, run_id: Uuid) -> bool {
        if let Ok(result_resp) = self
            .orchestrator
            .execute(SystemRequestVO::get_run_result(Some(run_id)))
            && result_resp.result.is_some()
        {
            return true;
        }
        if let Ok(progress_resp) = self
            .orchestrator
            .execute(SystemRequestVO::get_progress(Some(run_id)))
            && let Some(snapshot) = progress_resp.progress
        {
            return snapshot.run_id == run_id;
        }
        false
    }

    fn snapshot(&self, run_id: Uuid) -> (Option<RunResultVO>, Option<ProgressSnapshotVO>) {
        let result = self
            .orchestrator
            .execute(SystemRequestVO::get_run_result(Some(run_id)))
            .ok()
            .and_then(|resp| resp.result);
        let snapshot = self
            .orchestrator
            .execute(SystemRequestVO::get_progress(Some(run_id)))
            .ok()
            .and_then(|resp| resp.progress)
            .filter(|snap| snap.run_id == run_id);
        (result, snapshot)
    }

    fn opening_state(
        run_id: Uuid,
        result: Option<&RunResultVO>,
        snapshot: Option<&ProgressSnapshotVO>,
    ) -> Option<serde_json::Value> {
        if let Some(res) = result
            && res.state.is_terminal()
        {
            return Some(state_payload(res.state, run_id, true));
        }
        snapshot.map(|snap| state_payload(snap.progress.stage, run_id, false))
    }

    /// Build the SSE event stream for an already-validated `run_id`.
    pub fn event_stream(
        self,
        run_id: Uuid,
    ) -> impl Stream<Item = Result<Event, Infallible>> + Send + 'static {
        async_stream::stream! {
            yield Ok(Event::default().retry(RETRY_INTERVAL));

            let mut seq: u64 = 0;
            let (result, snapshot) = self.snapshot(run_id);
            if let Some(opening) = Self::opening_state(run_id, result.as_ref(), snapshot.as_ref())
                && let Ok(data) = serde_json::to_string(&opening)
            {
                yield Ok(Event::default().id(seq.to_string()).event("state").data(data));
                seq += 1;
            }

            let mut last_progress: Option<String> = None;
            loop {
                let (result, snapshot) = self.snapshot(run_id);
                if let Some(res) = result
                    && res.state.is_terminal()
                {
                    let payload = run_result_payload(&res);
                    if let Ok(data) = serde_json::to_string(&payload) {
                        yield Ok(Event::default().id(seq.to_string()).event("terminal").data(data));
                    }
                    break;
                }
                if let Some(snap) = snapshot {
                    let payload = progress_payload(&snap);
                    if let Ok(data) = serde_json::to_string(&payload)
                        && last_progress.as_deref() != Some(data.as_str())
                    {
                        last_progress = Some(data.clone());
                        yield Ok(Event::default().id(seq.to_string()).event("progress").data(data));
                        seq += 1;
                    }
                }
                tokio::time::sleep(POLL_INTERVAL).await;
            }
        }
    }
}

/// Axum handler for `GET /api/renders/{run_id}/events`.
///
/// # Errors
///
/// Returns `ApiTransportError` (400 or 404) before streaming when `run_id` is
/// malformed or unknown.
#[utoipa::path(
    get,
    path = "/api/renders/{run_id}/events",
    params(("run_id" = String, Path, description = "Run UUID")),
    responses(
        (status = 200, description = "Server-sent progress events for one run", content_type = "text/event-stream"),
        (status = 400, description = "Malformed run id", body = crate::surface_api_schema_view::ErrorResponse),
        (status = 404, description = "Unknown run", body = crate::surface_api_schema_view::ErrorResponse)
    )
)]
pub async fn events_handler(
    State(controller): State<EventsController>,
    AxumPath(run_id): AxumPath<String>,
) -> Result<Response, ApiTransportError> {
    let identifier = controller.validate_run(&run_id)?;
    let stream = controller.event_stream(identifier);
    let sse = Sse::new(stream).keep_alive(KeepAlive::default());
    let mut response = sse.into_response();
    let headers = response.headers_mut();
    headers.insert(
        axum::http::header::CACHE_CONTROL,
        HeaderValue::from_static("no-cache"),
    );
    headers.insert(
        axum::http::header::HeaderName::from_static("x-accel-buffering"),
        HeaderValue::from_static("no"),
    );
    Ok(response)
}
