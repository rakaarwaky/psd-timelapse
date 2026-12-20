//! `psd-cli` — Job command surface for the CLI.
//!
//! AES406 Smart surface: maps CLI args to `JobRequestVO`, delegates to
//! the job aggregate, renders results to stderr. No business logic.

use psd_job::{
    JobContainer, taxonomy_job_request::JobRequestVO, taxonomy_job_response::JobResponseVO,
    taxonomy_job_vo::JobId,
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
            let usage = match args.first().map(String::as_str) {
                Some("list") => {
                    "job list\n\n\
                     Lists all known jobs (queued and completed)."
                }
                Some("status") => {
                    "job status <job_id>\n\n\
                     Shows live telemetry (stage and progress) for a job."
                }
                Some("cancel") => {
                    "job cancel <job_id>\n\n\
                     Cancels a queued or running job."
                }
                _ => {
                    "job run <input.psd>\n\n\
                     Queues a new render job for the given PSD input.\n\
                     Output defaults to ~/.local/share/psd-timelapse/<stem>-<ts>/"
                }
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

/// Parsed job subcommand.
#[derive(Debug, Clone)]
enum JobVerb {
    Run { input_path: String },
    List,
    Status { job_id: JobId },
    Cancel { job_id: JobId },
}

impl JobVerb {
    /// Build the `JobRequestVO` for this verb.
    fn to_request(&self) -> Result<JobRequestVO, CliError> {
        Ok(match self {
            Self::Run { input_path } => JobRequestVO::run(input_path.clone()),
            Self::List => JobRequestVO::list(),
            Self::Status { job_id } => JobRequestVO::status(*job_id),
            Self::Cancel { job_id } => JobRequestVO::cancel(*job_id),
        })
    }
}

/// Parse the `job` subcommand args.
fn parse_job_args(args: &[&str]) -> Result<JobRequestVO, CliError> {
    if args.is_empty() {
        return Err(CliError::MissingVerb);
    }
    let verb = match args[0] {
        "run" => {
            if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                return Err(CliError::PrintUsage);
            }
            let path = args.get(1).cloned().ok_or(CliError::MissingInputPath)?;
            JobVerb::Run {
                input_path: path.to_string(),
            }
        }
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

/// Parse a job id string into a `JobId` VO.
fn parse_job_id(arg: Option<&&str>) -> Result<JobId, CliError> {
    let raw = *arg.ok_or(CliError::MissingJobId)?;
    let inner = Uuid::parse_str(raw).map_err(|_| CliError::InvalidJobId(ErrorMessage::new(raw)))?;
    Ok(JobId::new(SharedUuid::from_uuid(inner)))
}

/// Render a `JobResponseVO` to stderr (human-readable, no parsing).
fn render_response(response: JobResponseVO) {
    match response {
        JobResponseVO::RunCreated(run) => {
            eprintln!(
                "job {} queued (render execution not yet implemented)\n  input:  {}\n  output: {}",
                run.job_id, run.input_path.0, run.output_path.0
            );
        }
        JobResponseVO::Rendered(run) => {
            eprintln!("job {} rendered -> {}", run.job_id, run.output_path.0);
        }
        JobResponseVO::JobList(items) => {
            if items.is_empty() {
                eprintln!("(no jobs)");
            } else {
                for item in &items {
                    eprintln!(
                        "{}  {:<10}  {}",
                        item.job_id,
                        item.status.label(),
                        item.input_path.0
                    );
                }
            }
        }
        JobResponseVO::JobStatus(progress) => {
            eprintln!(
                "job {}  stage={}  progress={}%",
                progress.job_id, progress.stage.0, progress.percent
            );
        }
        JobResponseVO::Cancelled(item) => {
            eprintln!(
                "job {} cancelled (status: {})",
                item.job_id,
                item.status.label()
            );
        }
    }
}
