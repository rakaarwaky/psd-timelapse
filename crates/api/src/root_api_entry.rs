//! Local Axum entrypoint for the PSD Timelapse API surface (`psd-api` binary).
//!
//! Resolves bind host/port with loopback enforcement unless `PSD_TIMELAPSE_HOSTED=1`,
//! binds process-level request correlation, wires `ApiContainer`, and serves HTTP/SSE
//! with graceful shutdown cancellation of any active render.

#![forbid(unsafe_code)]

use std::env;
use std::process::ExitCode;
use std::sync::Arc;

use psd_api::root_api_container::ApiContainer;
use psd_api::taxonomy_api_utility_vo::{
    API_HOST_ENV_VAR, API_PORT_ENV_VAR, DEFAULT_API_HOST, DEFAULT_API_PORT, HOSTED_PROFILE_ENV_VAR,
    MAX_API_PORT, MIN_API_PORT, REQUEST_ID_ENV_VAR,
};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_logging_constant::LOGGER_NAME;
use psd_shared::utility_common_network::{hosted_profile_enabled, is_loopback_host};
use psd_shared::utility_common_request_context::scope_request_id;
use psd_system::capabilities_system_logging::CapabilitiesSystemLogging;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::contract_system_protocol::ISystemLoggingProtocol;
use psd_system::taxonomy_system_constant::CONFIG_ENV_VAR;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;

fn resolve_bind_host() -> Result<String, ExitCode> {
    let host = env::var(API_HOST_ENV_VAR)
        .unwrap_or_else(|_| DEFAULT_API_HOST.to_owned())
        .trim()
        .to_owned();
    if is_loopback_host(&host) {
        return Ok(host);
    }
    if !hosted_profile_enabled() {
        eprintln!(
            "Error: refusing to bind {:?} without authentication. \
             {} must be a loopback address \
             (127.0.0.1, localhost, ::1) unless {}=1.",
            host, API_HOST_ENV_VAR, HOSTED_PROFILE_ENV_VAR,
        );
        return Err(ExitCode::from(2));
    }
    tracing::warn!(
        target: LOGGER_NAME,
        "hosted-profile: binding API on non-loopback {}",
        host
    );
    eprintln!(
        "WARNING: Binding API to {host} (non-loopback): every host that can \
         reach this port may start, cancel, and download renders."
    );
    Ok(host)
}

fn resolve_bind_port() -> Result<u16, ExitCode> {
    let raw = env::var(API_PORT_ENV_VAR).unwrap_or_else(|_| DEFAULT_API_PORT.to_string());
    let Ok(port) = raw.trim().parse::<u16>() else {
        eprintln!(
            "Error: {} must be {}-{}, got: {:?}",
            API_PORT_ENV_VAR, MIN_API_PORT, MAX_API_PORT, raw
        );
        return Err(ExitCode::from(2));
    };
    if port < MIN_API_PORT {
        eprintln!(
            "Error: {} must be {}-{}, got: {:?}",
            API_PORT_ENV_VAR, MIN_API_PORT, MAX_API_PORT, raw
        );
        return Err(ExitCode::from(2));
    }
    Ok(port)
}

async fn shutdown_signal(orchestrator: Arc<dyn ISystemAggregate>) {
    let ctrl_c = async {
        let _ = tokio::signal::ctrl_c().await;
    };

    #[cfg(unix)]
    let terminate = async {
        if let Ok(mut sigterm) =
            tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())
        {
            sigterm.recv().await;
        } else {
            std::future::pending::<()>().await;
        }
    };

    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();

    tokio::select! {
        () = ctrl_c => {},
        () = terminate => {},
    }

    if let Err(err) = orchestrator.execute(SystemRequestVO::cancel_render(None)) {
        tracing::error!(target: LOGGER_NAME, "cancel-on-shutdown-failed: {}", err);
    }
}

#[tokio::main]
async fn main() -> ExitCode {
    let app_logger = CapabilitiesSystemLogging::default();
    app_logger.info("psd-api starting");

    let host = match resolve_bind_host() {
        Ok(h) => h,
        Err(code) => return code,
    };
    let port = match resolve_bind_port() {
        Ok(p) => p,
        Err(code) => return code,
    };

    let request_id = env::var(REQUEST_ID_ENV_VAR).unwrap_or_default();
    let _request_guard = scope_request_id(&request_id);

    let config_path = env::var(CONFIG_ENV_VAR).ok().map(FilePath::new);
    let container = ApiContainer::new(config_path);
    let orchestrator = container.system().aggregate();
    let router = container.router();

    let listener = match tokio::net::TcpListener::bind((host.as_str(), port)).await {
        Ok(l) => l,
        Err(err) => {
            eprintln!("Error: failed to bind {host}:{port}: {err}");
            return ExitCode::from(1);
        }
    };

    tracing::info!(target: LOGGER_NAME, "psd-api listening on {}:{}", host, port);
    if let Err(err) = axum::serve(listener, router)
        .with_graceful_shutdown(shutdown_signal(orchestrator))
        .await
    {
        eprintln!("Error: server exited with error: {err}");
        return ExitCode::from(1);
    }

    ExitCode::SUCCESS
}
