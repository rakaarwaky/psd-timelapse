//! `psd-cli` — Help command surface.
//!
//! AES406 Smart surface: renders the standard terminal help. No business logic.

/// Run the `help` command and render the usage help to stderr.
#[must_use]
pub fn run_help() -> i32 {
    eprintln!(
        "usage: psd-timelapse <command> [options]\n\n\
         commands:\n\
           job <run|list|status|cancel>    job management\n\
           init                            prepare workspace (.gitignore + .psd symlink)\n\
           debug <verb> <input>            debug: scripting-manifest | animator-camera-brush-manifest | compose-ecproj\n\
           help                            show this help"
    );
    0
}
