//! Local Axum entrypoint for the PSD Timelapse API surface (`psd-api` binary).
//!
//! Parses lightweight CLI flags (`--host`, `--port`, `--config`, `--help`,
//! `--version`), resolves bind host/port with loopback enforcement unless
//! `PSD_TIMELAPSE_HOSTED=1`, wires `ApiContainer`, and serves HTTP/SSE with
//! graceful shutdown cancellation of any active render.
//!
//! Port range rule (diverges from the Python reference, which parses only):
//! `psd-api` accepts ports `MIN_API_PORT`–`MAX_API_PORT` (1–65535) and exits 2
//! otherwise, so a typo like `PSD_API_PORT=0` or `99999` fails fast instead of
//! binding an unexpected port.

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

/// CLI arguments resolved for `psd-api`.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
struct CliArgs {
    host: Option<String>,
    port: Option<u16>,
    config: Option<String>,
}

/// Parse `psd-api` CLI arguments.
///
/// # Errors
///
/// Exits with `ExitCode::from(2)` on unknown flags or an unparseable `--port`;
/// prints a summary of flags and env vars on `--help`/`-h`.
fn parse_cli_args() -> Result<CliArgs, ExitCode> {
    let args: Vec<String> = env::args().skip(1).collect();
    let mut cli = CliArgs::default();

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "-h" | "--help" => {
                eprintln!(
                    "Usage: psd-api [FLAGS]\n\n\
                     Flags:\n\
                     \x20 --host <ADDR>    bind address (env {host_env}; default {default_host})\n\
                     \x20 --port <PORT>    bind port, range {min}-{max} (env {port_env}; default {default_port})\n\
                     \x20 --config <PATH>  System config path (env {config_env})\n\
                     \x20 -h, --help       show this help\n\
                     \x20 -V, --version    print version\n\n\
                     Environment:\n\
                     \x20 {host_env}      bind address; loopback unless {hosted_env}=1\n\
                     \x20 {port_env}      bind port, range {min}-{max}\n\
                     \x20 {hosted_env}    enable hosted (non-loopback) profile\n\
                     \x20 {cors_env}      extra comma-separated CORS origins\n\
                     \x20 {req_env}       process-level request correlation id\n\
                     \x20 {auth_token_env} / {auth_csrf_env} / {auth_user_env} / {auth_pass_env}  opt-in auth\n",
                    host_env = API_HOST_ENV_VAR,
                    default_host = DEFAULT_API_HOST,
                    min = MIN_API_PORT,
                    max = MAX_API_PORT,
                    port_env = API_PORT_ENV_VAR,
                    default_port = DEFAULT_API_PORT,
                    config_env = CONFIG_ENV_VAR,
                    hosted_env = HOSTED_PROFILE_ENV_VAR,
                    cors_env = psd_api::taxonomy_api_utility_vo::API_CORS_ORIGINS_ENV_VAR,
                    req_env = REQUEST_ID_ENV_VAR,
                    auth_token_env = psd_api::taxonomy_api_auth_vo::AUTH_TOKEN_ENV_VAR,
                    auth_csrf_env = psd_api::taxonomy_api_auth_vo::CSRF_TOKEN_ENV_VAR,
                    auth_user_env = psd_api::taxonomy_api_auth_vo::AUTH_USERNAME_ENV_VAR,
                    auth_pass_env = psd_api::taxonomy_api_auth_vo::AUTH_PASSWORD_HASH_ENV_VAR,
                );
                return Err(ExitCode::SUCCESS);
            }
            "-V" | "--version" => {
                println!("psd-api {}", env!("CARGO_PKG_VERSION"));
                return Err(ExitCode::SUCCESS);
            }
            "--host" => {
                let Some(value) = args.get(i + 1) else {
                    eprintln!("Error: --host requires a value");
                    return Err(ExitCode::from(2));
                };
                cli.host = Some(value.clone());
                i += 1;
            }
            "--port" => {
                let Some(value) = args.get(i + 1) else {
                    eprintln!("Error: --port requires a value");
                    return Err(ExitCode::from(2));
                };
                let Ok(port) = value.trim().parse::<u16>() else {
                    eprintln!(
                        "Error: --port must be a number in {MIN_API_PORT}-{MAX_API_PORT}, got: {value:?}"
                    );
                    return Err(ExitCode::from(2));
                };
                cli.port = Some(port);
                i += 1;
            }
            "--config" => {
                let Some(value) = args.get(i + 1) else {
                    eprintln!("Error: --config requires a value");
                    return Err(ExitCode::from(2));
                };
                cli.config = Some(value.clone());
                i += 1;
            }
            other => {
                eprintln!(
                    "Error: unknown flag {other:?}. Use --help for accepted flags \
                     ({API_HOST_ENV_VAR}/{API_PORT_ENV_VAR}/{CONFIG_ENV_VAR} env vars also work)."
                );
                return Err(ExitCode::from(2));
            }
        }
        i += 1;
    }
    Ok(cli)
}

fn resolve_bind_host(cli: &CliArgs) -> Result<String, ExitCode> {
    let host = match &cli.host {
        Some(h) => h.trim().to_owned(),
        None => env::var(API_HOST_ENV_VAR)
            .unwrap_or_else(|_| DEFAULT_API_HOST.to_owned())
            .trim()
            .to_owned(),
    };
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

fn resolve_bind_port(cli: &CliArgs) -> Result<u16, ExitCode> {
    let raw = match &cli.port {
        Some(port) => port.to_string(),
        None => env::var(API_PORT_ENV_VAR).unwrap_or_else(|_| DEFAULT_API_PORT.to_string()),
    };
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

    // `None` cancels the active run (if any); SystemOrchestrator returns false
    // when no run is active, which is not an error for shutdown.
    if let Err(err) = orchestrator.execute(SystemRequestVO::cancel_render(None)) {
        tracing::error!(target: LOGGER_NAME, "cancel-on-shutdown-failed: {}", err);
    }
}

fn install_tracing_subscriber() {
    // No tracing-subscriber crate: the workspace logs through
    // `CapabilitiesSystemLogging` (rotating file) and plain `eprintln!` for
    // terminal feedback, so `tracing::*` macros run without a formatting
    // backend. The `eprintln!` below gives the "listening on" line Raka asked
    // for; `CapabilitiesSystemLogging::info` writes the file banner.
    let app_logger = CapabilitiesSystemLogging::default();
    app_logger.info("psd-api starting");
}

#[tokio::main]
async fn main() -> ExitCode {
    let cli = match parse_cli_args() {
        Ok(cli) => cli,
        Err(code) => return code,
    };

    install_tracing_subscriber();

    let host = match resolve_bind_host(&cli) {
        Ok(h) => h,
        Err(code) => return code,
    };
    let port = match resolve_bind_port(&cli) {
        Ok(p) => p,
        Err(code) => return code,
    };

    let request_id = env::var(REQUEST_ID_ENV_VAR).unwrap_or_default();
    let _request_guard = scope_request_id(&request_id);

    let config_path = cli
        .config
        .clone()
        .map(|path| path.trim().to_owned())
        .filter(|path| !path.is_empty())
        .or_else(|| {
            env::var(CONFIG_ENV_VAR)
                .ok()
                .filter(|path| !path.is_empty())
        })
        .map(FilePath::new);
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

    eprintln!("psd-api listening on http://{host}:{port}");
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
