//! `psd-cli` — Job command surface for the CLI.
//!
//! AES406 Smart surface: maps CLI args to `JobRequestVO`, delegates to
//! the job aggregate, renders results to stderr. No business logic.

use std::path::PathBuf;

use psd_animator::AnimatorContainer;
use psd_compositor::taxonomy_compositor_constant::ECPROJ_FILE_NAME;
use psd_job::{
    JobContainer,
    taxonomy_job_request::JobRequestVO,
    taxonomy_job_response::JobResponseVO,
    taxonomy_job_vo::{JobId, JobOperationVO},
};
use psd_scripting::{ScriptingAggregate, ScriptingContainer, ScriptingRequestVO};
use psd_shared::taxonomy_common_vo::{ErrorMessage, Uuid as SharedUuid};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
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
            // Validate PSD at queue time: reject corrupt/empty files before creating
            // a job so users never queue jobs that are guaranteed to fail later.
            if let Some(input_path) = request.input_path.clone() {
                let psd_file_vvo = PsdFilePathVO::from(input_path.clone());
                let scripting_container = ScriptingContainer::new();
                let orchestrator = scripting_container.into_orchestrator();
                let scripting_request = ScriptingRequestVO::validate_psd(psd_file_vvo);
                if let Err(e) = orchestrator.execute(scripting_request) {
                    eprintln!("job run: rejected PSD '{input_path}': {e}");
                    return 1;
                }
            }
            let container = JobContainer::new();
            let aggregate = container.orchestrator();

            // Handle `render` specially: auto-generate the `.ecproj` when
            // missing, then delegate to the normal render verb.
            if request.operation == JobOperationVO::Render {
                let job_id = match request.job_id {
                    Some(id) => id,
                    None => {
                        eprintln!("job error: Render request requires job_id");
                        return 1;
                    }
                };
                let format = request.render_format.clone();

                // Look up job details via list request.
                let list_request = JobRequestVO::list();
                let list_response = match aggregate.execute(list_request) {
                    Ok(resp) => resp,
                    Err(err) => {
                        eprintln!("job error: {err}");
                        return 1;
                    }
                };
                let items = if let JobResponseVO::JobList(items) = list_response {
                    items
                } else {
                    eprintln!("job error: unexpected response when listing jobs");
                    return 1;
                };

                let item = match items.iter().find(|it| it.job_id == job_id) {
                    Some(it) => it,
                    None => {
                        eprintln!("job error: job {} not found", job_id);
                        return 1;
                    }
                };

                let input_path = PathBuf::from(&item.input_path.0);
                let output_path = PathBuf::from(&item.output_path.0);

                let work_dir = match output_path.parent() {
                    Some(p) => p.to_path_buf(),
                    None => {
                        eprintln!("job error: output path has no parent directory");
                        return 1;
                    }
                };
                let ecproj_path = work_dir.join(ECPROJ_FILE_NAME);

                if !ecproj_path.is_file() {
                    // Generate .ecproj via compositor's prepare_scene pipeline.
                    let scripting_container = ScriptingContainer::new();
                    let animator_container = AnimatorContainer::new();

                    let compositor_container = psd_compositor::CompositorContainer::new()
                        .with_aggregates(
                        std::sync::Arc::new(scripting_container.into_orchestrator())
                            as std::sync::Arc<
                                dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate,
                            >,
                        std::sync::Arc::new(animator_container.into_orchestrator())
                            as std::sync::Arc<
                                dyn psd_animator::contract_animator_aggregate::AnimatorAggregate,
                            >,
                    );

                    let orchestrator = match compositor_container.orchestrator() {
                        Some(o) => o,
                        None => {
                            eprintln!("job error: compositor orchestrator not available");
                            return 1;
                        }
                    };

                    let prepare_request = psd_compositor::CompositorRequestVO::prepare_scene(
                        input_path.clone(),
                        work_dir.clone(),
                    );

                    match orchestrator.execute(prepare_request) {
                        Ok(_) => {}
                        Err(err) => {
                            eprintln!("job error: compositor prepare_scene failed: {err}");
                            return 1;
                        }
                    }
                }

                // Proceed with the original render request.
                let render_request = JobRequestVO::render(job_id, format).with_frame(request.frame);
                match aggregate.execute(render_request) {
                    Ok(response) => {
                        render_response(response);
                        return 0;
                    }
                    Err(err) => {
                        eprintln!("job error: {err}");
                        return 1;
                    }
                }
            }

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
