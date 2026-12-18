//! `psd-cli` — Debug command surface.
//!
//! AES406 Smart surface: maps `debug` args to various debug requests
//! (scripting manifest, animator camera/brush, compositor .ecproj), delegates
//! to respective aggregates, renders results to stderr. No business logic.

use crate::taxonomy_cli_error::CliError;

/// Run the `debug` subcommand tree and render results to stderr.
pub fn run_debug(args: &[String]) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    match parse_debug_args(&as_str) {
        Ok(debug_verb) => {
            render_debug_response(debug_verb);
            0
        }
        Err(err) => {
            eprintln!("usage error: {err}");
            1
        }
    }
}

/// Debug subcommand verbs.
#[derive(Debug, Clone)]
enum DebugVerb {
    ScriptingManifest { input_path: String },
    AnimatorCameraBrushManifest { input_path: String },
    ComposeEcproj { input_path: String },
}

impl DebugVerb {
    fn to_request(self) -> Result<String, CliError> {
        Ok(match self {
            DebugVerb::ScriptingManifest { input_path } => format!(
                "scripting_manifest:{}",
                input_path
            ),
            DebugVerb::AnimatorCameraBrushManifest { input_path } => {
                format!("animator_camera_brush_manifest:{}", input_path)
            }
            DebugVerb::ComposeEcproj { input_path } => {
                format!("compose_ecproj:{}", input_path)
            }
        })
    }
}

/// Parse debug args.
fn parse_debug_args(args: &[&str]) -> Result<DebugVerb, CliError> {
    if args.is_empty() {
        return Err(CliError::MissingVerb);
    }
    let verb = match args[0] {
        "scripting-manifest" => {
            let path = args.get(1).cloned().ok_or(CliError::MissingInputPath)?;
            DebugVerb::ScriptingManifest { input_path: path }
        }
        "animator-camera-brush-manifest" => {
            let path = args.get(1).cloned().ok_or(CliError::MissingInputPath)?;
            DebugVerb::AnimatorCameraBrushManifest { input_path: path }
        }
        "compose-ecproj" => {
            let path = args.get(1).cloned().ok_or(CliError::MissingInputPath)?;
            DebugVerb::ComposeEcproj { input_path: path }
        }
        unknown => return Err(CliError::UnknownVerb(unknown.to_owned())),
    };
    verb.to_request()
}

/// Render debug response (prints human-readable output to stderr).
fn render_debug_response(verb: DebugVerb) {
    eprintln!("debug {:?}", verb);
}
