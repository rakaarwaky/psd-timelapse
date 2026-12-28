//! `psd-cli` — Job command surface for the CLI.
//!
//! AES406 Smart surface: maps CLI args to `JobRequestVO`, delegates to
//! the job aggregate, renders results to stderr. No business logic.

use psd_job::{
    JobContainer, execute_request, taxonomy_job_request::JobRequestVO,
    taxonomy_job_response::JobResponseVO, taxonomy_job_vo::JobId,
};
use psd_shared::taxonomy_common_vo::{ErrorMessage, Uuid as SharedUuid};
use uuid::Uuid;

use crate::taxonomy_cli_error::CliError;

/// Run the `job` subcommand tree and render results to stderr.
///
/// Returns 0 on success, 1 on failure.
#[must_use]
pub fn run_job(args: &[String]) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    match parse_job_args(&as_str) {
        Ok(request) => {
            let container = JobContainer::new();
            let aggregate = container.orchestrator();
            match execute_request(aggregate.as_ref(), request) {
                Ok(response) => {
                    render_response(response);
                    0
                }
                Err(err) => {
                    eprintln!("job error: {err}");
                    1
                }
            }
        }
        Err(CliError::PrintUsage) => {
            let first = args.first().map(String::as_str);
            let usage = if matches!(first, Some("--help" | "-h" | "help")) {
                job_subcommand_summary()
            } else {
                verb_usage(first.unwrap_or(""))
            };
            eprintln!("{usage}");
            0
        }
        Err(err) => {
            eprintln!("usage error: {err}");
            1
        }
    }
}

/// Render a `JobResponseVO` to stdout (human-readable, no parsing).
///
/// Structured output goes to stdout (DS-CLI-002, DS-CLI-005); errors go to stderr.
fn render_response(response: JobResponseVO) {
    match response {
        JobResponseVO::RunCreated(run) => {
            println!(
                concat!(
                    "job {} queued\n",
                    "  input:  {}\n",
                    "  output: {}\n",
                    "  next:   psd-timelapse job render {} [--format mp4|png-sequence]",
                ),
                run.job_id, run.input_path.0, run.output_path.0, run.job_id,
            );
        }
        JobResponseVO::Rendered(run) => {
            println!("job {} rendered -> {}", run.job_id, run.output_path.0);
        }
        JobResponseVO::JobList(items) => {
            if items.is_empty() {
                println!("(no jobs)");
            } else {
                for item in &items {
                    println!(
                        "{}  {:<10}  {}",
                        item.job_id,
                        item.status.label(),
                        item.input_path.0
                    );
                }
            }
        }
        JobResponseVO::JobStatus(progress) => {
            // Per DS-CLI-005: job status must emit only `job <id>  stage=<stage>  progress=<N>%`
            // — no trailing annotation/message. Always omit the optional message field.
            println!(
                "job {}  stage={}  progress={}%",
                progress.job_id, progress.stage.0, progress.percent
            );
        }
        JobResponseVO::Cancelled(item) => {
            println!(
                "job {} cancelled (status: {})",
                item.job_id,
                item.status.label()
            );
        }
    }
}

/// Parsed job subcommand.
#[derive(Debug, Clone)]
enum JobVerb {
    Run {
        input_path: String,
    },
    Render {
        job_id: JobId,
        format: Option<String>,
        frame: Option<u32>,
    },
    List,
    Status {
        job_id: JobId,
    },
    Cancel {
        job_id: JobId,
    },
}

impl JobVerb {
    /// Build the `JobRequestVO` for this verb.
    fn to_request(&self) -> Result<JobRequestVO, CliError> {
        Ok(match self {
            Self::Run { input_path } => JobRequestVO::run(input_path.clone()),
            Self::Render {
                job_id,
                format,
                frame,
            } => JobRequestVO::render(*job_id, format.clone()).with_frame(*frame),
            Self::List => JobRequestVO::list(),
            Self::Status { job_id } => JobRequestVO::status(*job_id),
            Self::Cancel { job_id } => JobRequestVO::cancel(*job_id),
        })
    }
}

/// Parse the `job` subcommand args.
pub fn parse_job_args(args: &[&str]) -> Result<JobRequestVO, CliError> {
    if args.is_empty() {
        return Err(CliError::MissingVerb);
    }
    let verb = match args[0] {
        "--help" | "-h" | "help" => return Err(CliError::PrintUsage),
        "run" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            let path = args.get(1).cloned().ok_or(CliError::MissingInputPath)?;
            JobVerb::Run {
                input_path: path.to_string(),
            }
        }
        "render" => parse_render_args(&args[1..])?,
        "list" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            JobVerb::List
        }
        "status" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            JobVerb::Status {
                job_id: parse_job_id(args.get(1))?,
            }
        }
        "cancel" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            JobVerb::Cancel {
                job_id: parse_job_id(args.get(1))?,
            }
        }
        unknown => return Err(CliError::UnknownVerb(ErrorMessage::new(unknown))),
    };
    verb.to_request()
}

/// Parse `job render <job_id> [--format mp4|png-sequence] [--frame N]` arguments.
///
/// `--frame` renders a single frame as a PNG image (forces PNG format).
/// Duplicate `--format` or `--frame` flags are rejected.
fn parse_render_args(rest: &[&str]) -> Result<JobVerb, CliError> {
    let mut raw_job_id: Option<&str> = None;
    let mut format: Option<String> = None;
    let mut frame: Option<u32> = None;
    let mut i = 0;
    while i < rest.len() {
        let arg = rest[i];
        if arg == "--help" || arg == "-h" {
            return Err(CliError::PrintUsage);
        } else if let Some(val) = arg.strip_prefix("--format=") {
            if val.is_empty() {
                return Err(missing_format_value());
            }
            if format.is_some() {
                return Err(CliError::InvalidArgument(ErrorMessage::new(
                    "duplicate --format flag for `job render`",
                )));
            }
            format = Some(val.to_string());
        } else if arg == "--format" {
            let val = rest.get(i + 1).copied().ok_or_else(missing_format_value)?;
            if val.starts_with('-') {
                return Err(missing_format_value());
            }
            if format.is_some() {
                return Err(CliError::InvalidArgument(ErrorMessage::new(
                    "duplicate --format flag for `job render`",
                )));
            }
            format = Some(val.to_string());
            i += 1;
        } else if let Some(val) = arg.strip_prefix("--frame=") {
            if val.is_empty() {
                return Err(missing_frame_value());
            }
            if frame.is_some() {
                return Err(CliError::InvalidArgument(ErrorMessage::new(
                    "duplicate --frame flag for `job render`",
                )));
            }
            frame = Some(parse_frame_value(val)?);
        } else if arg == "--frame" {
            let val = rest.get(i + 1).copied().ok_or_else(missing_frame_value)?;
            if val.starts_with('-') {
                return Err(missing_frame_value());
            }
            if frame.is_some() {
                return Err(CliError::InvalidArgument(ErrorMessage::new(
                    "duplicate --frame flag for `job render`",
                )));
            }
            frame = Some(parse_frame_value(val)?);
            i += 1;
        } else if arg.starts_with('-') {
            return Err(CliError::InvalidArgument(ErrorMessage::new(format!(
                "unknown flag for `job render`: {arg}"
            ))));
        } else if raw_job_id.is_none() {
            raw_job_id = Some(arg);
        } else {
            return Err(CliError::InvalidArgument(ErrorMessage::new(format!(
                "unexpected argument for `job render`: {arg}"
            ))));
        }
        i += 1;
    }
    let job_id = parse_job_id(raw_job_id.as_ref())?;
    Ok(JobVerb::Render {
        job_id,
        format,
        frame,
    })
}

/// Build the `CliError` for a missing `--frame` value.
fn missing_frame_value() -> CliError {
    CliError::InvalidArgument(ErrorMessage::new(
        "missing value for --frame (expected non-negative integer)",
    ))
}

/// Parse a `--frame` value as a `u32` frame index.
fn parse_frame_value(raw: &str) -> Result<u32, CliError> {
    raw.parse::<u32>().map_err(|_| {
        CliError::InvalidArgument(ErrorMessage::new(format!(
            "invalid --frame value '{raw}' (expected non-negative integer)",
        )))
    })
}

/// Build the `CliError` for a missing `--format` value.
fn missing_format_value() -> CliError {
    CliError::InvalidArgument(ErrorMessage::new(
        "missing value for --format (expected mp4|png-sequence)",
    ))
}

/// Parse a job id string into a `JobId` VO.
fn parse_job_id(arg: Option<&&str>) -> Result<JobId, CliError> {
    let raw = *arg.ok_or(CliError::MissingJobId)?;
    let inner = Uuid::parse_str(raw).map_err(|_| CliError::InvalidJobId(ErrorMessage::new(raw)))?;
    Ok(JobId::new(SharedUuid::from_uuid(inner)))
}

/// Return the usage text for a specific job verb.
fn verb_usage(verb: &str) -> &'static str {
    match verb {
        "render" => concat!(
            "job render <job_id> [--format mp4|png-sequence]\n\n",
            "Renders a queued job via effectcraft-cli.\n",
            "Precondition:\n",
            "  <output_dir>/psd-timelapse.ecproj, where <output_dir> is the parent\n",
            "  directory of the `output:` path printed by `job run`\n",
            "  (default ~/.local/share/psd-timelapse/<stem>-<ts>/). It is generated\n",
            "  automatically when missing; to regenerate a stale one, delete the\n",
            "  file before re-running render.\n",
            "Formats:\n",
            "  mp4            H.264 MP4 video (default)\n",
            "  png-sequence   PNG frame sequence under <output_dir>/frames/",
        ),
        "list" => "job list\n\nLists all known jobs (queued and completed).",
        "status" => "job status <job_id>\n\nShows live telemetry (stage and progress) for a job.",
        "cancel" => "job cancel <job_id>\n\nCancels a queued or running job.",
        _ => concat!(
            "job run <input.psd>\n\n",
            "Queues a new render job for the given PSD input.\n",
            "Output defaults to ~/.local/share/psd-timelapse/<stem>-<ts>/",
        ),
    }
}

/// Return the `job` subcommand summary printed by `job --help` / `job -h`.
fn job_subcommand_summary() -> &'static str {
    concat!(
        "job <run|render|list|status|cancel>\n\n",
        "Subcommands:\n",
        "  run <input.psd>                             Queue a new render job\n",
        "  render <job_id> [--format mp4|png-sequence]    Render a queued job\n",
        "  list                                          List all known jobs\n",
        "  status <job_id>                             Live telemetry for a job\n",
        "  cancel <job_id>                             Cancel a queued or running job\n",
        "Run `psd-timelapse job <subcommand> --help` for subcommand help.",
    )
}
