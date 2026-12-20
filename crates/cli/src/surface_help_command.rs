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
           debug scripting  <input.psd>    run scripting stage (manifest)\n\
           debug animator   <input.psd>    run scripting + animator (camera/brush/drag manifests)\n\
           debug compositor <input.psd> [--effectcraft-transport <subprocess|mcp-stdio|bridge-tcp|fake>]\n\
                                           run scripting + animator + compositor (.ecproj)\n\
           help                            show this help"
    );
    0
}
