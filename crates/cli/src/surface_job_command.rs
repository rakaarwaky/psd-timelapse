//! `psd-cli` — Job command surface for the CLI.
//!
//! AES406 Smart surface: injects `Arc<dyn IJobAggregate>`, maps CLI args
//! to `JobRequestVO`, delegates to the aggregate, renders to stderr.
//! No business logic, no I/O beyond process args and stdout/stderr.

use psd_job::{
    contract_job_aggregate::IJobAggregate,
    taxonomy_job_request::JobRequestVO,
    taxonomy_job_response::JobResponseVO,
    taxonomy_job_vo::JobId,
    JobContainer,
};
use uuid::Uuid;

use crate::taxonomy_cli_error::CliError;
use psd_shared::taxonomy_common_vo::Uuid as SharedUuid;

/// Run the `job` subcommand tree and render results to stderr.
///
/// Returns the process exit code (0 = success, 1 = failure).
#[must_use]
pub fn run_job(args: &[&str]) -> i32 {
    match parse_job_args(args) {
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
    #[must_use]
    fn to_request(self) -> Result<JobRequestVO, CliError> {
        Ok(match self {
            Self::Run { input_path } => JobRequestVO::run(input_path),
            Self::List => JobRequestVO::list(),
            Self::Status { job_id } => JobRequestVO::status(job_id),
            Self::Cancel { job_id } => JobRequestVO::cancel(job_id),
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
            let path = args
                .get(1)
                .cloned()
                .ok_or(CliError::MissingInputPath)?;
            JobVerb::Run { input_path: path }
        }
        "list" => JobVerb::List,
        "status" => JobVerb::Status {
            job_id: parse_job_id(args.get(1))?,
        },
        "cancel" => JobVerb::Cancel {
            job_id: parse_job_id(args.get(1))?,
        },
        unknown => return Err(CliError::UnknownVerb(unknown.to_owned())),
    };
    verb.to_request()
}

/// Parse a job id string into a `JobId` VO.
fn parse_job_id(arg: Option<&&str>) -> Result<JobId, CliError> {
    let raw = arg.ok_or(CliError::MissingJobId)?;
    let inner = Uuid::parse_str(raw).map_err(|_| CliError::InvalidJobId(raw.to_owned()))?;
    Ok(JobId::new(SharedUuid::from_uuid(inner)))
}

/// Render a `JobResponseVO` to stderr (human-readable, no parsing).
fn render_response(response: JobResponseVO) {
    match response {
        JobResponseVO::RunCreated(run) => {
            eprintln!(
                "job {} started\n  input:  {}\n  output: {}",
                run.job_id, run.input_path.0, run.output_path.0
            );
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
                progress.job_id,
                progress.stage.0,
                progress.percent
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
