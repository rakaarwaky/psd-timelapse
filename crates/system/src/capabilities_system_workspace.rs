//! Local filesystem capability for System run workspaces and cleanup.

use std::collections::BTreeSet;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

use chrono::Local;
use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_logging_constant::LOGGER_NAME;
use psd_shared::taxonomy_transport_constant::RUN_FOLDER_TIMESTAMP_FORMAT;
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;

use crate::contract_system_protocol::ISystemWorkspaceProtocol;
use crate::taxonomy_system_constant::{SUPPORTED_INPUT_SUFFIX, VENV_LINK_NAME, WORKSPACE_DIR_NAME};
use crate::taxonomy_system_error::SystemDomainError;
use crate::taxonomy_system_vo::{
    RenderRequestVO, RunPathsVO, SystemConfigVO, ToggleVO, WorkspaceInitResult,
};
use crate::utility_orphan_cleanup::prune_orphan_runs;

// ─── Block 1: Module Declaration ────────────────────────────────────────────────────

/// Validate local PSD input and manage one isolated run directory.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesSystemWorkspace;

// ─── Block 2: Module Contract ───────────────────────────────────────────────────────

impl ISystemWorkspaceProtocol for CapabilitiesSystemWorkspace {
    fn validate_input(&self, request: &RenderRequestVO) -> Result<ToggleVO, SystemDomainError> {
        let input_path = expand_tilde(&request.input_path.value);
        if !input_path.is_file() {
            return Err(SystemDomainError::InputNotFound(format!(
                "PSD input not found: {}",
                input_path.display()
            )));
        }
        let has_psd_ext = input_path
            .extension()
            .and_then(|ext| ext.to_str())
            .is_some_and(|ext| format!(".{}", ext.to_ascii_lowercase()) == SUPPORTED_INPUT_SUFFIX);
        if !has_psd_ext {
            return Err(SystemDomainError::Validation(format!(
                "Unsupported PSD extension: {}",
                input_path.display()
            )));
        }
        Ok(ToggleVO::new(true))
    }

    fn prepare(
        &self,
        run_id: Uuid,
        request: &RenderRequestVO,
        config: &SystemConfigVO,
    ) -> Result<RunPathsVO, SystemDomainError> {
        let mut roots = BTreeSet::new();
        roots.insert(XDGPaths::data_dir());
        let out_root = expand_tilde(&config.output_dir.value);
        roots.insert(fs::canonicalize(&out_root).unwrap_or(out_root));
        let ws_root = expand_tilde(&config.workspace_dir.value);
        roots.insert(fs::canonicalize(&ws_root).unwrap_or(ws_root));
        for root in roots {
            let _ = prune_orphan_runs(Some(&root));
        }

        let input_path = Path::new(&request.input_path.value);
        let psd_stem = input_path
            .file_stem()
            .and_then(|s| s.to_str())
            .filter(|s| !s.is_empty())
            .unwrap_or("render");
        let timestamp = Local::now().format(RUN_FOLDER_TIMESTAMP_FORMAT).to_string();
        let run_dir = Self::run_dir(&config.output_dir, psd_stem, &timestamp);

        let workspace_dir = Self::run_dir(&config.workspace_dir, psd_stem, &timestamp);
        let workspace_path = workspace_dir.join("manifest");
        fs::create_dir_all(&workspace_path).map_err(|err| {
            SystemDomainError::Io(format!(
                "failed to create workspace dir {}: {err}",
                workspace_path.display()
            ))
        })?;

        let output_path = match &request.output_path {
            None => {
                if request.png_sequence {
                    let dir = run_dir.join(format!("{psd_stem}_frames"));
                    fs::create_dir_all(&dir).map_err(|err| {
                        SystemDomainError::Io(format!(
                            "failed to create output frames dir {}: {err}",
                            dir.display()
                        ))
                    })?;
                    dir
                } else {
                    let file = run_dir.join(format!("{psd_stem}.mp4"));
                    if let Some(parent) = file.parent() {
                        fs::create_dir_all(parent).map_err(|err| {
                            SystemDomainError::Io(format!(
                                "failed to create output parent dir {}: {err}",
                                parent.display()
                            ))
                        })?;
                    }
                    file
                }
            }
            Some(explicit) => {
                let p = expand_tilde(&explicit.value);
                if request.png_sequence {
                    fs::create_dir_all(&p).map_err(|err| {
                        SystemDomainError::Io(format!(
                            "failed to create output frames dir {}: {err}",
                            p.display()
                        ))
                    })?;
                } else if let Some(parent) = p.parent() {
                    fs::create_dir_all(parent).map_err(|err| {
                        SystemDomainError::Io(format!(
                            "failed to create output parent dir {}: {err}",
                            parent.display()
                        ))
                    })?;
                }
                p
            }
        };

        let log_dir = run_dir.join("log");
        fs::create_dir_all(&log_dir).map_err(|err| {
            SystemDomainError::Io(format!(
                "failed to create log dir {}: {err}",
                log_dir.display()
            ))
        })?;
        let log_path = log_dir.join(format!("{run_id}.jsonl"));

        let resolved_output = resolve_path(&output_path);
        let resolved_workspace = resolve_path(&workspace_path);
        let resolved_log = resolve_path(&log_path);

        Ok(RunPathsVO {
            run_id,
            output_path: FilePath::from(resolved_output),
            workspace_path: FilePath::from(resolved_workspace),
            log_path: FilePath::from(resolved_log),
        })
    }

    fn cleanup(
        &self,
        paths: &RunPathsVO,
        preserve_debug: bool,
    ) -> Result<ToggleVO, SystemDomainError> {
        if preserve_debug {
            return Ok(ToggleVO::new(true));
        }
        let output_path = Path::new(&paths.output_path.value);
        if output_path.is_dir() {
            let _ = fs::remove_dir_all(output_path);
        } else if output_path.exists() {
            let _ = fs::remove_file(output_path);
        }
        let workspace_path = Path::new(&paths.workspace_path.value);
        if workspace_path.is_dir()
            && let Ok(entries) = fs::read_dir(workspace_path)
        {
            for entry in entries.flatten() {
                let child = entry.path();
                if child.is_dir() {
                    let _ = fs::remove_dir_all(child);
                } else {
                    let _ = fs::remove_file(child);
                }
            }
        }
        Ok(ToggleVO::new(true))
    }

    fn init_workspace(
        &self,
        target_dir: Option<&FilePath>,
    ) -> Result<WorkspaceInitResult, SystemDomainError> {
        let target_path = Self::resolve_target_path(target_dir)?;
        let data_xdg = Self::ensure_data_dir()?;
        Self::ensure_dot_psd_link(&target_path, &data_xdg)?;
        Self::ensure_venv_link(&target_path);
        Self::ensure_gitignore(&target_path)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────────────

impl CapabilitiesSystemWorkspace {
    /// Construct a workspace capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    fn resolve_target_path(target_dir: Option<&FilePath>) -> Result<PathBuf, SystemDomainError> {
        let raw = match target_dir {
            Some(dir) => expand_tilde(&dir.value),
            None => env::current_dir().map_err(|err| {
                SystemDomainError::Io(format!("cannot resolve current directory: {err}"))
            })?,
        };
        Ok(fs::canonicalize(&raw).unwrap_or(raw))
    }

    fn run_dir(base: &FilePath, psd_stem: &str, timestamp: &str) -> PathBuf {
        expand_tilde(&base.value).join(format!("{psd_stem}-{timestamp}"))
    }

    fn ensure_data_dir() -> Result<PathBuf, SystemDomainError> {
        let data_xdg = XDGPaths::data_dir();
        fs::create_dir_all(&data_xdg).map_err(|err| {
            SystemDomainError::Io(format!(
                "failed to create XDG data dir {}: {err}",
                data_xdg.display()
            ))
        })?;
        Ok(data_xdg)
    }

    fn ensure_dot_psd_link(target_path: &Path, data_xdg: &Path) -> Result<(), SystemDomainError> {
        let dot_psd = target_path.join(WORKSPACE_DIR_NAME);
        if let Ok(meta) = fs::symlink_metadata(&dot_psd) {
            if meta.is_dir() && !meta.file_type().is_symlink() {
                return Ok(());
            }
            if meta.file_type().is_symlink() || meta.is_file() {
                let _ = fs::remove_file(&dot_psd);
            }
        }
        if let Err(exc) = create_dir_symlink(data_xdg, &dot_psd) {
            tracing::warn!(
                target: LOGGER_NAME,
                path = %dot_psd.display(),
                error = %exc,
                "failed to create .psdtimelapse symlink; falling back to directory"
            );
            fs::create_dir_all(&dot_psd).map_err(|err| {
                SystemDomainError::Io(format!(
                    "failed to create fallback workspace dir {}: {err}",
                    dot_psd.display()
                ))
            })?;
        }
        Ok(())
    }

    fn ensure_venv_link(target_path: &Path) {
        let venv_xdg = XDGPaths::venv_dir();
        if !venv_xdg.exists() {
            return;
        }
        let dot_venv = target_path.join(VENV_LINK_NAME);
        if let Ok(meta) = fs::symlink_metadata(&dot_venv) {
            if meta.is_dir() && !meta.file_type().is_symlink() {
                return;
            }
            if meta.file_type().is_symlink() || meta.is_file() {
                let _ = fs::remove_file(&dot_venv);
            }
        }
        if let Err(exc) = create_dir_symlink(&venv_xdg, &dot_venv) {
            tracing::warn!(
                target: LOGGER_NAME,
                path = %dot_venv.display(),
                error = %exc,
                "failed to create .venv symlink"
            );
        }
    }

    fn ensure_gitignore(target_path: &Path) -> Result<WorkspaceInitResult, SystemDomainError> {
        let dot_psd = target_path.join(WORKSPACE_DIR_NAME);
        let dot_venv = target_path.join(VENV_LINK_NAME);
        let mut created_links = WorkspaceInitResult::new();
        created_links.insert(
            "workspace".into(),
            format!(
                "{} -> {}",
                dot_psd.display(),
                XDGPaths::data_dir().display()
            ),
        );
        if fs::symlink_metadata(&dot_venv).is_ok() {
            created_links.insert(
                "venv".into(),
                format!(
                    "{} -> {}",
                    dot_venv.display(),
                    XDGPaths::venv_dir().display()
                ),
            );
        }
        let git_ignore = target_path.join(".gitignore");
        let entries = [WORKSPACE_DIR_NAME, VENV_LINK_NAME];
        if git_ignore.exists() {
            let content = fs::read_to_string(&git_ignore).map_err(|err| {
                SystemDomainError::Io(format!("failed to read {}: {err}", git_ignore.display()))
            })?;
            let missing: Vec<&str> = entries
                .iter()
                .copied()
                .filter(|entry| !content.contains(entry))
                .collect();
            if !missing.is_empty() {
                let mut updated = content;
                for entry in &missing {
                    if !updated.ends_with('\n') {
                        updated.push('\n');
                    }
                    updated.push_str(entry);
                    updated.push('\n');
                }
                fs::write(&git_ignore, updated).map_err(|err| {
                    SystemDomainError::Io(format!(
                        "failed to update {}: {err}",
                        git_ignore.display()
                    ))
                })?;
                created_links.insert(
                    "gitignore".into(),
                    format!("updated with {}", missing.join(", ")),
                );
            }
        } else {
            let body = format!("{}\n", entries.join("\n"));
            fs::write(&git_ignore, body).map_err(|err| {
                SystemDomainError::Io(format!("failed to write {}: {err}", git_ignore.display()))
            })?;
            created_links.insert(
                "gitignore".into(),
                format!("created with {}", entries.join(", ")),
            );
        }
        Ok(created_links)
    }
}

fn expand_tilde(raw: &str) -> PathBuf {
    if let Some(rest) = raw.strip_prefix("~/")
        && let Ok(home) = env::var("HOME")
    {
        return PathBuf::from(home).join(rest);
    }
    PathBuf::from(raw)
}

fn resolve_path(path: &Path) -> PathBuf {
    if let Ok(canon) = fs::canonicalize(path) {
        return canon;
    }
    if let Some(parent) = path.parent()
        && let Ok(canon_parent) = fs::canonicalize(parent)
        && let Some(name) = path.file_name()
    {
        return canon_parent.join(name);
    }
    path.to_path_buf()
}

fn create_dir_symlink(src: &Path, dst: &Path) -> std::io::Result<()> {
    #[cfg(unix)]
    {
        std::os::unix::fs::symlink(src, dst)
    }
    #[cfg(not(unix))]
    {
        fs::create_dir_all(dst)
    }
}
