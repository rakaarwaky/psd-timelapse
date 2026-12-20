//! `psd-cli` — Binary entrypoint for the PSD Timelapse CLI (AES101 documented exception).
//!
//! Root layer: bootstrap only — parse process args, route to the
//! surface command handler, exit with the returned code.
//! No business logic, no I/O beyond process args and exit status.

mod surface_job_command {
    //! Surface: job run/list/status/cancel — maps CLI args to JobRequestVO,
    //! delegates to the job aggregate, renders to stderr. No business logic.

    use psd_job::{
        taxonomy_job_request::JobRequestVO, taxonomy_job_response::JobResponseVO,
        taxonomy_job_vo::JobId,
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
                let container = psd_job::JobContainer::new();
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
        fn to_request(&self) -> Result<JobRequestVO, String> {
            Ok(match self {
                Self::Run { input_path } => JobRequestVO::run(input_path.clone()),
                Self::List => JobRequestVO::list(),
                Self::Status { job_id } => JobRequestVO::status(*job_id),
                Self::Cancel { job_id } => JobRequestVO::cancel(*job_id),
            })
        }
    }

    fn parse_job_args(args: &[&str]) -> Result<JobRequestVO, String> {
        if args.is_empty() {
            return Err("missing verb: expected run|list|status|cancel".to_string());
        }
        let verb = match args[0] {
            "run" => {
                if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                    eprintln!(
                        "job run <input.psd>\n\n\
                         Queues a new render job for the given PSD input.\n\
                         Output defaults to ~/.local/share/psd-timelapse/<stem>-<ts>/"
                    );
                    std::process::exit(0);
                }
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `job run <input.psd>`".to_string())?;
                JobVerb::Run {
                    input_path: path.to_string(),
                }
            }
            "list" => {
                if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                    eprintln!(
                        "job list\n\n\
                         Lists all known jobs (queued and completed)."
                    );
                    std::process::exit(0);
                }
                JobVerb::List
            }
            "status" => {
                if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                    eprintln!(
                        "job status <job_id>\n\n\
                         Shows live telemetry (stage and progress) for a job."
                    );
                    std::process::exit(0);
                }
                JobVerb::Status {
                    job_id: parse_job_id(args.get(1))?,
                }
            }
            "cancel" => {
                if args.get(1).is_some_and(|a| *a == "--help" || *a == "-h") {
                    eprintln!(
                        "job cancel <job_id>\n\n\
                         Cancels a queued or running job."
                    );
                    std::process::exit(0);
                }
                JobVerb::Cancel {
                    job_id: parse_job_id(args.get(1))?,
                }
            }
            unknown => {
                return Err(format!(
                    "unknown verb: {unknown} (expected run|list|status|cancel)"
                ));
            }
        };
        verb.to_request()
    }

    fn parse_job_id(arg: Option<&&str>) -> Result<JobId, String> {
        let raw = arg.ok_or("missing job id: `job status <id>` / `job cancel <id>`".to_string())?;
        let inner =
            Uuid::parse_str(raw).map_err(|_| format!("invalid job id (expected UUID): {raw}"))?;
        Ok(JobId::new(SharedUuid::from_uuid(inner)))
    }

    fn render_response(response: JobResponseVO) {
        match response {
            JobResponseVO::RunCreated(run) => {
                eprintln!(
                    "job {} queued (render execution not yet implemented)\n  input:  {}\n  output: {}",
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
}

mod surface_init_command {
    //! Surface: init — prepares workspace (.gitignore + psd symlink)
    //! via the workspace aggregate. No business logic.

    use psd_workspace::{
        IWorkspaceAggregate, WorkspaceContainer,
        taxonomy_workspace_vo::{WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO},
    };

    /// Run the `init` subcommand and render results to stderr.
    /// Returns 0 on success, 1 on failure.
    #[must_use]
    pub fn run_init(args: &[String]) -> i32 {
        if !args.is_empty() {
            eprintln!("usage error: init accepts no arguments");
            return 1;
        }
        let container = WorkspaceContainer::new();
        let aggregate = container.orchestrator();

        let mut max_code = 0;
        for operation in [WorkspaceOperationVO::Gitignore, WorkspaceOperationVO::Psd] {
            let request = WorkspaceRequestVO::new(operation);
            match aggregate.execute(request) {
                Ok(response) => {
                    render_response(response);
                }
                Err(err) => {
                    eprintln!("init error: {err}");
                    max_code = 1;
                }
            }
        }
        max_code
    }

    fn render_response(response: WorkspaceResponseVO) {
        let op = match response.operation {
            WorkspaceOperationVO::Gitignore => "gitignore",
            WorkspaceOperationVO::Psd => "psd-symlink",
        };
        match &response.path {
            Some(path) => {
                if response.changed {
                    eprintln!("init: prepared {op} at {}", path.value);
                } else {
                    eprintln!("init: {op} already present at {}", path.value);
                }
            }
            None => eprintln!("init: workspace prepared ({op})"),
        }
    }
}

mod surface_debug_command {
    //! Surface: debug — runs the pipeline in three depth levels.
    //!
    //!   debug scripting   <input.psd>   scripting only (stage 1)
    //!   debug animator    <input.psd>   scripting + animator (stages 1-2)
    //!   debug compositor  <input.psd>   scripting + animator + compositor (stages 1-3)

    use crate::display_path;
    use psd_animator::AnimatorAggregate;
    use psd_scripting::ScriptingAggregate;
    use psd_shared::taxonomy_common_vo::FilePath;
    use psd_shared::taxonomy_path_vo::PsdFilePathVO;

    use psd_shared::EffectcraftTransportConfig;

    /// Run the `debug` subcommand tree and render results to stderr.
    /// Returns 0 on success, 1 on failure.
    #[must_use]
    pub fn run_debug(args: &[String]) -> i32 {
        let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
        match parse_debug_args(&as_str) {
            Ok(verb) => match verb {
                DebugVerb::Scripting { input_path } => debug_scripting(&input_path),
                DebugVerb::Animator { input_path } => debug_animator(&input_path),
                DebugVerb::Compositor {
                    input_path,
                    transport,
                } => debug_compositor(&input_path, transport.as_deref()),
            },
            Err(msg) => {
                eprintln!("debug usage error: {msg}");
                1
            }
        }
    }

    enum DebugVerb {
        Scripting {
            input_path: String,
        },
        Animator {
            input_path: String,
        },
        Compositor {
            input_path: String,
            transport: Option<String>,
        },
    }

    fn parse_debug_args(args: &[&str]) -> Result<DebugVerb, String> {
        if args.is_empty() {
            return Err("missing verb: expected scripting|animator|compositor".to_string());
        }
        let verb = match args[0] {
            "scripting" => {
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `debug scripting <input.psd>`".to_string())?;
                DebugVerb::Scripting {
                    input_path: path.to_string(),
                }
            }
            "animator" => {
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `debug animator <input.psd>`".to_string())?;
                DebugVerb::Animator {
                    input_path: path.to_string(),
                }
            }
            "compositor" => {
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `debug compositor <input.psd>`".to_string())?;
                let transport = parse_effectcraft_transport_arg(args, "compositor", path)?;
                DebugVerb::Compositor {
                    input_path: path.to_string(),
                    transport,
                }
            }
            unknown => {
                return Err(format!(
                    "unknown verb: {unknown} (expected scripting|animator|compositor)"
                ));
            }
        };
        Ok(verb)
    }

    fn parse_effectcraft_transport_arg(
        args: &[&str],
        verb: &str,
        input_path: &str,
    ) -> Result<Option<String>, String> {
        let rest = &args[2..];
        let Some(pos) = rest.iter().position(|a| *a == "--effectcraft-transport") else {
            return Ok(None);
        };
        let value = rest
            .get(pos + 1)
            .cloned()
            .ok_or_else(|| format!(
                "missing value: `debug {verb} <input.psd> --effectcraft-transport <subprocess|mcp-stdio|bridge-tcp|fake>`"
            ))?;
        let _ = input_path;
        Ok(Some(value.to_string()))
    }

    // ── Stage 1: scripting only ─────────────────────────────────────────────

    fn debug_scripting(input_path: &str) -> i32 {
        eprintln!(
            "debug [scripting]: generating scripting manifest for {}",
            display_path(input_path)
        );
        let container = psd_scripting::ScriptingContainer::new();
        let orchestrator = container.orchestrator();

        let psd_path = PsdFilePathVO::new(input_path.to_string());
        let output_path = psd_shared::taxonomy_path_vo::ManifestPathVO::new(
            std::path::Path::new(input_path)
                .with_extension("manifest.json")
                .to_string_lossy()
                .into_owned(),
        );

        let request =
            psd_scripting::ScriptingRequestVO::orchestrate(psd_path).with_output_path(output_path);

        match orchestrator.execute(request) {
            Ok(response) => {
                if let Some(manifest_path) = response.manifest_path {
                    eprintln!(
                        "debug [scripting]: manifest written to {}",
                        manifest_path.value
                    );
                    0
                } else {
                    eprintln!("debug [scripting]: no manifest path returned");
                    1
                }
            }
            Err(err) => {
                eprintln!(
                    "debug [scripting] error: {}",
                    display_path(&err.to_string())
                );
                1
            }
        }
    }

    // ── Stages 1 + 2: scripting → animator ─────────────────────────────────

    fn debug_animator(input_path: &str) -> i32 {
        // Stage 1: scripting
        if let code @ 1 = debug_scripting(input_path) {
            return code;
        }

        // Stage 2: animator — write sidecar manifests into a debug directory
        eprintln!(
            "debug [animator]: generating camera/brush/drag manifests for {}",
            display_path(input_path)
        );
        let container = psd_animator::AnimatorContainer::new();
        let orchestrator = container.orchestrator();

        let psd_path = std::path::PathBuf::from(input_path);
        let work_dir = psd_path
            .parent()
            .unwrap_or_else(|| std::path::Path::new("."))
            .join(".psd-timelapse-debug");
        if let Err(err) = std::fs::create_dir_all(&work_dir) {
            eprintln!(
                "debug [animator] error: cannot create {}: {err}",
                work_dir.display()
            );
            return 1;
        }

        let manifest_path = std::path::Path::new(input_path)
            .with_extension("manifest.json")
            .to_string_lossy()
            .to_string();
        let file_path = FilePath::new(manifest_path.clone());
        let output_path = FilePath::new(
            work_dir
                .join("animator-manifest.json")
                .to_string_lossy()
                .into_owned(),
        );
        let psd_path_vo = FilePath::new(input_path.to_string());

        let orchestrate_req = psd_animator::AnimatorRequestVO::orchestrate(file_path)
            .with_output_path(output_path)
            .with_psd_path(psd_path_vo);

        match orchestrator.execute(orchestrate_req) {
            Ok(_resp) => {
                // The animator capability writes 3 files:
                // camera-manifest.json, brush-manifest.json, drag-manifest.json
                // into the work_dir when output_path is provided.
                let camera_file = work_dir.join("camera-manifest.json");
                let brush_file = work_dir.join("brush-manifest.json");
                let drag_file = work_dir.join("drag-manifest.json");

                // Read back the camera manifest for stdout display.
                if camera_file.is_file()
                    && let Ok(content) = std::fs::read_to_string(&camera_file)
                {
                    println!("{content}");
                }
                eprintln!("debug [animator]: wrote:");
                eprintln!("  - {}", camera_file.display());
                eprintln!("  - {}", brush_file.display());
                eprintln!("  - {}", drag_file.display());
                0
            }
            Err(err) => {
                eprintln!("debug [animator] error: {err}");
                1
            }
        }
    }

    // ── Stages 1 + 2 + 3: scripting → animator → compositor ────────────────

    fn debug_compositor(input_path: &str, transport: Option<&str>) -> i32 {
        // Stages 1 + 2 (scripting + animator)
        if let code @ 1 = debug_animator(input_path) {
            return code;
        }

        // Stage 3: compositor (EffectCraft .ecproj)
        eprintln!(
            "debug [compositor]: generating EffectCraft .ecproj for {}",
            display_path(input_path)
        );
        let scripting_container = psd_scripting::ScriptingContainer::new();
        let animator_container = psd_animator::AnimatorContainer::new();

        let compositor_container = psd_compositor::CompositorContainer::new().with_aggregates(
            std::sync::Arc::new(scripting_container.into_orchestrator())
                as std::sync::Arc<
                    dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate,
                >,
            std::sync::Arc::new(animator_container.into_orchestrator())
                as std::sync::Arc<dyn psd_animator::contract_animator_aggregate::AnimatorAggregate>,
        );

        match compositor_container.orchestrator() {
            Some(orchestrator) => {
                let psd_path = std::path::PathBuf::from(input_path);
                let work_dir = psd_path
                    .parent()
                    .unwrap_or_else(|| std::path::Path::new("."))
                    .join(".psd-timelapse-debug");
                if let Err(err) = std::fs::create_dir_all(&work_dir) {
                    eprintln!(
                        "debug [compositor] error: cannot create {}: {err}",
                        work_dir.display()
                    );
                    return 1;
                }

                let request = psd_compositor::taxonomy_compositor_preparation_vo::CompositorRequestVO::prepare_scene(
                    psd_path.clone(),
                    work_dir.clone(),
                );
                let request = match transport {
                    Some(value) => {
                        match EffectcraftTransportConfig::parse_cli_value(value, false) {
                            Ok(config) => request.with_effectcraft_transport(config),
                            Err(_) => {
                                eprintln!(
                                    "debug [compositor] error: unrecognized --effectcraft-transport value {value:?}"
                                );
                                return 1;
                            }
                        }
                    }
                    None => request,
                };

                match orchestrator.execute(request) {
                    Ok(response) => {
                        if let Some(scene) = response.scene {
                            eprintln!(
                                "debug [compositor]: .ecproj written to {}",
                                scene.ecproj_path.display()
                            );
                            println!("{}", scene.ecproj_path.display());
                            0
                        } else {
                            eprintln!("debug [compositor]: no scene in response");
                            1
                        }
                    }
                    Err(err) => {
                        eprintln!("debug [compositor] error: {err}");
                        1
                    }
                }
            }
            None => {
                eprintln!("debug [compositor]: compositor aggregate not available");
                1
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
        "init" => std::process::ExitCode::from(surface_init_command::run_init(&args[1..]) as u8),
        "debug" => std::process::ExitCode::from(surface_debug_command::run_debug(&args[1..]) as u8),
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
    let _ = psd_cli::surface_help_command::run_help();
}

/// Truncate a path string for display: show first `DISPLAY_PATH_LIMIT` chars
/// and append `…` when the path is longer.
pub const DISPLAY_PATH_LIMIT: usize = 200;

#[must_use]
pub fn display_path(path: &str) -> String {
    if path.chars().count() <= DISPLAY_PATH_LIMIT {
        path.to_owned()
    } else {
        let truncated: String = path.chars().take(DISPLAY_PATH_LIMIT).collect();
        format!("{truncated}…")
    }
}
