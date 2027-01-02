//! `psd-cli` — Debug command surface.
//!
//! AES406 Smart surface: runs the pipeline at four depths via the injected
//! scripting, animator, and compositor aggregates (ARCH-S1-001). No business
//! logic, no container composition, no subprocess spawn — the single-frame
//! render goes through the compositor `RenderFrame` aggregate verb.
//!
//!   debug scripting  <input.psd>  — scripting stage only
//!   debug animator   <input.psd>  — scripting + animator (sequential)
//!   debug compositor <input.psd>  — scripting + animator + compositor (sequential)
//!   debug render     <input.psd> --frame <N> — full pipeline + one PNG frame
//!
//! Output contract (DS-CLI-005 `out.debug.path`): each stage prints its primary
//! artifact path bare on stdout (scripting manifest, animator camera manifest,
//! compositor `.ecproj`, render frame PNG); diagnostics go to stderr.
//!
//! `--effectcraft-transport <value>` (compositor verb only) sets the
//! EffectCraft transport for the run (overrides the `EFFECTCRAFT_TRANSPORT`
//! env var).

use psd_compositor::taxonomy_compositor_request::CompositorRequestVO;
use psd_job::utility_job_paths::{display_path, manifest_path_for, work_dir_for_psd};
use psd_scripting::taxonomy_scripting_request::ScriptingRequestVO;
use psd_shared::EffectcraftTransportConfig;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::contract_cli_dependency_aggregate::CliDependencyAggregate;
use crate::utility_cli_flag_value::take_value_flag;

/// Run the `debug` subcommand tree. Returns 0 on success, 1 on failure.
#[must_use]
pub fn run_debug(args: &[String], dependencies: &CliDependencyAggregate) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    match parse_debug_args(&as_str) {
        Ok(verb) => match verb {
            DebugVerb::Help(usage) => {
                eprintln!("{usage}");
                0
            }
            DebugVerb::Scripting { input_path } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_scripting(dependencies, &abs)
            }
            DebugVerb::Animator { input_path } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_animator(dependencies, &abs)
            }
            DebugVerb::Compositor {
                input_path,
                transport,
            } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_compositor(dependencies, &abs, transport)
            }
            DebugVerb::Render { input_path, frame } => {
                let abs = resolve_absolute_path_str(&input_path);
                debug_render(dependencies, &abs, frame)
            }
        },
        Err(msg) => {
            eprintln!("usage error: {msg}");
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
        /// `--effectcraft-transport <value>` (compositor only).
        transport: Option<EffectcraftTransportConfig>,
    },
    /// Render a single frame (`--frame N`) as a PNG image from cwd.
    Render { input_path: String, frame: u32 },
}

/// Reject leftover positional/flag arguments after the consumed input path
/// (SA-S1-001: every verb rejects extras with a usage error).
fn reject_extra(verb: &str, args: &[&str], consumed: usize) -> Result<(), String> {
    if let Some(extra) = args.get(consumed) {
        return Err(format!("unexpected argument for `debug {verb}`: {extra}"));
    }
    Ok(())
}

/// Parse `debug` args:
/// `<scripting|animator|compositor|render> <input.psd> [flags]`.
fn parse_debug_args(args: &[&str]) -> Result<DebugVerb, String> {
    if args.is_empty() {
        return Err("missing verb: expected scripting|animator|compositor|render".to_string());
    }
    let verb = match args[0] {
        "--help" | "-h" | "help" => DebugVerb::Help(concat!(
            "debug <scripting|animator|compositor|render> <input.psd>\n\n",
            "Subcommands:\n",
            "  scripting <input.psd>                                    Run scripting stage only\n",
            "  animator <input.psd>                                     Run scripting + animator\n",
            "  compositor <input.psd> [--effectcraft-transport <value>] Run scripting + animator + compositor\n",
            "  render <input.psd> --frame <N>                           Run the full pipeline, then one PNG frame",
        )),
        "scripting" => {
            let path = args
                .get(1)
                .cloned()
                .ok_or("missing input path: `debug scripting <input.psd>`".to_string())?;
            if path == "--help" || path == "-h" {
                return Ok(DebugVerb::Help("debug scripting <input.psd>"));
            }
            reject_extra("scripting", args, 2)?;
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
            reject_extra("animator", args, 2)?;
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
            let mut rest: Vec<&str> = args[1..].to_vec();
            if rest.iter().any(|a| *a == "--help" || *a == "-h") {
                return Ok(DebugVerb::Help("debug render <input.psd> --frame <N>"));
            }
            let frame_raw = take_value_flag(&mut rest, "--frame").map_err(|e| e.to_string())?;
            let mut input_path: Option<&str> = None;
            for &arg in &rest {
                if arg.starts_with('-') {
                    return Err(format!("unknown flag for `debug render`: {arg}"));
                }
                if input_path.is_none() {
                    input_path = Some(arg);
                } else {
                    return Err(format!("unexpected argument for `debug render`: {arg}"));
                }
            }
            let input_path = input_path
                .ok_or("missing input path: `debug render <input.psd> --frame <N>`".to_string())?;
            let frame_raw =
                frame_raw.ok_or("missing --frame <N> for `debug render`".to_string())?;
            let frame = frame_raw.parse::<u32>().map_err(|_| {
                format!("invalid --frame value '{frame_raw}' (expected non-negative integer)")
            })?;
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
    let mut rest: Vec<&str> = args.to_vec();
    let transport_raw =
        take_value_flag(&mut rest, "--effectcraft-transport").map_err(|e| e.to_string())?;
    let transport = match transport_raw {
        Some(value) => Some(
            EffectcraftTransportConfig::parse_cli_value(&value, false).map_err(|_| {
                format!(
                    "unrecognized --effectcraft-transport value {value:?} (expected {VALID_VALUES})"
                )
            })?,
        ),
        None => None,
    };
    let mut input_path: Option<&str> = None;
    for &arg in &rest {
        if arg.starts_with("--") {
            return Err(format!("unknown flag: {arg}"));
        }
        if input_path.is_none() {
            input_path = Some(arg);
        } else {
            return Err(format!("unexpected argument: {arg}"));
        }
    }
    let path = input_path
        .ok_or_else(|| "missing input path: `debug compositor <input.psd>`".to_string())?;
    Ok((path.to_string(), transport))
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

/// Stages 1 + 2 + 3, then render a single frame (`--frame N`) as a PNG
/// inside `.debug/<psd-stem>/frame-<NNNNN>.png` at the process cwd.
///
/// No job id, no XDG paths: this is the fast local loop companion to
/// `job render`, which writes into the XDG workspace for a queued job.
/// The frame render goes through the compositor `RenderFrame` aggregate verb
/// so the surface never spawns a subprocess (ARCH-S1-001).
fn debug_render(dependencies: &CliDependencyAggregate, input_path: &str, frame: u32) -> i32 {
    // Run the full pipeline (scripting + animator + compositor) to generate
    // the .ecproj in .debug/ at the process cwd. Only the frame path is
    // printed on stdout; upstream stage diagnostics stay on stderr.
    let ecproj_path = match run_compositor_stage(dependencies, input_path, None) {
        Ok(path) => std::path::PathBuf::from(path),
        Err(err) => {
            eprintln!("debug [render] error: {err}");
            return 1;
        }
    };
    let psd_path = std::path::PathBuf::from(input_path);
    let debug_dir = work_dir_for_psd(&psd_path);
    // Output: <cwd>/.debug/<stem>/frame-<NNNNN>.png (no job id, no XDG path)
    let out_path = debug_dir.join(format!("frame-{frame:05}.png"));

    eprintln!(
        "debug [render]: rendering frame {frame} from {} to {}",
        ecproj_path.display(),
        out_path.display()
    );

    let Some(compositor) = dependencies.compositor() else {
        eprintln!("debug [render] error: compositor aggregate not wired");
        return 1;
    };
    let request = CompositorRequestVO::render_frame(ecproj_path, frame, out_path.clone());
    match compositor.execute(request) {
        Ok(response) => match response.into_rendered_frame() {
            Some(path) => {
                eprintln!(
                    "debug [render]: frame {frame} written to {}",
                    path.display()
                );
                println!("{}", path.display());
                0
            }
            None => {
                eprintln!("debug [render] error: no rendered frame path returned");
                1
            }
        },
        Err(err) => {
            eprintln!("debug [render] error: {err}");
            1
        }
    }
}

/// Stage 1 body: write the scripting manifest next to the input PSD and
/// return its path. Diagnostics go to stderr; stdout is left to the verb.
fn run_scripting_stage(
    dependencies: &CliDependencyAggregate,
    input_path: &str,
) -> Result<String, String> {
    eprintln!(
        "debug [scripting]: generating scripting manifest for {}",
        display_path(input_path, 200)
    );
    let psd_path = PsdFilePathVO::new(input_path.to_string());
    let output_path = ManifestPathVO::new(manifest_path_for(input_path));
    let request = ScriptingRequestVO::orchestrate(psd_path).with_output_path(output_path);

    let response = dependencies
        .scripting()
        .execute(request)
        .map_err(|err| display_path(&err.to_string(), 200))?;
    let manifest_path = response
        .manifest_path
        .ok_or_else(|| "no manifest path returned".to_string())?;
    eprintln!(
        "debug [scripting]: manifest written to {}",
        manifest_path.value
    );
    Ok(manifest_path.value)
}

fn debug_scripting(dependencies: &CliDependencyAggregate, input_path: &str) -> i32 {
    match run_scripting_stage(dependencies, input_path) {
        Ok(manifest_path) => {
            // DS-CLI-005 out.debug.path: bare artifact path on stdout.
            println!("{manifest_path}");
            0
        }
        Err(err) => {
            eprintln!("debug [scripting] error: {err}");
            1
        }
    }
}

/// Stages 1 + 2: run scripting, then the animator orchestrate verb which
/// writes the `camera-manifest.json`, `brush-manifest.json` and
/// `drag-manifest.json` sidecars into the debug work directory (the full
/// animator manifest itself stays in memory; the sidecars are the artifacts).
fn debug_animator(dependencies: &CliDependencyAggregate, input_path: &str) -> i32 {
    match run_animator_stage(dependencies, input_path) {
        Ok(camera_manifest) => {
            // DS-CLI-005 out.debug.path: the camera manifest is the stage's
            // primary artifact; print its path bare on stdout.
            println!("{camera_manifest}");
            0
        }
        Err(err) => {
            eprintln!("debug [animator] error: {err}");
            1
        }
    }
}

/// Stage 1 + 2 body: returns the camera-manifest path; no stdout output.
fn run_animator_stage(
    dependencies: &CliDependencyAggregate,
    input_path: &str,
) -> Result<String, String> {
    run_scripting_stage(dependencies, input_path)?;

    eprintln!(
        "debug [animator]: generating camera/brush/drag manifests for {}",
        display_path(input_path, 200)
    );
    let work_dir = work_dir_for_psd(std::path::Path::new(input_path));
    std::fs::create_dir_all(&work_dir)
        .map_err(|err| format!("cannot create {}: {err}", work_dir.display()))?;

    let manifest_path = manifest_path_for(input_path);
    let file_path = FilePath::new(manifest_path);
    let output_path = FilePath::new(
        work_dir
            .join("animator-manifest.json")
            .to_string_lossy()
            .into_owned(),
    );
    let psd_path_vo = FilePath::new(input_path.to_string());

    let request =
        psd_animator::taxonomy_animator_request::AnimatorRequestVO::orchestrate(file_path)
            .with_output_path(output_path)
            .with_psd_path(psd_path_vo);

    dependencies
        .animator()
        .execute(request)
        .map_err(|err| err.to_string())?;
    let camera_file = work_dir.join("camera-manifest.json");
    let brush_file = work_dir.join("brush-manifest.json");
    let drag_file = work_dir.join("drag-manifest.json");
    eprintln!("debug [animator]: wrote:");
    for file in [&camera_file, &brush_file, &drag_file] {
        if file.is_file() {
            eprintln!("  - {}", file.display());
        }
    }
    Ok(camera_file.to_string_lossy().into_owned())
}

/// Stages 1 + 2 + 3: run scripting + animator, then the compositor
/// `prepare_scene` verb which produces an `.ecproj` file via EffectCraft.
///
/// The scripting/animator pre-run is intentional (SA-S4-007): it guarantees
/// `debug compositor` leaves the same per-stage artifacts as running
/// `debug scripting` and `debug animator` first (the scripting manifest next
/// to the input PSD), while the compositor prepare flow rebuilds the flat
/// work-dir manifests it consumes per FR-COMPOSITOR-005.
///
/// `transport` is the parsed `--effectcraft-transport` value;
/// it overrides `EFFECTCRAFT_TRANSPORT` when `Some`.
fn debug_compositor(
    dependencies: &CliDependencyAggregate,
    input_path: &str,
    transport: Option<EffectcraftTransportConfig>,
) -> i32 {
    match run_compositor_stage(dependencies, input_path, transport) {
        Ok(ecproj_path) => {
            eprintln!("debug [compositor]: .ecproj written to {ecproj_path}");
            println!("{ecproj_path}");
            0
        }
        Err(err) => {
            eprintln!("debug [compositor] error: {err}");
            1
        }
    }
}

/// Stage 1 + 2 + 3 body: returns the `.ecproj` path; no stdout output.
fn run_compositor_stage(
    dependencies: &CliDependencyAggregate,
    input_path: &str,
    transport: Option<EffectcraftTransportConfig>,
) -> Result<String, String> {
    run_animator_stage(dependencies, input_path)?;

    eprintln!(
        "debug [compositor]: generating EffectCraft .ecproj for {}",
        display_path(input_path, 200)
    );
    let compositor = dependencies
        .compositor()
        .ok_or_else(|| "compositor aggregate not wired".to_string())?;
    let psd_path = std::path::PathBuf::from(input_path);
    let work_dir = work_dir_for_psd(&psd_path);
    // The flag wins; otherwise use the transport resolved at the composition
    // root (env warn-and-fallback already applied there).
    let config = transport.unwrap_or_else(|| dependencies.transport());
    let request =
        CompositorRequestVO::prepare_scene(psd_path, work_dir).with_effectcraft_transport(config);
    let response = compositor.execute(request).map_err(|err| err.to_string())?;
    let scene = response
        .into_scene()
        .ok_or_else(|| "no scene returned".to_string())?;
    Ok(scene.ecproj_path.to_string_lossy().into_owned())
}
