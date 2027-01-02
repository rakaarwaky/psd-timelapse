//! `psd-cli` — Job command surface for the CLI.
//!
//! AES406 Smart surface: maps CLI args to `JobRequestVO`, delegates to the job
//! aggregate, renders structured results to stdout and errors to stderr. No
//! business logic and no container composition (ARCH-S1-001/ARCH-S2-001).

use psd_job::{
    taxonomy_job_request::JobRequestVO, taxonomy_job_response::JobResponseVO,
    taxonomy_job_vo::JobId,
};
use psd_shared::taxonomy_common_vo::{ErrorMessage, Uuid as SharedUuid};
use uuid::Uuid;

use crate::contract_cli_dependency_aggregate::CliDependencyAggregate;
use crate::taxonomy_cli_error::CliError;
use crate::utility_cli_flag_value::take_value_flag;

/// Run the `job` subcommand tree. Structured results go to stdout; errors and
/// usage go to stderr. Returns 0 on success, 1 on failure.
#[must_use]
pub fn run_job(args: &[String], dependencies: &CliDependencyAggregate) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    match parse_job_args(&as_str) {
        Ok(request) => {
            let aggregate = dependencies.job();
            match aggregate.execute(request) {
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
                    "  scene:  {}\n",
                    "  output: {}\n",
                    "  next:   psd-timelapse job render {} [--format mp4|png-sequence]",
                ),
                run.job_id,
                run.input_path.0,
                psd_job::utility_job_paths::job_ecproj_path(
                    std::path::Path::new(&run.output_path.0)
                        .parent()
                        .unwrap_or_else(|| std::path::Path::new(".")),
                    &run.job_id
                )
                .display(),
                run.output_path.0,
                run.job_id,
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

/// Reject any leftover positional/flag arguments after `consumed` (SA-S1-001).
fn reject_extra(verb: &str, args: &[&str], consumed: usize) -> Result<(), CliError> {
    if let Some(extra) = args.get(consumed) {
        return Err(CliError::InvalidArgument(ErrorMessage::new(format!(
            "unexpected argument for `{verb}`: {extra}"
        ))));
    }
    Ok(())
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
            reject_extra("job run", args, 2)?;
            JobVerb::Run {
                input_path: path.to_string(),
            }
        }
        "render" => parse_render_args(&args[1..])?,
        "list" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            reject_extra("job list", args, 1)?;
            JobVerb::List
        }
        "status" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            let job_id = parse_job_id(args.get(1))?;
            reject_extra("job status", args, 2)?;
            JobVerb::Status { job_id }
        }
        "cancel" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            let job_id = parse_job_id(args.get(1))?;
            reject_extra("job cancel", args, 2)?;
            JobVerb::Cancel { job_id }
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
    let mut args: Vec<&str> = rest.to_vec();
    if args.iter().any(|a| *a == "--help" || *a == "-h") {
        return Err(CliError::PrintUsage);
    }
    let format = take_value_flag(&mut args, "--format").map_err(invalid_argument)?;
    let frame = match take_value_flag(&mut args, "--frame").map_err(invalid_argument)? {
        Some(raw) => Some(parse_frame_value(&raw)?),
        None => None,
    };
    let mut raw_job_id: Option<&str> = None;
    for &arg in &args {
        if arg.starts_with('-') {
            return Err(CliError::InvalidArgument(ErrorMessage::new(format!(
                "unknown flag for `job render`: {arg}"
            ))));
        }
        if raw_job_id.is_some() {
            return Err(CliError::InvalidArgument(ErrorMessage::new(format!(
                "unexpected argument for `job render`: {arg}"
            ))));
        }
        raw_job_id = Some(arg);
    }
    let job_id = parse_job_id(raw_job_id.as_ref())?;
    Ok(JobVerb::Render {
        job_id,
        format,
        frame,
    })
}

/// Map a shared flag-value error into the CLI argument error.
fn invalid_argument(err: crate::taxonomy_cli_error::FlagValueError) -> CliError {
    CliError::InvalidArgument(ErrorMessage::new(err.to_string()))
}

/// Parse a `--frame` value as a `u32` frame index.
fn parse_frame_value(raw: &str) -> Result<u32, CliError> {
    raw.parse::<u32>().map_err(|_| {
        CliError::InvalidArgument(ErrorMessage::new(format!(
            "invalid --frame value '{raw}' (expected non-negative integer)",
        )))
    })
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
            "job render <job_id> [--format mp4|png-sequence] [--frame N]\n\n",
            "Renders a queued, failed, or cancelled job via effectcraft-cli.\n",
            "Precondition:\n",
            "  <output_dir>/<job_id>/psd-timelapse.ecproj, where <output_dir> is the\n",
            "  parent directory of the `output:` path printed by `job run`\n",
            "  (default ~/.local/share/psd-timelapse/<stem>-<ts>/). It is generated\n",
            "  automatically when missing; to regenerate a stale one, delete the\n",
            "  file before re-running render.\n",
            "Formats:\n",
            "  mp4            H.264 MP4 video (default)\n",
            "  png-sequence   PNG frame sequence under <output_dir>/<job_id>/frames/\n",
            "Flags:\n",
            "  --frame N      Render only frame N as a PNG image (forces png-sequence)",
        ),
        "list" => "job list\n\nLists all known jobs (queued and completed).",
        "status" => "job status <job_id>\n\nShows live telemetry (stage and progress) for a job.",
        "cancel" => "job cancel <job_id>\n\nCancels a queued or running job.",
        _ => concat!(
            "job run <input.psd>\n\n",
            "Prepares the PSD scene and queues a render job.\n",
            "Output defaults to ~/.local/share/psd-timelapse/<stem>-<ts>/",
        ),
    }
}

/// Return the `job` subcommand summary printed by `job --help` / `job -h`.
fn job_subcommand_summary() -> &'static str {
    concat!(
        "job <run|render|list|status|cancel>\n\n",
        "Subcommands:\n",
        "  run <input.psd>                             Prepare a PSD scene and queue a render job\n",
        "  render <job_id> [--format mp4|png-sequence] [--frame N]    Render or retry a job\n",
        "  list                                          List all known jobs\n",
        "  status <job_id>                             Live telemetry for a job\n",
        "  cancel <job_id>                             Cancel a queued or running job\n",
        "Run `psd-timelapse job <subcommand> --help` for subcommand help.",
    )
}
