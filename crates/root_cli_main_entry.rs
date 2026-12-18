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
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `job run <input.psd>`".to_string())?;
                JobVerb::Run { input_path: path.to_string() }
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

mod surface_init_command {
    //! Surface: init — prepares workspace (.gitignore + psd symlink)
    //! via the workspace aggregate. No business logic.

    use psd_workspace::{
        taxonomy_workspace_vo::{WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO},
        IWorkspaceAggregate, WorkspaceContainer,
    };

    /// Run the `init` subcommand and render results to stderr.
    /// Returns 0 on success, 1 on failure.
    #[must_use]
    pub fn run_init(_args: &[String]) -> i32 {
        let container = WorkspaceContainer::new();
        let aggregate = container.orchestrator();

        let mut max_code = 0;
        for operation in [
            WorkspaceOperationVO::Gitignore,
            WorkspaceOperationVO::Psd,
        ] {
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
    //! Surface: debug — delegates to scripting / animator / compositor
    //! aggregates to produce manifests and .ecproj files for inspection.

    use psd_shared::taxonomy_common_vo::FilePath;
    use psd_shared::taxonomy_path_vo::PsdFilePathVO;
    use psd_animator::AnimatorAggregate;
    use psd_scripting::ScriptingAggregate;

    enum DebugVerb {
        ScriptingManifest { input_path: String },
        AnimatorCameraBrushManifest { input_path: String },
        ComposeEcproj { input_path: String },
    }

    /// Run the `debug` subcommand tree and render results to stderr.
    /// Returns 0 on success, 1 on failure.
    #[must_use]
    pub fn run_debug(args: &[String]) -> i32 {
        let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
        match parse_debug_args(&as_str) {
            Ok(verb) => match verb {
                DebugVerb::ScriptingManifest { input_path } => {
                    debug_scripting_manifest(&input_path)
                }
                DebugVerb::AnimatorCameraBrushManifest { input_path } => {
                    debug_animator_camera_brush_manifest(&input_path)
                }
                DebugVerb::ComposeEcproj { input_path } => debug_compose_ecproj(&input_path),
            },
            Err(msg) => {
                eprintln!("debug usage error: {msg}");
                1
            }
        }
    }

    fn parse_debug_args(args: &[&str]) -> Result<DebugVerb, String> {
        if args.is_empty() {
            return Err(
                "missing verb: expected scripting-manifest|animator-camera-brush-manifest|compose-ecproj".to_string(),
            );
        }
        let verb = match args[0] {
            "scripting-manifest" => {
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `debug scripting-manifest <input.psd>`".to_string())?;
                DebugVerb::ScriptingManifest { input_path: path.to_string() }
            }
            "animator-camera-brush-manifest" => {
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or(
                        "missing input path: `debug animator-camera-brush-manifest <input.psd>`"
                            .to_string(),
                    )?;
                DebugVerb::AnimatorCameraBrushManifest { input_path: path.to_string() }
            }
            "compose-ecproj" => {
                let path = args
                    .get(1)
                    .cloned()
                    .ok_or("missing input path: `debug compose-ecproj <input.psd>`".to_string())?;
                DebugVerb::ComposeEcproj { input_path: path.to_string() }
            }
            unknown => {
                return Err(format!(
                    "unknown verb: {unknown} (expected scripting-manifest|animator-camera-brush-manifest|compose-ecproj)"
                ))
            }
        };
        Ok(verb)
    }

    fn debug_scripting_manifest(input_path: &str) -> i32 {
        eprintln!("debug: generating scripting manifest for {input_path}");
        let container = psd_scripting::ScriptingContainer::new();
        let orchestrator = container.orchestrator();

        let psd_path = PsdFilePathVO::new(input_path.to_string());
        // Write `<stem>.manifest.json` beside the PSD so the animator debug
        // verb (which looks next to the PSD) finds it.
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
                    eprintln!("debug: scripting manifest written to {}", manifest_path.value);
                    if let Ok(content) = std::fs::read_to_string(&manifest_path.value) {
                        println!("{content}");
                    }
                    0
                } else {
                    eprintln!("debug: no manifest path returned");
                    1
                }
            }
            Err(err) => {
                eprintln!("debug: scripting error: {err}");
                1
            }
        }
    }

    fn debug_animator_camera_brush_manifest(input_path: &str) -> i32 {
        eprintln!("debug: generating animator camera/drag/brush manifest for {input_path}");
        let container = psd_animator::AnimatorContainer::new();
        let orchestrator = container.orchestrator();

        // The animator aggregate takes a `manifest_path` pointing to a scripting
        // manifest JSON produced by `psd debug scripting-manifest`.
        let manifest_path = std::path::Path::new(input_path)
            .with_extension("manifest.json")
            .to_string_lossy()
            .to_string();
        let file_path = FilePath::new(manifest_path.clone());
        let psd_path = FilePath::new(input_path.to_string());

        // Step 1: read the scripting manifest (produced by `debug scripting-manifest`).
        let read_req = psd_animator::AnimatorRequestVO::new(
            psd_animator::taxonomy_animator_request::AnimatorOperationVO::ReadManifest,
        )
        .with_manifest_path(file_path.clone());

        let scripting_manifest = match orchestrator.execute(read_req) {
            Ok(resp) => match resp.scripting_manifest {
                Some(sm) => sm,
                None => {
                    eprintln!(
                        "debug: no scripting manifest at {manifest_path}; run `psd debug scripting-manifest` first"
                    );
                    return 1;
                }
            },
            Err(err) => {
                eprintln!("debug: failed to read scripting manifest: {err}");
                return 1;
            }
        };

        // Step 2: calculate the animator (camera/drag/brush) timeline.
        let calc_req = psd_animator::AnimatorRequestVO::new(
            psd_animator::taxonomy_animator_request::AnimatorOperationVO::CalculateTimeline,
        )
        .with_scripting_manifest(scripting_manifest)
        .with_psd_path(psd_path);

        match orchestrator.execute(calc_req) {
            Ok(resp) => {
                if let Some(animator_manifest) = resp.animator_manifest {
                    eprintln!("debug: animator manifest generated (camera/drag/brush keyframes)");
                    let json = serde_json::to_string_pretty(&animator_manifest).unwrap_or_default();
                    println!("{json}");
                    0
                } else {
                    eprintln!("debug: no animator manifest in calculate_timeline response");
                    1
                }
            }
            Err(err) => {
                eprintln!("debug: animator calculate error: {err}");
                1
            }
        }
    }

    fn debug_compose_ecproj(input_path: &str) -> i32 {
        eprintln!("debug: generating compositor .ecproj for {input_path}");

        // Inject the live scripting and animator aggregates into the
        // EffectCraft pipeline so the compositor can compose a .ecproj.
        let scripting_container = psd_scripting::ScriptingContainer::new();
        let animator_container = psd_animator::AnimatorContainer::new();

        let compositor_container =
            psd_compositor::CompositorContainer::new().with_aggregates(
                std::sync::Arc::new(scripting_container.into_orchestrator())
                    as std::sync::Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate>,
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
                std::fs::create_dir_all(&work_dir).ok();

                let request = psd_compositor::taxonomy_compositor_preparation_vo::CompositorRequestVO::prepare_scene(
                    psd_path.clone(),
                    work_dir.clone(),
                );

                match orchestrator.execute(request) {
                    Ok(response) => {
                        if let Some(scene) = response.scene {
                            eprintln!("debug: .ecproj written to {}", scene.ecproj_path.display());
                            // Also print the path to stdout for piping
                            println!("{}", scene.ecproj_path.display());
                            0
                        } else {
                            eprintln!("debug: no scene in compositor response");
                            1
                        }
                    }
                    Err(err) => {
                        eprintln!("debug: compositor error: {err}");
                        1
                    }
                }
            }
            None => {
                eprintln!("debug: compositor aggregate not available");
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
    eprintln!(
        "usage: psd-timelapse <command> [options]\n\n\
         commands:\n\
           job <run|list|status|cancel>  job management\n\
           init                          prepare workspace (gitignore + psd symlink)\n\
           debug <verb> <input>         debug: scripting-manifest | animator-camera-brush-manifest | compose-ecproj\n\
           help                          show this help\n"
    );
}
