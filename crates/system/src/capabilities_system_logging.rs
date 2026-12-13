//! App logging capability: the rotating file log behind `ISystemLoggingProtocol`.
//!
//! Writes records to `XDGPaths::state_dir()/psd-timelapse.log` (or an explicit
//! test path) via `tracing-appender`, never attaches a stdout/stderr stream, and
//! degrades silently when the log destination is unwritable or disabled via
//! `PSD_TL_LOG_FILE=0`.

use std::env;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::sync::atomic::{AtomicUsize, Ordering};

use chrono::Local;
use psd_shared::taxonomy_logging_constant::{
    DEFAULT_LOG_LEVEL, LOG_FILE_BACKUP_COUNT, LOG_FILE_DISABLED_VALUE, LOG_FILE_ENV_VAR,
    LOG_FILE_NAME, LOG_LEVEL_ENV_VAR, LOGGER_NAME, VALID_LOG_LEVELS,
};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use tracing_appender::rolling::{RollingFileAppender, Rotation};

use crate::contract_system_protocol::ISystemLoggingProtocol;

// ─── Block 1: Module Declaration ────────────────────────────────────────────────────

/// Severity threshold matching `PSD_TL_LOG_LEVEL`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum LogLevel {
    Debug = 10,
    Info = 20,
    Warning = 30,
    Error = 40,
    Critical = 50,
}

/// Rotating-file app logger implementing `ISystemLoggingProtocol`.
pub struct CapabilitiesSystemLogging {
    name: String,
    min_level: LogLevel,
    appender: Option<Mutex<RollingFileAppender>>,
    emit_failures: AtomicUsize,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────────────

impl ISystemLoggingProtocol for CapabilitiesSystemLogging {
    fn debug(&self, message: &str) {
        self.emit(LogLevel::Debug, message);
    }

    fn info(&self, message: &str) {
        self.emit(LogLevel::Info, message);
    }

    fn warning(&self, message: &str) {
        self.emit(LogLevel::Warning, message);
    }

    fn error(&self, message: &str) {
        self.emit(LogLevel::Error, message);
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────────────

impl std::fmt::Debug for CapabilitiesSystemLogging {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("CapabilitiesSystemLogging")
            .field("name", &self.name)
            .field("min_level", &self.min_level)
            .field("enabled", &self.appender.is_some())
            .field("emit_failures", &self.emit_failures.load(Ordering::Relaxed))
            .finish()
    }
}

impl Default for CapabilitiesSystemLogging {
    fn default() -> Self {
        Self::new(LOGGER_NAME, None, LOG_FILE_BACKUP_COUNT)
    }
}

impl CapabilitiesSystemLogging {
    /// Construct a rotating file logger, degrading to a no-op if disabled or unwritable.
    #[must_use]
    pub fn new(name: impl Into<String>, log_file: Option<&Path>, backup_count: usize) -> Self {
        let min_level = LogLevel::from_env();
        let appender = Self::build_appender(log_file, backup_count).map(Mutex::new);
        Self {
            name: name.into(),
            min_level,
            appender,
            emit_failures: AtomicUsize::new(0),
        }
    }

    /// Return the number of dropped log writes caused by I/O failures.
    #[must_use]
    pub fn emit_failures(&self) -> usize {
        self.emit_failures.load(Ordering::Relaxed)
    }

    fn build_appender(log_file: Option<&Path>, backup_count: usize) -> Option<RollingFileAppender> {
        if !file_logging_enabled() {
            return None;
        }
        let target = log_file.map_or_else(log_file_path, Path::to_path_buf);
        let parent = target.parent().unwrap_or_else(|| Path::new("."));
        if fs::create_dir_all(parent).is_err() {
            return None;
        }
        let file_name = target
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or(LOG_FILE_NAME);
        RollingFileAppender::builder()
            .rotation(Rotation::DAILY)
            .max_log_files(backup_count.max(1))
            .filename_prefix(file_name)
            .build(parent)
            .ok()
    }

    fn emit(&self, level: LogLevel, message: &str) {
        if level < self.min_level {
            return;
        }
        let Some(lock) = &self.appender else {
            return;
        };
        let ts = Local::now().format("%Y-%m-%d %H:%M:%S,%3f");
        let line = format!("{ts} {} {} {message}\n", level.as_str(), self.name);
        let mut guard = match lock.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        if guard.write_all(line.as_bytes()).is_err() || guard.flush().is_err() {
            self.emit_failures.fetch_add(1, Ordering::Relaxed);
        }
    }
}

impl LogLevel {
    fn from_env() -> Self {
        let raw = env::var(LOG_LEVEL_ENV_VAR)
            .unwrap_or_else(|_| DEFAULT_LOG_LEVEL.to_owned())
            .trim()
            .to_ascii_uppercase();
        if !VALID_LOG_LEVELS.contains(&raw.as_str()) {
            return Self::Info;
        }
        match raw.as_str() {
            "DEBUG" => Self::Debug,
            "WARNING" => Self::Warning,
            "ERROR" => Self::Error,
            "CRITICAL" => Self::Critical,
            _ => Self::Info,
        }
    }

    const fn as_str(self) -> &'static str {
        match self {
            Self::Debug => "DEBUG",
            Self::Info => "INFO",
            Self::Warning => "WARNING",
            Self::Error => "ERROR",
            Self::Critical => "CRITICAL",
        }
    }
}

/// Return the app-level rotating log path under the XDG state dir.
#[must_use]
pub fn log_file_path() -> PathBuf {
    XDGPaths::state_dir().join(LOG_FILE_NAME)
}

/// Return `true` unless `PSD_TL_LOG_FILE=0` disables file logging.
#[must_use]
pub fn file_logging_enabled() -> bool {
    env::var(LOG_FILE_ENV_VAR).unwrap_or_else(|_| "1".to_owned()) != LOG_FILE_DISABLED_VALUE
}
