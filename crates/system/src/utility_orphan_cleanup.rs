//! Best-effort cleanup of orphaned run folders under the XDG data directory.
//!
//! An *orphan* run folder is a real directory (not a symlink) matching
//! `<stem>-<timestamp>` (either legacy `SS-MM-HH-dd-mm-YYYY` or ISO-like
//! `YYYY-MM-DD_HHhMMmSSs`), older than the cross-process age guard, containing
//! no `*.mp4` file anywhere inside it, and holding no evidence record of a
//! completed render.

use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use chrono::NaiveDateTime;
use psd_shared::taxonomy_logging_constant::LOGGER_NAME;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_shared::taxonomy_transport_constant::RUN_FOLDER_TIMESTAMP_FORMAT;
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use serde_json::Value;

use crate::taxonomy_system_constant::{TERMINAL_STAGE_VALUES, VENV_SWEEP_SKIP_NAME};
use crate::taxonomy_system_vo::{ListRunsItemVO, Timestamp};

/// Cross-process safety guard: 2x the default whole-run budget (36000 s).
const MIN_ORPHAN_AGE_SECONDS: f64 = 36_000.0;

/// Return `true` when `name` matches `<non-empty-stem>-<timestamp>`.
#[must_use]
pub fn matches_run_folder_pattern(name: &str) -> bool {
    // Both legacy `SS-MM-HH-DD-MM-YYYY` (19 bytes) and `YYYY-MM-DD_HHhMMmSSs` (20 bytes)
    // require a non-empty stem before `-`.
    let bytes = name.as_bytes();
    if bytes.len() > 21 && bytes[bytes.len() - 21] == b'-' {
        let tail = &bytes[bytes.len() - 20..];
        if is_iso_run_timestamp(tail) {
            return true;
        }
    }
    if bytes.len() > 20 && bytes[bytes.len() - 20] == b'-' {
        let tail = &bytes[bytes.len() - 19..];
        if is_legacy_run_timestamp(tail) {
            return true;
        }
    }
    false
}

fn is_legacy_run_timestamp(b: &[u8]) -> bool {
    // DD-DD-DD-DD-DD-DDDD
    b.len() == 19
        && b[0].is_ascii_digit()
        && b[1].is_ascii_digit()
        && b[2] == b'-'
        && b[3].is_ascii_digit()
        && b[4].is_ascii_digit()
        && b[5] == b'-'
        && b[6].is_ascii_digit()
        && b[7].is_ascii_digit()
        && b[8] == b'-'
        && b[9].is_ascii_digit()
        && b[10].is_ascii_digit()
        && b[11] == b'-'
        && b[12].is_ascii_digit()
        && b[13].is_ascii_digit()
        && b[14] == b'-'
        && b[15..19].iter().all(u8::is_ascii_digit)
}

fn is_iso_run_timestamp(b: &[u8]) -> bool {
    // DDDD-DD-DD_DDhDDmDDs
    b.len() == 20
        && b[0..4].iter().all(u8::is_ascii_digit)
        && b[4] == b'-'
        && b[5].is_ascii_digit()
        && b[6].is_ascii_digit()
        && b[7] == b'-'
        && b[8].is_ascii_digit()
        && b[9].is_ascii_digit()
        && b[10] == b'_'
        && b[11].is_ascii_digit()
        && b[12].is_ascii_digit()
        && b[13] == b'h'
        && b[14].is_ascii_digit()
        && b[15].is_ascii_digit()
        && b[16] == b'm'
        && b[17].is_ascii_digit()
        && b[18].is_ascii_digit()
        && b[19] == b's'
}

fn looks_recently_active(path: &Path) -> bool {
    let mut newest: Option<SystemTime> = None;
    let log_dir = path.join("log");
    if log_dir.is_dir() {
        let Ok(entries) = fs::read_dir(&log_dir) else {
            return true;
        };
        for entry in entries {
            let Ok(entry) = entry else {
                return true;
            };
            let p = entry.path();
            if p.extension().and_then(|e| e.to_str()) != Some("jsonl") {
                continue;
            }
            let Ok(meta) = entry.metadata() else {
                return true;
            };
            let Ok(mtime) = meta.modified() else {
                return true;
            };
            if newest.is_none_or(|prev| mtime > prev) {
                newest = Some(mtime);
            }
        }
    }
    let anchor = match newest {
        Some(t) => t,
        None => {
            let Ok(meta) = fs::metadata(path) else {
                return true;
            };
            let Ok(mtime) = meta.modified() else {
                return true;
            };
            mtime
        }
    };
    let Ok(age) = SystemTime::now().duration_since(anchor) else {
        return true;
    };
    age.as_secs_f64() < MIN_ORPHAN_AGE_SECONDS
}

fn contains_mp4_recursive(root: &Path) -> std::io::Result<bool> {
    let mut stack: Vec<PathBuf> = vec![root.to_path_buf()];
    while let Some(dir) = stack.pop() {
        for entry_res in fs::read_dir(&dir)? {
            let entry = entry_res?;
            let path = entry.path();
            let file_type = entry.file_type()?;
            if file_type.is_dir() {
                stack.push(path);
            } else if path
                .extension()
                .and_then(|ext| ext.to_str())
                .is_some_and(|ext| ext.eq_ignore_ascii_case("mp4"))
            {
                return Ok(true);
            }
        }
    }
    Ok(false)
}

fn records_completed_run(log_dir: &Path) -> std::io::Result<bool> {
    if !log_dir.is_dir() {
        return Ok(false);
    }
    let completed = PipelineStage::Completed.as_str();
    let marker = format!("\"{completed}\"");
    let mut files: Vec<PathBuf> = Vec::new();
    for entry_res in fs::read_dir(log_dir)? {
        let entry = entry_res?;
        let p = entry.path();
        if p.extension().and_then(|e| e.to_str()) == Some("jsonl") {
            files.push(p);
        }
    }
    files.sort();
    for evidence in files {
        let raw = fs::read_to_string(&evidence)?;
        for line in raw.lines() {
            if !line.contains(&marker) {
                continue;
            }
            let Ok(Value::Object(map)) = serde_json::from_str::<Value>(line) else {
                continue;
            };
            if map.get("status").and_then(Value::as_str) == Some(completed) {
                return Ok(true);
            }
        }
    }
    Ok(false)
}

/// Return `true` if `path` is an orphan run folder safe to prune.
#[must_use]
pub fn is_orphan_run_dir(path: &Path) -> bool {
    let Ok(sym_meta) = fs::symlink_metadata(path) else {
        return false;
    };
    if sym_meta.file_type().is_symlink() || !sym_meta.is_dir() {
        return false;
    }
    let Some(name) = path.file_name().and_then(|n| n.to_str()) else {
        return false;
    };
    if !matches_run_folder_pattern(name) {
        return false;
    }
    if looks_recently_active(path) {
        return false;
    }
    match contains_mp4_recursive(path) {
        Ok(true) => return false,
        Ok(false) => {}
        Err(exc) => {
            tracing::warn!(
                target: LOGGER_NAME,
                path = %path.display(),
                error = %exc,
                "CLEANUP_FAILED: cannot inspect orphan run folder"
            );
            return false;
        }
    }
    match records_completed_run(&path.join("log")) {
        Ok(completed) => !completed,
        Err(exc) => {
            tracing::warn!(
                target: LOGGER_NAME,
                path = %path.display(),
                error = %exc,
                "CLEANUP_FAILED: cannot inspect orphan run folder evidence"
            );
            false
        }
    }
}

/// Delete orphan run folders under `data_dir` (or `XDGPaths::data_dir()`) and return the count removed.
#[must_use]
pub fn prune_orphan_runs(data_dir: Option<&Path>) -> usize {
    let default_root = XDGPaths::data_dir();
    let root = data_dir.unwrap_or(&default_root);
    if !root.is_dir() {
        return 0;
    }
    let Ok(entries) = fs::read_dir(root) else {
        return 0;
    };
    let mut removed = 0usize;
    for entry in entries.flatten() {
        let child = entry.path();
        if child
            .file_name()
            .and_then(|n| n.to_str())
            .is_some_and(|n| n == VENV_SWEEP_SKIP_NAME)
        {
            continue;
        }
        if fs::symlink_metadata(&child).is_ok_and(|m| m.file_type().is_symlink()) {
            continue;
        }
        if is_orphan_run_dir(&child) {
            match fs::remove_dir_all(&child) {
                Ok(()) => removed += 1,
                Err(exc) => {
                    tracing::error!(
                        target: LOGGER_NAME,
                        path = %child.display(),
                        error = %exc,
                        "CLEANUP_FAILED: orphan run folder could not be removed"
                    );
                }
            }
        }
    }
    removed
}

/// Scan on-disk JSONL evidence files under `XDGPaths::data_dir()` for terminal runs, newest first.
#[must_use]
pub fn scan_terminal_runs() -> Vec<ListRunsItemVO> {
    let root = XDGPaths::data_dir();
    if !root.is_dir() {
        return Vec::new();
    }
    let Ok(entries) = fs::read_dir(&root) else {
        return Vec::new();
    };
    let mut items: Vec<(f64, ListRunsItemVO)> = Vec::new();
    for entry in entries.flatten() {
        let dir_path = entry.path();
        if !dir_path.is_dir() {
            continue;
        }
        let log_dir = dir_path.join("log");
        if !log_dir.is_dir() {
            continue;
        }
        let dir_name = dir_path
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or_default();
        let input_path = input_path_from_run_dir(dir_name);
        let Ok(log_entries) = fs::read_dir(&log_dir) else {
            continue;
        };
        for log_entry in log_entries.flatten() {
            let record_file = log_entry.path();
            if record_file.extension().and_then(|e| e.to_str()) != Some("jsonl") {
                continue;
            }
            let Some((state, duration_s)) = terminal_record(&record_file) else {
                continue;
            };
            let Ok(meta) = record_file.metadata() else {
                continue;
            };
            let Ok(modified) = meta.modified() else {
                continue;
            };
            let Ok(dur) = modified.duration_since(UNIX_EPOCH) else {
                continue;
            };
            let mtime = dur.as_secs_f64();
            let run_id = record_file
                .file_stem()
                .and_then(|s| s.to_str())
                .unwrap_or_default()
                .to_owned();
            items.push((
                mtime,
                ListRunsItemVO {
                    run_id,
                    state,
                    input_path: input_path.clone(),
                    duration_s,
                    started_at: Some(Timestamp::from_epoch_seconds(mtime)),
                },
            ));
        }
    }
    items.sort_by(|a, b| b.0.total_cmp(&a.0));
    items.into_iter().map(|(_, item)| item).collect()
}

fn terminal_record(record_file: &Path) -> Option<(String, Option<f64>)> {
    let raw = fs::read_to_string(record_file).ok()?;
    let mut terminal_status: Option<String> = None;
    let mut terminal_duration: Option<f64> = None;
    for line in raw.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let Ok(Value::Object(map)) = serde_json::from_str::<Value>(trimmed) else {
            continue;
        };
        if let Some(status) = map.get("status").and_then(Value::as_str)
            && TERMINAL_STAGE_VALUES.contains(&status)
        {
            terminal_status = Some(status.to_owned());
            terminal_duration = map.get("duration").and_then(Value::as_f64);
        }
    }
    terminal_status.map(|status| (status, terminal_duration))
}

fn input_path_from_run_dir(name: &str) -> String {
    let ts_width = 20;
    if name.len() <= ts_width + 1 {
        return "unknown".to_owned();
    }
    let split_at = name.len() - ts_width - 1;
    let bytes = name.as_bytes();
    if bytes[split_at] != b'-' {
        return "unknown".to_owned();
    }
    let head = &name[..split_at];
    let tail = &name[split_at + 1..];
    if head.is_empty() {
        return "unknown".to_owned();
    }
    if NaiveDateTime::parse_from_str(tail, RUN_FOLDER_TIMESTAMP_FORMAT).is_ok() {
        format!("{head}.psd")
    } else {
        "unknown".to_owned()
    }
}
