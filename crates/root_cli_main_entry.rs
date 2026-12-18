//! `psd-cli` — Binary entrypoint for the PSD Timelapse CLI (AES101 documented exception).
//!
//! Root layer: bootstrap only — parse process args, route to the
//! surface command handler, exit with the returned code.
//! No business logic, no I/O beyond process args and exit status.

mod surface_job_command {
    //! Surface: job run/list/status/cancel — maps CLI args to JobRequestVO,
    //! delegates to the job aggregate, renders to stderr. No business logic.

    use psd_job::{
        taxonomy_job_request::JobRequestVO,
        taxonomy_job_response::JobResponseVO,
        taxonomy_job_vo::JobId,
        JobContainer,
    };
    use psd_shared::taxonomy_common_vo::Uuid as SharedUuid;
    use uuid::Uuid;

    /// Run the `job` subcommand tree and render results to stderr.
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
            Err(err) => {
                eprintln!("usage error: {err}");
                1
            }
        }
    }

    enum JobVerb {
        Run { input_path: String },
        List,
        Status { job_id: JobId },
        Cancel { job_id: JobId },
    }

    impl JobVerb {
        #[must_use]
        fn to_request(self) -> Result<JobRequestVO, String> {
            Ok(match self {
                Self::Run { input_path } => JobRequestVO::run(input_path),
                Self::List => JobRequestVO::list(),
                Self::Status { job_id } => JobRequestVO::status(job_id),
                Self::Cancel { job_id } => JobRequestVO::cancel(job_id),
            })
        }
    }

    fn parse_job_args(args: &[&str]) -> Result<JobRequestVO, String> {
        if args.is_empty() {
            return Err("missing verb: expected run|list|status|cancel".to_string());
        }
        let verb = match args[0] {
            "run" => {
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `job run <input.psd>`".to_string())?;
                JobVerb::Run { input_path: path }
            }
            "list" => JobVerb::List,
            "status" => JobVerb::Status {
                job_id: parse_job_id(args.get(1))?,
            },
            "cancel" => JobVerb::Cancel {
                job_id: parse_job_id(args.get(1))?,
            },
            unknown => {
                return Err(format!(
                    "unknown verb: {unknown} (expected run|list|status|cancel)"
                ))
            }
        };
        verb.to_request()
    }

    fn parse_job_id(arg: Option<&&str>) -> Result<JobId, String> {
        let raw = arg.ok_or("missing job id: `job status <id>` / `job cancel <id>`".to_string())?;
        let inner = Uuid::parse_str(raw)
            .map_err(|_| format!("invalid job id (expected UUID): {raw}"))?;
        Ok(JobId::new(SharedUuid::from_uuid(inner)))
    }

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
}

fn main() -> std::process::ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();

    if args.is_empty() {
        print_usage();
        return std::process::ExitCode::from(1);
    }

    match args[0].as_str() {
        "job" => std::process::ExitCode::from(surface_job_command::run_job(&args[1..]) as u8),
        "help" | "--help" | "-h" => {
            print_usage();
            std::process::ExitCode::from(0)
        }
        unknown => {
            eprintln!("unknown command: {unknown}\n");
            print_usage();
            std::process::ExitCode::from(1)
        }
    }
}

fn print_usage() {
    eprintln!(
        "usage: psd-timelapse <command> [options]\n\n\
         commands:\n\
           job <run|list|status|cancel>  job management\n\
           help                          show this help\n"
    );
}
