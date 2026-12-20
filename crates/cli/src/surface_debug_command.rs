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

/// Parsed debug subcommand.
#[derive(Debug, Clone)]
enum DebugVerb {
    /// Run scripting stage only.
    Scripting { input_path: String },
    /// Run scripting + animator sequentially.
    Animator { input_path: String },
    /// Run scripting + animator + compositor sequentially.
    Compositor {
        input_path: String,
        /// `--effectcraft-transport <value>` (compositor only, plan d77e51ff PR7).
        transport: Option<String>,
    },
}

/// Parse `debug` args: `<scripting|animator|compositor> <input.psd> [--effectcraft-transport <value>]`.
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

/// Parse `--effectcraft-transport <value>` from the args that follow
/// the verb + input path.
///
/// Returns `None` when the flag is absent; `Err` when present without a
/// value. The value itself is NOT validated here — it flows through
/// `EffectcraftSession::resolve_transport_cli`, which is the single
/// source of truth for parse + fallback semantics (plan d77e51ff PR7).
fn parse_effectcraft_transport_arg(
    args: &[&str],
    verb: &str,
    input_path: &str,
) -> Result<Option<String>, String> {
    // Skip the verb and input path; look at the remaining args.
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
    let _ = input_path; // keep for future use
    Ok(Some(value.to_string()))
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
    let output_path = ManifestPathVO::new(
        std::path::Path::new(input_path)
            .with_extension("manifest.json")
            .to_string_lossy()
            .into_owned(),
    );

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
/// writes `animator-manifest.json`, `camera-manifest.json`, `brush-manifest.json`,
/// and `drag-manifest.json` into a debug directory next to the input PSD.
fn debug_animator(input_path: &str) -> i32 {
    if let code @ 1 = debug_scripting(input_path) {
        return code;
    }

    eprintln!(
        "debug [animator]: generating camera/brush/drag manifests for {}",
        display_path(input_path)
    );
    let container = AnimatorContainer::new();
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
            let files = [
                work_dir.join("animator-manifest.json"),
                work_dir.join("camera-manifest.json"),
                work_dir.join("brush-manifest.json"),
                work_dir.join("drag-manifest.json"),
            ];
            eprintln!("debug [animator]: wrote:");
            for file in &files {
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
fn debug_compositor(input_path: &str, transport: Option<&str>) -> i32 {
    if let code @ 1 = debug_animator(input_path) {
        return code;
    }

    eprintln!("debug [compositor]: generating EffectCraft .ecproj for {input_path}");
    let scripting_container = ScriptingContainer::new();
    let animator_container = AnimatorContainer::new();

    let compositor_container = psd_compositor::CompositorContainer::new().with_aggregates(
        std::sync::Arc::new(scripting_container.into_orchestrator())
            as std::sync::Arc<dyn psd_scripting::ScriptingAggregate>,
        std::sync::Arc::new(animator_container.into_orchestrator())
            as std::sync::Arc<dyn psd_animator::AnimatorAggregate>,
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
                psd_path,
                work_dir,
            );
            let request = match transport {
                Some(value) => match EffectcraftTransportConfig::parse_cli_value(value, false) {
                    Ok(config) => request.with_effectcraft_transport(config),
                    Err(_) => {
                        eprintln!(
                            "debug [compositor] error: unrecognized --effectcraft-transport value {value:?}"
                        );
                        return 1;
                    }
                },
                None => request,
            };

            match orchestrator.execute(request) {
                Ok(response) => {
                    if let Some(scene) = response.scene {
                        eprintln!(
                            "debug [compositor]: .ecproj written to {}",
                            scene.ecproj_path.display()
                        );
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
