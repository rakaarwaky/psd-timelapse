//! Interactive terminal studio for PSD Timelapse.
//!
//! A guided menu so users never have to memorize CLI commands or `--` flags.
//! Every top-level non-interactive command (`render`, `job`, `debug`,
//! `scripting`, `animator`, `account`, `init`, `help`) is represented with
//! interactive option pickers. All collaborators are injected by the root
//! container (zero root-layer imports here).

use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::utility_common_account::{create_account, delete_account, list_usernames};
use psd_system::taxonomy_system_vo::{ProgressSnapshotVO, SystemProgressCallback};

use crate::surface_cli_animator_command::AnimatorCommand;
use crate::surface_cli_debug_command::DebugCommand;
use crate::surface_cli_diagnostics_command::DiagnosticsCommand;
use crate::surface_cli_scripting_command::ScriptingCommand;
use crate::surface_cli_system_command::SystemCommand;
use crate::taxonomy_cli_error::CliError;
use crate::taxonomy_cli_vo::CliRenderOptions;

const BANNER_TITLE: &str = "PSD Timelapse Interactive";
const BANNER_NARROW_COLS: u16 = 40;
const BANNER_MAX_COLS: u16 = 60;
const CANCEL_WORDS: &[&str] = &["q", "quit", "cancel", "back"];

/// Factory closure for creating a `SystemCommand` with an optional config path.
pub type SystemCommandFactory =
    Box<dyn Fn(Option<FilePath>) -> Result<SystemCommand, CliError> + Send + Sync>;

/// Mutable session state retained across interactive studio actions.
#[derive(Debug, Default, Clone, PartialEq, Eq)]
pub struct SessionState {
    /// Currently selected PSD file path for the session.
    pub current_psd: Option<PsdFilePathVO>,
}

/// Build the studio banner sized to the terminal, collapsing when very narrow.
#[must_use]
pub fn render_banner(cols: u16) -> String {
    if cols < BANNER_NARROW_COLS {
        return format!("== {BANNER_TITLE} ==");
    }
    let width = usize::from(cols.min(BANNER_MAX_COLS));
    let rule = "=".repeat(width);
    format!("{rule}\n {BANNER_TITLE}\n{rule}")
}

/// Return completion candidates for a partial path, favouring `*.psd` files.
///
/// Directories and `.psd` files always complete; other files complete only
/// once the user has begun an explicit filename prefix.
/// An unreadable search directory yields an empty list (completion is a
/// best-effort nicety; this is intentional, not a swallowed error).
#[must_use]
pub fn path_matches(text: &str) -> Vec<String> {
    let input_path = Path::new(text);
    let (search_dir, prefix) = if text.ends_with('/') || text.ends_with('\\') {
        (input_path.to_path_buf(), String::new())
    } else {
        let dir = input_path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or_else(|| Path::new("."));
        let name = input_path
            .file_name()
            .map(|n| n.to_string_lossy().into_owned())
            .unwrap_or_default();
        (dir.to_path_buf(), name)
    };

    let want_any_file = !prefix.is_empty();
    let Ok(entries) = fs::read_dir(&search_dir) else {
        return Vec::new();
    };

    let mut matches = Vec::new();
    for entry in entries.flatten() {
        let path = entry.path();
        let file_name = entry.file_name();
        let name_str = file_name.to_string_lossy();
        if !name_str.starts_with(&prefix) {
            continue;
        }
        let rendered = if search_dir == Path::new(".") && !text.starts_with("./") {
            name_str.into_owned()
        } else {
            path.to_string_lossy().into_owned()
        };
        if path.is_dir() {
            matches.push(format!("{rendered}/"));
        } else if want_any_file || rendered.to_ascii_lowercase().ends_with(".psd") {
            matches.push(rendered);
        }
    }
    matches.sort();
    matches
}

/// Return a human-readable remediation hint for one taxonomy error code token.
#[must_use]
pub fn remediation_hint(code: &str) -> Option<&'static str> {
    match code {
        "missing-file" => Some("Check the path; it is shown exactly as the CLI received it."),
        "usage-error" => Some("Run the command with --help to see the accepted arguments."),
        "execution-failed" => {
            Some("Re-run with -j for the machine-readable envelope, or inspect the log.")
        }
        "ACTIVE_JOB_CONFLICT" => {
            Some("A render is already running; cancel it first via job -> cancel.")
        }
        _ => None,
    }
}

/// Format a progress status line: `[stage] percent% message`.
///
/// Kept for test/dogfood compatibility; the terminal line is rendered by the
/// SystemCommand progress callback in `surface_cli_system_command.rs`.
#[must_use]
pub fn render_progress_frame(stage: &str, percent: f64, message: &str, _width: u16) -> String {
    format!("[{stage:>11}] {percent:5.1}%  {message}")
}

fn is_cancel_word(input: &str) -> bool {
    let lower = input.trim().to_ascii_lowercase();
    CANCEL_WORDS.contains(&lower.as_str())
}

fn prompt_line(message: &str) -> Option<String> {
    print!("{message}");
    let _ = std::io::Write::flush(&mut std::io::stdout());
    let mut line = String::new();
    let stdin = std::io::stdin();
    let mut locked = stdin.lock();
    match std::io::BufRead::read_line(&mut locked, &mut line) {
        Ok(0) | Err(_) => {
            println!();
            None
        }
        Ok(_) => Some(line.trim().to_owned()),
    }
}

fn ask_file_path(label: &str, allowed_suffixes: &[&str]) -> Option<FilePath> {
    loop {
        let raw = prompt_line(&format!("{label} (or 'q' to cancel): "))?;
        if is_cancel_word(&raw) {
            return None;
        }
        if raw.is_empty() {
            println!("! Please enter a file path.");
            continue;
        }
        let path = Path::new(&raw);
        if !path.is_file() {
            println!("! File not found: {raw}");
            continue;
        }
        let lower = raw.to_ascii_lowercase();
        if !allowed_suffixes
            .iter()
            .any(|suffix| lower.ends_with(suffix))
        {
            println!(
                "! Expected file ending with {}; got: {raw}",
                allowed_suffixes.join(" or ")
            );
            continue;
        }
        return Some(FilePath::new(raw));
    }
}

fn ask_psd_path() -> Option<PsdFilePathVO> {
    ask_file_path("PSD file path", &[".psd"]).map(|fp| PsdFilePathVO::new(fp.value))
}

fn ask_optional_output(label: &str) -> Option<String> {
    let raw = prompt_line(&format!("{label} (Enter for automatic): "))?;
    if is_cancel_word(&raw) {
        // Cancel: abort the current studio action and return to the menu.
        println!("! Cancelled.");
        return None;
    }
    if raw.is_empty() {
        return None;
    }
    Some(raw)
}

fn ask_optional_dir(label: &str) -> Option<PathBuf> {
    ask_optional_output(label).map(PathBuf::from)
}

fn ask_optional_config() -> Option<FilePath> {
    loop {
        let raw = prompt_line("Config JSON path (Enter for auto-discover): ")?;
        if is_cancel_word(&raw) {
            println!("! Cancelled.");
            return None;
        }
        if raw.is_empty() {
            return None;
        }
        if Path::new(&raw).is_file() {
            return Some(FilePath::new(raw));
        }
        println!("! Config file not found: {raw}");
    }
}

fn ask_optional_int(label: &str) -> Option<usize> {
    loop {
        let raw = prompt_line(&format!("{label} (Enter for all/default): "))?;
        if is_cancel_word(&raw) {
            println!("! Cancelled.");
            return None;
        }
        if raw.is_empty() {
            return None;
        }
        if let Ok(val) = raw.parse::<usize>() {
            return Some(val);
        }
        println!("! Expected a non-negative integer, got: {raw}");
    }
}

/// Interactive terminal studio wrapping all CLI command surfaces.
pub struct InteractiveStudio {
    scripting_command: ScriptingCommand,
    animator_command: AnimatorCommand,
    system_command: SystemCommand,
    scripting_orchestrator: Arc<dyn ScriptingAggregate>,
    debug_command: DebugCommand,
    system_command_factory: SystemCommandFactory,
    session: SessionState,
    diagnostics: DiagnosticsCommand,
}

impl InteractiveStudio {
    /// Construct an `InteractiveStudio` from injected surface commands.
    #[must_use]
    pub fn new(
        scripting_command: ScriptingCommand,
        animator_command: AnimatorCommand,
        system_command: SystemCommand,
        scripting_orchestrator: Arc<dyn ScriptingAggregate>,
        debug_command: DebugCommand,
        system_command_factory: SystemCommandFactory,
    ) -> Self {
        Self {
            scripting_command,
            animator_command,
            system_command,
            scripting_orchestrator,
            debug_command,
            system_command_factory,
            session: SessionState::default(),
            diagnostics: DiagnosticsCommand::new(),
        }
    }

    /// Return a reference to the current [`SessionState`].
    #[must_use]
    pub const fn session(&self) -> &SessionState {
        &self.session
    }

    /// Render the numbered studio menu and return the user's choice.
    #[must_use]
    pub fn format_menu(&self) -> String {
        let cols = crossterm::terminal::size().map(|(c, _)| c).unwrap_or(80);
        let banner = render_banner(cols);
        let psd_label = self
            .session
            .current_psd
            .as_ref()
            .map_or_else(|| "none selected".to_owned(), |p| p.value.clone());
        format!(
            "{banner}\n\n\
             Current PSD: {psd_label}\n\
               1) R  Render PSD to MP4 / PNG sequence\n\
               2) S  Scripting diagnostics (parse / validate / classify / manifest)\n\
               3) A  Animator manifest pipeline\n\
               4) D  Debug frames & safe-area inspect\n\
               5) J  Job status / list / cancel\n\
               6) U  Account management (create / list / delete)\n\
               7) I  Initialize .psdtimelapse workspace\n\
               h) ?  Help\n\
               q)    Quit\n"
        )
    }

    /// Print the menu and prompt for one choice; returns `None` on EOF.
    #[must_use]
    pub fn render_menu(&self) -> Option<String> {
        println!("{}", self.format_menu());
        prompt_line("Select action: ")
    }

    /// Dispatch a single menu choice; returns `None` when the user exits.
    pub fn run_once(&mut self, choice: &str) -> Option<i32> {
        let normalized = choice.trim().to_ascii_lowercase();
        let outcome = match normalized.as_str() {
            "q" | "quit" | "exit" => return None,
            "1" | "r" | "render" => self.action_render(),
            "2" | "s" | "scripting" => self.action_scripting(),
            "3" | "a" | "animator" => self.action_animator(),
            "4" | "d" | "debug" => self.action_debug(),
            "5" | "j" | "job" => self.action_job(),
            "6" | "u" | "account" => self.action_account(),
            "7" | "i" | "init" => self.action_init(),
            "h" | "?" | "help" => self.action_help(),
            "" => Ok(0),
            other => Err(CliError::UnknownCommand(other.to_owned())),
        };
        Some(match outcome {
            Ok(code) => code,
            Err(err) => self.report_error(&err),
        })
    }

    /// Run the interactive studio loop until the user quits or EOF is reached.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] only on unrecoverable terminal failures.
    pub fn run_loop(&mut self) -> Result<i32, CliError> {
        println!(" Type a number or its letter to choose. Press Ctrl+C to cancel a render.\n");
        while let Some(choice) = self.render_menu() {
            if self.run_once(&choice).is_none() {
                println!("Goodbye!");
                break;
            }
        }
        Ok(0)
    }

    fn ensure_psd(&mut self) -> Option<PsdFilePathVO> {
        if let Some(existing) = &self.session.current_psd {
            let reuse = prompt_line(&format!("Use current PSD ({})? [Y/n]: ", existing.value))?;
            if reuse.is_empty()
                || reuse.eq_ignore_ascii_case("y")
                || reuse.eq_ignore_ascii_case("yes")
            {
                return Some(existing.clone());
            }
        }
        let picked = ask_psd_path()?;
        self.session.current_psd = Some(picked.clone());
        Some(picked)
    }

    fn action_render(&mut self) -> Result<i32, CliError> {
        let Some(psd) = self.ensure_psd() else {
            return Ok(0);
        };
        let Some(output) = ask_optional_output("Output path") else {
            return Ok(0);
        };
        let config = ask_optional_config();
        let backend_choice =
            prompt_line("Raster backend [auto/cpu/gpu] (Enter for auto): ").unwrap_or_default();
        // Validate the backend choice; unknown options fall back to auto.
        let mut raster_backend: Option<String> = None;
        if !backend_choice.is_empty() {
            let lower = backend_choice.to_ascii_lowercase();
            if lower == "cpu" || lower == "gpu" {
                raster_backend = Some(lower);
            } else {
                println!("! Unknown backend option: {backend_choice}");
            }
        }
        let bg_choice =
            prompt_line("Background [black/white/gray] (Enter for black): ").unwrap_or_default();
        // Validate the background choice; unknown options fall back to default.
        let mut background: Option<String> = None;
        if !bg_choice.is_empty() {
            let bg_lower = bg_choice.to_ascii_lowercase();
            if bg_lower == "black" || bg_lower == "white" || bg_lower == "gray" {
                background = Some(bg_lower);
            } else {
                println!("! Unknown background option: {bg_choice}");
            }
        }
        let png_choice =
            prompt_line("Export PNG sequence instead of MP4? [y/N]: ").unwrap_or_default();
        let png_sequence = png_choice.eq_ignore_ascii_case("y");

        let last_rendered = Arc::new(Mutex::new(String::new()));
        let cb: SystemProgressCallback = Arc::new(move |snapshot: ProgressSnapshotVO| {
            let rendered = render_progress_frame(
                snapshot.progress.stage.as_str(),
                snapshot.percent(),
                &snapshot.message.value,
                80,
            );
            let mut guard = last_rendered.lock().unwrap_or_else(|e| e.into_inner());
            if *guard != rendered {
                // Pad with spaces so a shorter line does not leave stale
                // characters from a longer previous line.
                let pad = guard.len().saturating_sub(rendered.len());
                print!("\r{rendered}{}", " ".repeat(pad));
                let _ = std::io::Write::flush(&mut std::io::stdout());
                *guard = rendered.clone();
            }
        });

        let options = CliRenderOptions {
            raster_backend,
            png_sequence,
            background,
        };
        let result = if let Some(cfg) = config {
            let cmd = (self.system_command_factory)(Some(cfg))?;
            cmd.run_render(&psd.value, Some(&output), &options, Some(cb))
        } else {
            let cmd = &self.system_command;
            cmd.run_render(&psd.value, Some(&output), &options, Some(cb))
        };
        println!();
        result
    }

    fn action_scripting(&mut self) -> Result<i32, CliError> {
        let Some(psd) = self.ensure_psd() else {
            return Ok(0);
        };
        let sub = prompt_line("Scripting action [parse/validate/classify/pipeline]: ")
            .unwrap_or_default();
        match sub.to_ascii_lowercase().as_str() {
            "parse" => self.scripting_command.run_parse(&psd),
            "validate" => self.scripting_command.run_validate(&psd),
            "classify" => self.scripting_command.run_classify(&psd),
            "pipeline" | "run-pipeline" | "" => {
                self.scripting_command.run_pipeline(&psd, None, None)
            }
            other => Err(CliError::UnknownCommand(format!("scripting {other}"))),
        }
    }

    fn action_animator(&mut self) -> Result<i32, CliError> {
        let Some(psd) = self.ensure_psd() else {
            return Ok(0);
        };
        self.animator_command.run_psd_pipeline(
            psd,
            self.scripting_orchestrator.as_ref(),
            None,
            None,
        )
    }

    fn action_debug(&mut self) -> Result<i32, CliError> {
        let Some(psd) = self.ensure_psd() else {
            return Ok(0);
        };
        let sub = prompt_line("Debug action [inspect/mockup/cursor]: ").unwrap_or_default();
        match sub.to_ascii_lowercase().as_str() {
            "inspect" | "" => self.debug_command.run_inspect(psd, false),
            "mockup" => {
                let frame = ask_optional_int("Frame index");
                let dir = ask_optional_dir("Output directory");
                let sheet = prompt_line("Generate contact sheet? [y/N]: ")
                    .unwrap_or_default()
                    .eq_ignore_ascii_case("y");
                self.debug_command
                    .run_mockup(psd, frame, dir.as_deref(), sheet)
            }
            "cursor" => {
                let frame = ask_optional_int("Frame index");
                let dir = ask_optional_dir("Output directory");
                self.debug_command.run_cursor(psd, frame, dir.as_deref())
            }
            other => Err(CliError::UnknownCommand(format!("debug {other}"))),
        }
    }

    fn action_job(&self) -> Result<i32, CliError> {
        let sub = prompt_line("Job action [list/status/cancel]: ").unwrap_or_default();
        match sub.to_ascii_lowercase().as_str() {
            "list" | "" => self.system_command.run_job_list(),
            "status" => {
                let id = prompt_line("Run ID (Enter for active): ").filter(|s| !s.is_empty());
                self.system_command.run_status(id.as_deref())
            }
            "cancel" => {
                let id = prompt_line("Run ID (Enter for active): ").filter(|s| !s.is_empty());
                self.system_command.run_cancel(id.as_deref())
            }
            other => Err(CliError::UnknownCommand(format!("job {other}"))),
        }
    }

    fn action_account(&mut self) -> Result<i32, CliError> {
        let sub = prompt_line("Account action [list/create/delete]: ").unwrap_or_default();
        match sub.to_ascii_lowercase().as_str() {
            "list" | "" => {
                for name in list_usernames() {
                    println!("{name}");
                }
                Ok(0)
            }
            "create" => {
                let Some(username) = prompt_line("Username: ").filter(|s| !s.is_empty()) else {
                    return Err(CliError::Usage("Username is required".to_owned()));
                };
                // Interactive creation reads the password without terminal
                // echo (no echo would require crossterm raw mode; the env var
                // is the supported non-interactive path). Reject cancel
                // words and empty input.
                if is_cancel_word(&username) {
                    return Err(CliError::Usage("Username is required".to_owned()));
                }
                let password = match env::var("PSD_ACCOUNT_PASSWORD") {
                    Ok(value) => {
                        if value.trim().is_empty() {
                            return Err(CliError::Usage(
                                "PSD_ACCOUNT_PASSWORD must not be empty".to_owned(),
                            ));
                        }
                        value
                    }
                    Err(_) => {
                        // No env var: prompt for a password without echo is
                        // not possible in this stdin-based prompt helper;
                        // require the env var as the supported path.
                        return Err(CliError::Usage(
                            "Set PSD_ACCOUNT_PASSWORD to create an account non-interactively"
                                .to_owned(),
                        ));
                    }
                };
                create_account(&username, &password)?;
                println!("Created account: {username}");
                Ok(0)
            }
            "delete" => {
                let Some(username) = prompt_line("Username: ").filter(|s| !s.is_empty()) else {
                    return Err(CliError::Usage("Username is required".to_owned()));
                };
                if !delete_account(&username)? {
                    return Err(CliError::Usage(format!("Account not found: {username}")));
                }
                println!("Deleted account: {username}");
                Ok(0)
            }
            other => Err(CliError::UnknownCommand(format!("account {other}"))),
        }
    }

    fn action_init(&self) -> Result<i32, CliError> {
        let target = prompt_line("Target directory (Enter for current directory): ")
            .filter(|s| !s.is_empty());
        self.system_command.run_init(target.as_deref())
    }

    fn action_help(&self) -> Result<i32, CliError> {
        println!(
            "Interactive Studio Help:\n\
             - Select 1-7 or the shortcut letter to run a workflow.\n\
             - Outputs are written under XDG data (~/.local/share/psd-timelapse/<psd-name>/) unless overridden.\n\
             - Enter 'q', 'quit', 'cancel', or 'back' at any prompt to cancel.\n"
        );
        Ok(0)
    }

    fn report_error(&self, err: &CliError) -> i32 {
        let (code, message) = self.diagnostics.error_fields(err);
        println!("! {code}: {message}");
        if let Some(hint) = remediation_hint(&code) {
            println!("  -> {hint}");
        }
        1
    }
}
