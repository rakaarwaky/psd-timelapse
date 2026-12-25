//! `psd-cli` — Debug command surface.
//!
//! AES406 Smart surface: runs the pipeline at three depths via
//! scripting, animator, and compositor aggregates. No business logic.
//!
//!   debug scripting  <input.psd>  — scripting stage only
//!   debug animator   <input.psd>  — scripting + animator (sequential)
//!   debug compositor <input.psd>  — scripting + animator + compositor (sequential)
//!
//! `--effectcraft-transport <value>` (compositor verb only) sets the
//! EffectCraft transport for the run (overrides `EFFECTCRAFT_TRANSPORT`
//! env var; see plan `d77e51ff` PR7).

use psd_animator::{AnimatorAggregate, AnimatorContainer, AnimatorRequestVO};
use psd_scripting::{ScriptingAggregate, ScriptingContainer, ScriptingRequestVO};
use psd_shared::EffectcraftTransportConfig;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

/// Truncate a path string for display (max 200 chars + ellipsis).
#[must_use]
fn display_path(path: &str) -> String {
    const LIMIT: usize = 200;
    if path.chars().count() <= LIMIT {
        path.to_owned()
    } else {
        let truncated: String = path.chars().take(LIMIT).collect();
        format!("{truncated}…")
    }
}

/// Run the `debug` subcommand tree. Returns 0 on success, 1 on failure.
#[must_use]
pub fn run_debug(args: &[String]) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    match parse_debug_args(&as_str) {
        Ok(verb) => match verb {
            DebugVerb::Help(usage) => {
                eprintln!("{usage}");
                0
            }
            DebugVerb::Scripting { input_path } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_scripting(&abs)
            }
            DebugVerb::Animator { input_path } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_animator(&abs)
            }
            DebugVerb::Compositor {
                input_path,
                transport,
            } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_compositor(&abs, transport)
            }
        },
        Err(msg) => {
            eprintln!("debug usage error: {msg}");
            1
        }
    }
}

/// Parsed debug subcommand.
#[derive(Debug, Clone)]
enum DebugVerb {
    /// Print usage text and exit 0.
    Help(&'static str),
    /// Run scripting stage only.
    Scripting { input_path: String },
    /// Run scripting + animator sequentially.
    Animator { input_path: String },
    /// Run scripting + animator + compositor sequentially.
    Compositor {
        input_path: String,
        /// `--effectcraft-transport <value>` (compositor only, plan d77e51ff PR7).
        transport: Option<EffectcraftTransportConfig>,
    },
}

/// Parse `debug` args: `<scripting|animator|compositor> <input.psd> [--effectcraft-transport <value>]`.
fn parse_debug_args(args: &[&str]) -> Result<DebugVerb, String> {
    if args.is_empty() {
        return Err("missing verb: expected scripting|animator|compositor".to_string());
    }
    let verb = match args[0] {
        "--help" | "-h" | "help" => DebugVerb::Help(concat!(
            "debug <scripting|animator|compositor> <input.psd> [--effectcraft-transport <value>]\n\n",
            "Subcommands:\n",
            "  scripting <input.psd>                                    Run scripting stage only\n",
            "  animator <input.psd>                                     Run scripting + animator\n",
            "  compositor <input.psd> [--effectcraft-transport <value>] Run scripting + animator + compositor",
        )),
        "scripting" => {
            let path = args
                .get(1)
                .cloned()
                .ok_or("missing input path: `debug scripting <input.psd>`".to_string())?;
            if path == "--help" || path == "-h" {
                return Ok(DebugVerb::Help("debug scripting <input.psd>"));
            }
            DebugVerb::Scripting {
                input_path: path.to_string(),
            }
        }
        "animator" => {
            let path = args
                .get(1)
                .cloned()
                .ok_or("missing input path: `debug animator <input.psd>`".to_string())?;
            if path == "--help" || path == "-h" {
                return Ok(DebugVerb::Help("debug animator <input.psd>"));
            }
            DebugVerb::Animator {
                input_path: path.to_string(),
            }
        }
        "compositor" => {
            if args.iter().skip(1).any(|a| *a == "--help" || *a == "-h") {
                return Ok(DebugVerb::Help(
                    "debug compositor <input.psd> [--effectcraft-transport <mcp-stdio|fake>]",
                ));
            }
            let (input_path, transport) = parse_compositor_args(&args[1..])?;
            DebugVerb::Compositor {
                input_path,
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

/// Parse `debug compositor` trailing arguments: `<input.psd>` and optional
/// `--effectcraft-transport <value>` / `--effectcraft-transport=<value>`
/// in any order.
///
/// Validates the transport value immediately via
/// `EffectcraftTransportConfig::parse_cli_value` so invalid values fail
/// before scripting/animator run.
pub fn parse_compositor_args(
    args: &[&str],
) -> Result<(String, Option<EffectcraftTransportConfig>), String> {
    const VALID_VALUES: &str = "mcp-stdio|fake";
    let mut input_path: Option<&str> = None;
    let mut transport: Option<EffectcraftTransportConfig> = None;
    let mut i = 0;
    while i < args.len() {
        let arg = args[i];
        if arg == "--effectcraft-transport" {
            let value = args.get(i + 1).copied().ok_or_else(|| {
                format!(
                    "missing value: `debug compositor <input.psd> --effectcraft-transport <{VALID_VALUES}>`"
                )
            })?;
            transport = Some(
                EffectcraftTransportConfig::parse_cli_value(value, false).map_err(|_| {
                    format!(
                        "unrecognized --effectcraft-transport value {value:?} (expected {VALID_VALUES})"
                    )
                })?,
            );
            i += 2;
        } else if let Some(value) = arg.strip_prefix("--effectcraft-transport=") {
            if value.is_empty() {
                return Err(format!(
                    "missing value: `debug compositor <input.psd> --effectcraft-transport <{VALID_VALUES}>`"
                ));
            }
            transport = Some(
                EffectcraftTransportConfig::parse_cli_value(value, false).map_err(|_| {
                    format!(
                        "unrecognized --effectcraft-transport value {value:?} (expected {VALID_VALUES})"
                    )
                })?,
            );
            i += 1;
        } else if arg.starts_with("--") {
            return Err(format!("unknown flag: {arg}"));
        } else if input_path.is_none() {
            input_path = Some(arg);
            i += 1;
        } else {
            return Err(format!("unexpected argument: {arg}"));
        }
    }
    let path = input_path
        .ok_or_else(|| "missing input path: `debug compositor <input.psd>`".to_string())?;
    Ok((path.to_string(), transport))
}

/// Build `<stem>.manifest.json` path next to the input PSD.
#[must_use]
fn manifest_path_for(input_path: &str) -> String {
    std::path::Path::new(input_path)
        .with_extension("manifest.json")
        .to_string_lossy()
        .into_owned()
}

/// Resolve an input path to an absolute `PathBuf` without requiring it to exist.
#[must_use]
fn resolve_absolute_path(input_path: &str) -> std::path::PathBuf {
    let path = std::path::Path::new(input_path);
    std::path::absolute(path).unwrap_or_else(|_| path.to_path_buf())
}

/// Resolve an input path to an absolute `String`.
#[must_use]
pub(crate) fn resolve_absolute_path_str(input_path: &str) -> String {
    resolve_absolute_path(input_path)
        .to_string_lossy()
        .into_owned()
}

/// Build `.psd-timelapse-debug` directory path next to the resolved input PSD.
#[must_use]
fn debug_work_dir_from_path(psd_path: &std::path::Path) -> std::path::PathBuf {
    psd_path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| std::path::Path::new("."))
        .join(".psd-timelapse-debug")
}

/// Build `.psd-timelapse-debug` directory path next to the input PSD.
#[must_use]
fn debug_work_dir(input_path: &str) -> std::path::PathBuf {
    debug_work_dir_from_path(std::path::Path::new(input_path))
}

/// Stage 1: run the scripting aggregate and write `<stem>.manifest.json`
/// next to the input PSD.
fn debug_scripting(input_path: &str) -> i32 {
    eprintln!(
        "debug [scripting]: generating scripting manifest for {}",
        display_path(input_path)
    );
    let container = ScriptingContainer::new();
    let orchestrator = container.orchestrator();

    let psd_path = PsdFilePathVO::new(input_path.to_string());
    let output_path = ManifestPathVO::new(manifest_path_for(input_path));

    let request = ScriptingRequestVO::orchestrate(psd_path).with_output_path(output_path);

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

/// Stages 1 + 2: run scripting, then the animator orchestrate verb which
/// writes `animator-manifest.json`, `camera-manifest.json`, `brush-manifest.json`
/// and `drag-manifest.json` into a debug directory next to the input PSD.
fn debug_animator(input_path: &str) -> i32 {
    let code = run_animator_stage(input_path);
    if code != 0 {
        return code;
    }
    // Emit a concise status line to stdout; the manifest files are already
    // written to `.psd-timelapse-debug` and can be inspected separately.
    println!(
        "debug [animator]: manifests written to {}",
        debug_work_dir(input_path).display()
    );
    0
}

fn run_animator_stage(input_path: &str) -> i32 {
    let code = debug_scripting(input_path);
    if code != 0 {
        return code;
    }

    eprintln!(
        "debug [animator]: generating camera/brush/drag manifests for {}",
        display_path(input_path)
    );
    let container = AnimatorContainer::new();
    let orchestrator = container.orchestrator();

    let work_dir = debug_work_dir(input_path);
    if let Err(err) = std::fs::create_dir_all(&work_dir) {
        eprintln!(
            "debug [animator] error: cannot create {}: {err}",
            work_dir.display()
        );
        return 1;
    }

    let manifest_path = manifest_path_for(input_path);
    let file_path = FilePath::new(manifest_path);
    let output_path = FilePath::new(
        work_dir
            .join("animator-manifest.json")
            .to_string_lossy()
            .into_owned(),
    );
    let psd_path_vo = FilePath::new(input_path.to_string());

    let request = AnimatorRequestVO::orchestrate(file_path)
        .with_output_path(output_path)
        .with_psd_path(psd_path_vo);

    match orchestrator.execute(request) {
        Ok(_resp) => {
            let camera_file = work_dir.join("camera-manifest.json");
            let brush_file = work_dir.join("brush-manifest.json");
            let drag_file = work_dir.join("drag-manifest.json");
            eprintln!("debug [animator]: wrote:");
            for file in [&camera_file, &brush_file, &drag_file] {
                eprintln!("  - {}", file.display());
            }
            0
        }
        Err(err) => {
            eprintln!("debug [animator] error: {err}");
            1
        }
    }
}

/// Stages 1 + 2 + 3: run scripting + animator, then the compositor
/// `prepare_scene` verb which produces an `.ecproj` file via EffectCraft.
///
/// `transport` is the parsed `--effectcraft-transport` value (plan
/// `d77e51ff` PR7); it overrides `EFFECTCRAFT_TRANSPORT` when `Some`.
fn debug_compositor(input_path: &str, transport: Option<EffectcraftTransportConfig>) -> i32 {
    let code = run_animator_stage(input_path);
    if code != 0 {
        return code;
    }

    let work_dir = debug_work_dir_from_path(std::path::Path::new(input_path));
    match run_compositor_prepare(input_path, &work_dir, transport) {
        Ok(ecproj_path) => {
            println!("{}", ecproj_path.display());
            0
        }
        Err(_msg) => 1,
    }
}

/// Run the compositor `prepare_scene` verb: build the compositor container
/// with the injected scripting + animator aggregates, create `work_dir` if
/// missing, build the `prepare_scene` request for `input_path`, apply any
/// transport override, and execute it.
///
/// All logging goes to stderr; the caller decides what to print to stdout.
/// On success returns the `.ecproj` path; on failure returns the error
/// message string.
pub(crate) fn run_compositor_prepare(
    input_path: &str,
    work_dir: &std::path::Path,
    transport: Option<EffectcraftTransportConfig>,
) -> Result<std::path::PathBuf, String> {
    eprintln!(
        "debug [compositor]: generating EffectCraft .ecproj for {}",
        display_path(input_path)
    );
    let scripting_container = ScriptingContainer::new();
    let animator_container = AnimatorContainer::new();

    let compositor_container = psd_compositor::CompositorContainer::new().with_aggregates(
        std::sync::Arc::new(scripting_container.into_orchestrator())
            as std::sync::Arc<dyn ScriptingAggregate>,
        std::sync::Arc::new(animator_container.into_orchestrator())
            as std::sync::Arc<dyn AnimatorAggregate>,
    );

    match compositor_container.orchestrator() {
        Some(orchestrator) => {
            if let Err(err) = std::fs::create_dir_all(work_dir) {
                let msg = format!(
                    "debug [compositor] error: cannot create {}: {err}",
                    work_dir.display()
                );
                eprintln!("{msg}");
                return Err(msg);
            }

            let mut request =
                psd_compositor::taxonomy_compositor_preparation_vo::CompositorRequestVO::prepare_scene(
                    std::path::PathBuf::from(input_path),
                    work_dir.to_path_buf(),
                );
            if let Some(config) = transport {
                request = request.with_effectcraft_transport(config);
            }

            match orchestrator.execute(request) {
                Ok(response) => {
                    if let Some(scene) = response.scene {
                        eprintln!(
                            "debug [compositor]: .ecproj written to {}",
                            scene.ecproj_path.display()
                        );
                        Ok(scene.ecproj_path)
                    } else {
                        let msg = "debug [compositor]: no scene in compositor response".to_string();
                        eprintln!("{msg}");
                        Err(msg)
                    }
                }
                Err(err) => {
                    let msg = format!("debug [compositor] error: {err}");
                    eprintln!("{msg}");
                    Err(msg)
                }
            }
        }
        None => {
            let msg = "debug [compositor]: compositor aggregate not available".to_string();
            eprintln!("{msg}");
            Err(msg)
        }
    }
}
