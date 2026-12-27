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
use psd_compositor::taxonomy_compositor_constant::ECPROJ_FILE_NAME;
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
            DebugVerb::Render { input_path, frame } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_render(&abs, frame)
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
    /// Render a single frame (`--frame N`) as a PNG image from cwd.
    Render { input_path: String, frame: u32 },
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
        "render" => {
            let mut input_path: Option<&str> = None;
            let mut frame: Option<u32> = None;
            let mut i = 1;
            while i < args.len() {
                let arg = args[i];
                if arg == "--help" || arg == "-h" {
                    return Ok(DebugVerb::Help("debug render <input.psd> --frame <N>"));
                } else if let Some(val) = arg.strip_prefix("--frame=") {
                    if val.is_empty() || frame.is_some() {
                        return Err(
                            "invalid --frame value (expected non-negative integer, once)"
                                .to_string(),
                        );
                    }
                    frame = Some(val.parse::<u32>().map_err(|_| {
                        "invalid --frame value (expected non-negative integer)".to_string()
                    })?);
                } else if arg == "--frame" {
                    let val = args.get(i + 1).copied().ok_or(
                        "missing --frame value (expected non-negative integer)".to_string(),
                    )?;
                    if val.starts_with('-') || frame.is_some() {
                        return Err(
                            "invalid --frame value (expected non-negative integer, once)"
                                .to_string(),
                        );
                    }
                    frame = Some(val.parse::<u32>().map_err(|_| {
                        "invalid --frame value (expected non-negative integer)".to_string()
                    })?);
                    i += 1;
                } else if arg.starts_with('-') {
                    return Err(format!("unknown flag for `debug render`: {arg}"));
                } else if input_path.is_none() {
                    input_path = Some(arg);
                } else {
                    return Err(format!("unexpected argument for `debug render`: {arg}"));
                }
                i += 1;
            }
            let input_path = input_path
                .ok_or("missing input path: `debug render <input.psd> --frame <N>`".to_string())?;
            let frame = frame.ok_or("missing --frame <N> for `debug render`".to_string())?;
            DebugVerb::Render {
                input_path: input_path.to_string(),
                frame,
            }
        }
        unknown => {
            return Err(format!(
                "unknown verb: {unknown} (expected scripting|animator|compositor|render)"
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
fn resolve_absolute_path_str(input_path: &str) -> String {
    resolve_absolute_path(input_path)
        .to_string_lossy()
        .into_owned()
}

/// Build the `.debug/<psd-stem>` work directory, resolved to an absolute
/// path at the process cwd. One subdirectory per PSD stem, so parallel
/// debugs of different PSDs don't collide. Absolute so EffectCraft
/// transports (mcp-stdio validates write roots) and relative invocations
/// both work.
#[must_use]
fn debug_work_dir_from_path(psd_path: &std::path::Path) -> std::path::PathBuf {
    let cwd = std::env::current_dir().unwrap_or_else(|_| std::path::PathBuf::from("."));
    let stem = psd_path
        .file_stem()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_else(|| "unknown".to_string());
    cwd.join(".debug").join(stem)
}

/// Build the `.debug` work directory at the process cwd.
#[must_use]
fn debug_work_dir(input_path: &str) -> std::path::PathBuf {
    debug_work_dir_from_path(std::path::Path::new(input_path))
}

/// Stage 1: run the scripting aggregate and write `<stem>.manifest.json`
/// next to the input PSD.
fn debug_render(input_path: &str, frame: u32) -> i32 {
    // Run the full pipeline (scripting + animator + compositor) to generate
    // the .ecproj in .debug/ at the process cwd.
    let code = debug_compositor(input_path, None);
    if code != 0 {
        return code;
    }

    let psd_path = std::path::PathBuf::from(input_path);
    let debug_dir = debug_work_dir_from_path(&psd_path);

    // The .ecproj file name written by the compositor into debug_dir
    let ecproj_path = debug_dir.join(ECPROJ_FILE_NAME);
    if !ecproj_path.exists() {
        eprintln!(
            "debug [render]: .ecproj not found at {}",
            ecproj_path.display()
        );
        return 1;
    }

    let stem = match psd_path
        .file_stem()
        .map(|s| s.to_string_lossy().to_string())
    {
        Some(s) => s,
        None => {
            eprintln!("debug [render]: cannot derive stem from input path");
            return 1;
        }
    };

    // Output: <cwd>/<stem>-frame-<NNNNN>.png  (debug works in cwd, no uuid)
    let cwd = std::env::current_dir().unwrap_or_default();
    let out_path = cwd.join(format!("{stem}-frame-{frame:05}.png"));

    eprintln!(
        "debug [render]: rendering frame {frame} from {} to {}",
        ecproj_path.display(),
        out_path.display()
    );

    let mut cmd = std::process::Command::new("effectcraft-cli");
    cmd.arg("--project").arg(&ecproj_path);
    cmd.arg("render");
    cmd.arg("--start").arg(frame.to_string());
    cmd.arg("--end").arg(frame.to_string());
    cmd.arg("--format").arg("png");
    cmd.arg("--out").arg(&out_path);
    cmd.arg("--progress");
    cmd.stdout(std::process::Stdio::piped());
    cmd.stderr(std::process::Stdio::piped());

    let output = match cmd.output() {
        Ok(o) => o,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
            eprintln!("debug [render]: effectcraft-cli not found on PATH");
            return 1;
        }
        Err(e) => {
            eprintln!("debug [render]: failed to spawn effectcraft-cli: {e}");
            return 1;
        }
    };

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        eprintln!("debug [render]: effectcraft-cli render failed: {stderr}");
        return 1;
    }

    eprintln!(
        "debug [render]: frame {frame} written to {}",
        out_path.display()
    );
    0
}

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
    // written to `.debug` and can be inspected separately.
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
            let psd_path = std::path::PathBuf::from(input_path);
            let work_dir = debug_work_dir_from_path(&psd_path);
            if let Err(err) = std::fs::create_dir_all(&work_dir) {
                eprintln!(
                    "debug [compositor] error: cannot create {}: {err}",
                    work_dir.display()
                );
                return 1;
            }

            let mut request =
                psd_compositor::CompositorRequestVO::prepare_scene(psd_path, work_dir);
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
                        println!("{}", scene.ecproj_path.display());
                        0
                    } else {
                        eprintln!("debug [compositor]: no scene in compositor response");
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
