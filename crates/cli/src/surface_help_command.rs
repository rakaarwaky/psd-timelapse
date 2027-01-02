//! `psd-cli` — Help command surface.
//!
//! AES406 Smart surface: renders the standard terminal help. No business logic.

/// Run the `help` command and render the usage help to stderr.
#[must_use]
pub fn run_help() -> i32 {
    eprintln!(concat!(
        "usage: psd-timelapse <command> [options]\n\n",
        "commands:\n",
        "  job <run|render|list|status|cancel>    job management (render supports --format mp4|png-sequence or --frame N)\n",
        "  init                                   prepare workspace (.gitignore + .psd symlink)\n",
        "  tui                                    interactive screen for jobs, pipeline, and workspace\n",
        "  debug scripting  <input.psd>           run scripting stage (manifest)\n",
        "  debug animator   <input.psd>           run scripting + animator (camera/brush/drag manifests)\n",
        "  debug compositor <input.psd> [--effectcraft-transport <mcp-stdio|fake>]\n",
        "                                         run scripting + animator + compositor (.ecproj)\n",
        "  debug render     <input.psd> --frame N   render single frame as PNG in .debug/<stem>/frame-NNNNN.png\n",
        "  help                                   show this help\n\n",
        "Run 'psd-timelapse job <subcommand> --help' for subcommand options (e.g. --format mp4|png-sequence).",
    ));
    0
}
