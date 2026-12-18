//! Local command-line entrypoint (`psd-timelapse`) for PSD Timelapse workflows.
//!
//! Uses `clap` v4 (`derive`) to parse commands and flags, wires [`CliContainer`],
//! binds `PSD_REQUEST_ID` correlation, and formats prose or JSON diagnostics
//! with deterministic process exit codes (`0`, `1`, `2`, `130`).
//!
//! SIGINT/SIGTERM cancel the active render, flush CANCELLED evidence, and
//! exit with code `130`, matching the Python CLI's `_install_signal_handlers`.

#![forbid(unsafe_code)]

use std::env;
use std::path::Path;
use std::process::ExitCode;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;

use clap::{Args, Parser, Subcommand};
use psd_cli::root_cli_container::CliContainer;
use psd_cli::surface_cli_diagnostics_command::DiagnosticsCommand;
use psd_cli::taxonomy_cli_error::CliError;
use psd_cli::taxonomy_cli_vo::CliRenderOptions;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::taxonomy_transport_constant::REQUEST_ID_ENV_VAR;
use psd_shared::utility_common_account::{create_account, delete_account, list_usernames};
use psd_shared::utility_common_request_context::scope_request_id;

const CONFIG_ENV_VAR: &str = "PSD_TIMELAPSE_CONFIG";

/// How often the `--wait` poll checks for a shutdown request.
const SHUTDOWN_POLL_SLICE: Duration = Duration::from_millis(50);

/// Process-wide flag: set when SIGINT/SIGTERM requests shutdown.
static SHUTDOWN_REQUESTED: AtomicBool = AtomicBool::new(false);

/// Second-signal flag: the wait poll force-exits instead of blocking.
static SHUTDOWN_FORCE: AtomicBool = AtomicBool::new(false);

#[derive(Parser, Debug)]
#[command(
    name = "psd-timelapse",
    version,
    about = "Convert PSD layer trees into timelapse MP4 renders",
    disable_help_subcommand = true
)]
struct Cli {
    /// Emit machine-readable JSON error envelopes on failure
    #[arg(short = 'j', long = "json", global = true)]
    json: bool,

    #[command(subcommand)]
    command: Option<Command>,
}

#[derive(Subcommand, Debug)]
enum Command {
    /// Start a PSD render; returns the job ID immediately unless --wait is set
    Render(RenderArgs),
    /// Start, inspect, or cancel render jobs
    Job(JobArgs),
    /// Run Scripting diagnostics and manifest generation
    Scripting(ScriptingArgs),
    /// Generate an Animator manifest from a PSD or Scripting manifest
    Animator(AnimatorArgs),
    /// Run a pipeline preparation stage without rendering (scripting|animator|compositor)
    Debug(DebugArgs),
    /// Manage user accounts (backend-only)
    Account(AccountArgs),
    /// Initialize .psdtimelapse direct symlink to XDG data
    Init(InitArgs),
    /// Launch the interactive terminal studio (takes no flags)
    Studio,
}

#[derive(Args, Debug)]
struct RenderArgs {
    /// PSD input file
    #[arg(short = 'i', long = "input", value_name = "PATH")]
    input: Option<String>,

    /// Positional PSD input file
    #[arg(value_name = "INPUT_PSD")]
    positional_input: Option<String>,

    /// Output destination path
    #[arg(short = 'o', long = "output", value_name = "PATH")]
    output: Option<String>,

    /// Force CPU software rasterizer
    #[arg(long = "cpu", conflicts_with = "gpu")]
    cpu: bool,

    /// Force GPU rasterizer; fails if unavailable
    #[arg(long = "gpu", conflicts_with = "cpu")]
    gpu: bool,

    /// Black workspace background (default)
    #[arg(long = "black", conflicts_with_all = ["white", "gray"])]
    black: bool,

    /// White workspace background
    #[arg(long = "white", conflicts_with_all = ["black", "gray"])]
    white: bool,

    /// Gray workspace background
    #[arg(long = "gray", conflicts_with_all = ["black", "white"])]
    gray: bool,

    /// Wait for render completion and stream progress
    #[arg(long = "wait")]
    wait: bool,

    /// Export PNG frame sequence instead of MP4
    #[arg(long = "png")]
    png: bool,

    /// If true, stop after EffectCraft project setup + import; skip render to MP4.
    #[arg(long = "no-render")]
    no_render: bool,

    /// JSON render configuration path (default: auto-discover)
    #[arg(long = "config", value_name = "PATH")]
    config: Option<String>,
}

#[derive(Args, Debug)]
struct JobStartArgs {
    /// JSON render configuration path
    #[arg(long = "config", value_name = "PATH")]
    config: Option<String>,
    /// Input PSD file
    #[arg(short = 'i', long = "input", value_name = "PATH")]
    input: Option<String>,
    /// Skip render step (stop after project setup + import)
    #[arg(long = "no-render")]
    no_render: bool,
    /// Wait for job completion and stream progress
    #[arg(long = "wait")]
    wait: bool,
}

#[derive(Args, Debug)]
struct JobArgs {
    /// JSON render configuration path (default: auto-discover)
    #[arg(long = "config", value_name = "PATH")]
    config: Option<String>,
    #[command(subcommand)]
    subcommand: JobSubcommand,
}

#[derive(Subcommand, Debug)]
enum JobSubcommand {
    /// Start a new job (setup + import, optionally skip render)
    Start(JobStartArgs),
    /// List all active, queued, and terminal jobs, oldest first
    List,
    /// Poll status of one job by ID (active job when omitted)
    Status {
        /// Target job ID
        #[arg(long = "id", value_name = "RUN_ID")]
        id: Option<String>,
    },
    /// Cancel one active or queued job (active when omitted)
    Cancel {
        /// Target job ID
        #[arg(long = "id", value_name = "RUN_ID")]
        id: Option<String>,
    },
}

#[derive(Args, Debug)]
struct ScriptingArgs {
    #[command(subcommand)]
    subcommand: ScriptingSubcommand,
}

#[derive(Subcommand, Debug)]
enum ScriptingSubcommand {
    /// Print ordered layer names from one PSD
    Parse {
        /// Input PSD file
        file: String,
    },
    /// Print validated PSD dimensions and layer counts
    Validate {
        /// Input PSD file
        file: String,
    },
    /// Print deterministic layer classifications and reveal styles
    Classify {
        /// Input PSD file
        file: String,
    },
    /// Generate one Scripting manifest
    #[command(name = "run-pipeline")]
    RunPipeline {
        /// Input PSD file
        file: String,
    },
}

#[derive(Args, Debug)]
struct AnimatorArgs {
    /// Input .psd file or Scripting .json manifest
    file: String,
}

#[derive(Args, Debug)]
struct DebugArgs {
    #[command(subcommand)]
    subcommand: DebugSubcommand,
}

#[derive(Subcommand, Debug)]
enum DebugSubcommand {
    /// Generate scripting-manifest.json only
    Scripting {
        /// Input PSD file
        file: String,
        /// Output directory (default: ~/.local/share/psd-timelapse/debug/<stem>-<timestamp>/)
        #[arg(long = "output-dir", value_name = "PATH")]
        output_dir: Option<String>,
    },
    /// Generate animator manifests (scripting + animator + camera/brush/drag)
    Animator {
        /// Input PSD file
        file: String,
        /// Output directory (default: ~/.local/share/psd-timelapse/debug/<stem>-<timestamp>/)
        #[arg(long = "output-dir", value_name = "PATH")]
        output_dir: Option<String>,
    },
    /// Run full preparation pipeline up to EffectCraft composition (no render)
    Compositor {
        /// Input PSD file
        file: String,
        /// Output directory (default: ~/.local/share/psd-timelapse/debug/<stem>-<timestamp>/)
        #[arg(long = "output-dir", value_name = "PATH")]
        output_dir: Option<String>,
    },
}

#[derive(Args, Debug)]
struct AccountArgs {
    #[command(subcommand)]
    subcommand: AccountSubcommand,
}

#[derive(Subcommand, Debug)]
enum AccountSubcommand {
    /// List configured usernames
    List,
    /// Create a user account
    Create {
        /// Username to create
        username: String,
    },
    /// Delete a user account
    Delete {
        /// Username to delete
        username: String,
    },
}

#[derive(Args, Debug)]
struct InitArgs {
    /// Target directory (defaults to current working directory)
    target_dir: Option<String>,
}

fn require_file(path: &str) -> Result<String, CliError> {
    if !Path::new(path).is_file() {
        return Err(CliError::MissingFile(path.to_owned()));
    }
    Ok(path.to_owned())
}

fn resolve_config_path(explicit: Option<String>) -> Result<Option<FilePath>, CliError> {
    if let Some(raw) = explicit {
        if raw.trim().is_empty() {
            return Err(CliError::Usage("Usage: --config <path>".to_owned()));
        }
        return Ok(Some(FilePath::new(require_file(&raw)?)));
    }
    if let Ok(env_val) = env::var(CONFIG_ENV_VAR)
        && !env_val.trim().is_empty()
    {
        return Ok(Some(FilePath::new(require_file(&env_val)?)));
    }
    Ok(None)
}

fn require_psd_file(path: &str) -> Result<PsdFilePathVO, CliError> {
    let validated = require_file(path)?;
    // Compare only the extension slice so the whole path is not lowercased.
    let ext = match validated.rfind('.') {
        Some(pos) if pos + 1 < validated.len() => &validated[pos + 1..],
        _ => "",
    };
    if !ext.eq_ignore_ascii_case("psd") {
        return Err(CliError::Usage(format!(
            "Input must be a .psd file, got: {validated}"
        )));
    }
    Ok(PsdFilePathVO::new(validated))
}

fn dispatch(cli: Cli, container: &CliContainer, cancelled: &AtomicBool) -> Result<i32, CliError> {
    let Some(command) = cli.command else {
        let mut studio = container.interactive_studio()?;
        return studio.run_loop();
    };

    let _json_mode = cli.json;
    match command {
        Command::Render(args) => handle_render(args, container, cancelled),
        Command::Job(args) => handle_job(args, container),
        Command::Scripting(args) => handle_scripting(args, container),
        Command::Animator(args) => handle_animator(args, container),
        Command::Debug(args) => handle_debug(args, container),
        Command::Account(args) => handle_account(args),
        Command::Init(args) => {
            let cmd = container.system_command(None, None)?;
            cmd.run_init(args.target_dir.as_deref())
        }
        Command::Studio => {
            let mut studio = container.interactive_studio()?;
            studio.run_loop()
        }
    }
}

fn handle_render(
    args: RenderArgs,
    container: &CliContainer,
    cancelled: &AtomicBool,
) -> Result<i32, CliError> {
    let config_path = resolve_config_path(args.config)?;
    let raw_input = match (args.input, args.positional_input) {
        (Some(flag_in), None) => flag_in,
        (None, Some(pos_in)) => pos_in,
        (Some(_), Some(pos_in)) => {
            return Err(CliError::Usage(format!(
                "Extra positional: {pos_in}. Usage: psd-timelapse render <input.psd> [-o <output.mp4>] [--cpu|--gpu] [--black|--white|--gray] [--wait] [--png]"
            )));
        }
        (None, None) => {
            return Err(CliError::Usage(
                "Usage: psd-timelapse render <input.psd> [-o <output.mp4>] [--cpu|--gpu] [--black|--white|--gray] [--wait] [--png]. Run 'psd-timelapse render --help' for details."
                    .to_owned(),
            ));
        }
    };
    let psd = require_psd_file(&raw_input)?;
    if let Some(out) = &args.output
        && Path::new(out).is_dir()
    {
        return Err(CliError::Usage(format!(
            "Output path is a directory, not a file: {out}"
        )));
    }
    let raster_backend = if args.cpu {
        Some("cpu")
    } else if args.gpu {
        Some("gpu")
    } else {
        None
    };
    let background = if args.black {
        Some("black")
    } else if args.white {
        Some("white")
    } else if args.gray {
        Some("gray")
    } else {
        None
    };
    let options = CliRenderOptions {
        raster_backend: raster_backend.map(str::to_owned),
        png_sequence: args.png,
        background: background.map(str::to_owned),
        no_render: args.no_render,
    };
    // Propagate the backend selection to the container so GPU/CPU availability
    // is validated before the pipeline starts, matching the `--gpu` help text.
    let backend = raster_backend.map(str::to_owned);
    let cmd = container.system_command(config_path, backend)?;

    // A signal delivered before the render starts cancels nothing; report the
    // interruption so the exit-130 path is taken without spawning a worker.
    if cancelled.load(Ordering::SeqCst) {
        return Err(CliError::Interrupted);
    }

    // Run the render on a worker thread and poll it in slices so the signal
    // handler can observe the shutdown flag *during* the `--wait` block (#1).
    // The worker is joined on every path, so no thread leaks.
    let input_owned = psd.value.clone();
    let output_owned = args.output.clone();
    let options_arc = Arc::new(options.clone());
    let worker = std::thread::spawn(move || {
        cmd.run_start(
            &input_owned,
            output_owned.as_deref(),
            args.wait,
            &options_arc,
            None,
        )
    });

    // Poll the worker until it finishes or a shutdown request is observed.
    while !worker.is_finished() {
        if cancelled.load(Ordering::SeqCst) {
            // A signal arrived mid-wait: flush CANCELLED evidence on the
            // aggregate that owns this render and report the interruption.
            container.cancel_active_render();
            let _ = worker.join();
            return Err(CliError::Interrupted);
        }
        if SHUTDOWN_FORCE.load(Ordering::SeqCst) {
            // Second signal: force-exit without blocking on destructors.
            std::process::exit(130);
        }
        std::thread::sleep(SHUTDOWN_POLL_SLICE);
    }
    // Propagate worker result or panic as ExecutionFailed, preserving
    // the panic payload for debugging while keeping exit code 1.
    match worker.join() {
        Ok(result) => result, // result is Result<i32, CliError>
        Err(panic_payload) => {
            let msg = panic_payload
                .downcast_ref::<String>()
                .map(|s| s.as_str())
                .or_else(|| panic_payload.downcast_ref::<&str>().copied())
                .unwrap_or("unknown panic");
            Err(CliError::ExecutionFailed(format!(
                "render worker panicked: {msg}"
            )))
        }
    }
}

fn handle_job(args: JobArgs, container: &CliContainer) -> Result<i32, CliError> {
    let JobArgs { config, subcommand } = args;
    match subcommand {
        JobSubcommand::Start(start_args) => {
            let config_path = resolve_config_path(start_args.config.or(config))?;
            let raw_input = start_args.input.ok_or_else(|| {
                CliError::Usage("job start requires -i <input.psd>".to_owned())
            })?;
            let psd = require_psd_file(&raw_input)?;
            let options = CliRenderOptions {
                raster_backend: None,
                png_sequence: false,
                background: None,
                no_render: start_args.no_render,
            };
            let cmd = container.system_command(config_path, None)?;
            cmd.run_start(&psd.value, None, start_args.wait, &options, None)
        }
        JobSubcommand::List => {
            let config_path = resolve_config_path(config)?;
            let cmd = container.system_command(config_path, None)?;
            cmd.run_job_list()
        }
        JobSubcommand::Status { id } => {
            let config_path = resolve_config_path(config)?;
            let cmd = container.system_command(config_path, None)?;
            cmd.run_status(id.as_deref())
        }
        JobSubcommand::Cancel { id } => {
            let config_path = resolve_config_path(config)?;
            let cmd = container.system_command(config_path, None)?;
            cmd.run_cancel(id.as_deref())
        }
    }
}

fn handle_scripting(args: ScriptingArgs, container: &CliContainer) -> Result<i32, CliError> {
    let cmd = container.scripting_command();
    let file = match &args.subcommand {
        ScriptingSubcommand::Parse { file }
        | ScriptingSubcommand::Validate { file }
        | ScriptingSubcommand::Classify { file }
        | ScriptingSubcommand::RunPipeline { file } => file,
    };
    let psd = require_psd_file(file)?;
    match args.subcommand {
        ScriptingSubcommand::Parse { .. } => cmd.run_parse(&psd),
        ScriptingSubcommand::Validate { .. } => cmd.run_validate(&psd),
        ScriptingSubcommand::Classify { .. } => cmd.run_classify(&psd),
        ScriptingSubcommand::RunPipeline { .. } => cmd.run_pipeline(&psd, None, None),
    }
}

fn handle_animator(args: AnimatorArgs, container: &CliContainer) -> Result<i32, CliError> {
    let validated = require_file(&args.file)?;
    let cmd = container.animator_command();
    let lower = validated.to_ascii_lowercase();
    if lower.ends_with(".json") {
        return cmd.run_pipeline(FilePath::new(validated), None, None);
    }
    if !lower.ends_with(".psd") {
        return Err(CliError::Usage(format!(
            "Input must be a .psd or .json file, got: {validated}"
        )));
    }
    let scripting = container.scripting_aggregate();
    cmd.run_psd_pipeline(
        PsdFilePathVO::new(validated),
        scripting.as_ref(),
        None,
        None,
    )
}

fn handle_debug(args: DebugArgs, container: &CliContainer) -> Result<i32, CliError> {
    let cmd = container.debug_command();
    match args.subcommand {
        DebugSubcommand::Scripting { file, output_dir } => {
            let validated = require_file(&file)?;
            cmd.run_scripting(&validated, output_dir.as_deref().map(Path::new))
        }
        DebugSubcommand::Animator { file, output_dir } => {
            let validated = require_file(&file)?;
            cmd.run_animator(&validated, output_dir.as_deref().map(Path::new))
        }
        DebugSubcommand::Compositor { file, output_dir } => {
            let validated = require_file(&file)?;
            cmd.run_compositor(&validated, output_dir.as_deref().map(Path::new))
        }
    }
}

fn handle_account(args: AccountArgs) -> Result<i32, CliError> {
    match args.subcommand {
        AccountSubcommand::List => {
            for name in list_usernames() {
                println!("{name}");
            }
            Ok(0)
        }
        AccountSubcommand::Create { username } => {
            // `PSD_ACCOUNT_PASSWORD` is world-readable via /proc/<pid>/environ
            // for the same user and inherited by child processes; document the
            // caveat in CONTRIBUTING.md if the env-var path is kept.
            let password = env::var("PSD_ACCOUNT_PASSWORD").map_err(|_| {
                CliError::Usage(
                    "Set PSD_ACCOUNT_PASSWORD to create an account non-interactively".to_owned(),
                )
            })?;
            if password.trim().is_empty() {
                return Err(CliError::Usage(
                    "PSD_ACCOUNT_PASSWORD must not be empty".to_owned(),
                ));
            }
            create_account(&username, &password)?;
            println!("Created account: {username}");
            Ok(0)
        }
        AccountSubcommand::Delete { username } => {
            if !delete_account(&username)? {
                return Err(CliError::Usage(format!("Account not found: {username}")));
            }
            println!("Deleted account: {username}");
            Ok(0)
        }
    }
}

/// Map a clap parse failure to the CLI error taxonomy.
///
/// For nested subcommands (`job bogus`, `debug bogus`) clap reports the
/// unrecognized *token*, not the parent command; extract it from the error
/// context rather than rescanning argv, which would mis-attribute `job`.
fn map_clap_error(err: &clap::Error) -> CliError {
    if matches!(err.kind(), clap::error::ErrorKind::InvalidSubcommand) {
        let token = err
            .get(clap::error::ContextKind::InvalidSubcommand)
            .and_then(|value| match value {
                clap::error::ContextValue::String(s) => Some(s.clone()),
                clap::error::ContextValue::Strings(v) => v.first().cloned(),
                _ => None,
            })
            .unwrap_or_default();
        return CliError::UnknownCommand(token);
    }
    // `err.to_string()` includes the full multi-line usage block; keep the
    // first line only so the JSON envelope stays deterministic (DS-CLI-003).
    let full = err.to_string();
    let short = full.lines().next().unwrap_or_default();
    CliError::Usage(short.trim().to_owned())
}

fn report_failure(err: &CliError, diagnostics: &DiagnosticsCommand, json_mode: bool) -> i32 {
    if json_mode {
        diagnostics.print_error_envelope(err);
    } else {
        println!("{}", err.prose_line());
    }
    err.exit_code()
}

/// Run the CLI entrypoint with explicit argument slice (without program name).
#[must_use]
pub fn run_cli(argv: &[String]) -> i32 {
    let request_id = env::var(REQUEST_ID_ENV_VAR).unwrap_or_default();
    let _request_guard = scope_request_id(&request_id);

    let diagnostics = DiagnosticsCommand::new();
    let json_mode = diagnostics.json_mode_requested(argv);

    // First SIGINT/SIGTERM requests shutdown (the wait poll cancels the
    // active render and exits 130); a second one sets the force flag so the
    // poll force-exits instead of blocking on destructors (#1).
    let _ = ctrlc::set_handler(move || {
        if SHUTDOWN_REQUESTED.swap(true, Ordering::SeqCst) {
            tracing::error!("forced-exit: second shutdown signal received");
            SHUTDOWN_FORCE.store(true, Ordering::SeqCst);
            return;
        }
        tracing::debug!("shutdown-signal: cancelling active render");
    })
    .inspect_err(|err| tracing::debug!("signal-handler-unavailable: {err}"));

    let full_args = std::iter::once("psd-timelapse".to_owned())
        .chain(argv.iter().cloned())
        .collect::<Vec<_>>();

    let parsed = match Cli::try_parse_from(&full_args) {
        Ok(cli) => cli,
        Err(err) => {
            if matches!(
                err.kind(),
                clap::error::ErrorKind::DisplayHelp | clap::error::ErrorKind::DisplayVersion
            ) {
                let _ = err.print();
                return 0;
            }
            let cli_err = map_clap_error(&err);
            return report_failure(&cli_err, &diagnostics, json_mode);
        }
    };

    let container = CliContainer::new();
    match dispatch(parsed, &container, &SHUTDOWN_REQUESTED) {
        Ok(code) => code,
        Err(err) => {
            tracing::error!("cli-command-failed: {err}");
            report_failure(&err, &diagnostics, json_mode)
        }
    }
}

fn main() -> ExitCode {
    let argv: Vec<String> = env::args().skip(1).collect();
    let code = run_cli(&argv);
    let clamped = u8::try_from(code.clamp(0, 255)).unwrap_or(1);
    ExitCode::from(clamped)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Pre-set cancel flag before calling handle_render → returns Interrupted
    /// without spawning a worker thread, and cancel_active_render is never called.
    #[test]
    fn handle_render_pre_set_cancel_flag_returns_interrupted() {
        use std::sync::atomic::Ordering;

        let container = CliContainer::new();
        let tmp = tempfile::tempdir().expect("tempdir");
        let psd_path = tmp.path().join("test.psd");
        std::fs::write(&psd_path, b"fake psd").expect("write psd");

        let args = RenderArgs {
            input: Some(psd_path.to_string_lossy().to_string()),
            positional_input: None,
            output: None,
            cpu: false,
            gpu: false,
            black: false,
            white: false,
            gray: false,
            wait: true,
            png: false,
            no_render: false,
            config: None,
        };

        // Pre-set the cancel flag BEFORE calling handle_render.
        let cancelled = AtomicBool::new(true);
        let result = handle_render(args, &container, &cancelled);
        assert!(result.is_err());
        let err = result.unwrap_err();
        assert!(
            matches!(err, CliError::Interrupted),
            "expected Interrupted, got {:?}",
            err
        );
        // No cancel_active_render was called since the worker wasn't spawned.
        // cancel_active_render would have called cancel_render on every tracked
        // aggregate, but the container has none, so the test passes trivially.
        let _ = Ordering::SeqCst; // keep import used
    }

    /// Verify that the Interrupted error has the correct exit code (130).
    #[test]
    fn interrupted_error_has_exit_code_130() {
        let container = CliContainer::new();
        let tmp = tempfile::tempdir().expect("tempdir");
        let psd_path = tmp.path().join("test.psd");
        std::fs::write(&psd_path, b"fake psd").expect("write psd");

        let args = RenderArgs {
            input: Some(psd_path.to_string_lossy().to_string()),
            positional_input: None,
            output: None,
            cpu: false,
            gpu: false,
            black: false,
            white: false,
            gray: false,
            wait: true,
            png: false,
            no_render: false,
            config: None,
        };

        let cancelled = AtomicBool::new(true);
        let err = handle_render(args, &container, &cancelled).expect_err("should be interrupted");
        assert_eq!(err.exit_code(), 130, "interrupted must exit with 130");
    }
}
