//! XDG Base Directory paths (taxonomy layer).
//!
//! Linux XDG standard paths for PSD Timelapse. This module is the single source
//! of truth for filesystem locations: resolution only — it never creates a
//! directory or touches the disk. Directory provisioning lives in
//! `utility_common_filesystem`.

use std::collections::HashMap;
use std::env;
use std::path::{Path, PathBuf};

use chrono::Local;

use crate::taxonomy_common_constant::APP_NAME;
use crate::taxonomy_transport_constant::RUN_FOLDER_TIMESTAMP_FORMAT;

fn home_dir_from_env(env_map: Option<&HashMap<String, String>>) -> PathBuf {
    let raw = env_value(env_map, "HOME");
    if raw.is_empty() {
        PathBuf::from(".")
    } else {
        PathBuf::from(raw)
    }
}

fn env_value(env_map: Option<&HashMap<String, String>>, key: &str) -> String {
    match env_map {
        Some(map) => map
            .get(key)
            .map(|v| v.trim().to_owned())
            .unwrap_or_default(),
        None => env::var(key)
            .map(|v| v.trim().to_owned())
            .unwrap_or_default(),
    }
}

fn get_xdg_dir(
    env_var: &str,
    default_subdir: &str,
    env_map: Option<&HashMap<String, String>>,
) -> PathBuf {
    let raw = env_value(env_map, env_var);
    if !raw.is_empty() {
        let candidate = PathBuf::from(&raw);
        if candidate.is_absolute() {
            return candidate;
        }
    }
    home_dir_from_env(env_map).join(default_subdir)
}

fn get_xdg_dirs(
    env_var: &str,
    default_dirs: &[&str],
    env_map: Option<&HashMap<String, String>>,
) -> Vec<PathBuf> {
    let raw = env_value(env_map, env_var);
    if !raw.is_empty() {
        let valid: Vec<PathBuf> = raw
            .split(':')
            .map(str::trim)
            .filter(|entry| !entry.is_empty())
            .map(PathBuf::from)
            .filter(|path| path.is_absolute())
            .collect();
        if !valid.is_empty() {
            return valid;
        }
    }
    default_dirs.iter().map(PathBuf::from).collect()
}

/// Linux XDG Base Directory specification paths.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct XDGPaths;

impl XDGPaths {
    /// `~/.config/psd-timelapse/` — Configuration files.
    #[must_use]
    pub fn config_dir() -> PathBuf {
        get_xdg_dir("XDG_CONFIG_HOME", ".config", None).join(APP_NAME)
    }

    /// Preference-ordered system config search dirs (`$XDG_CONFIG_DIRS / APP_NAME`).
    #[must_use]
    pub fn config_dirs() -> Vec<PathBuf> {
        get_xdg_dirs("XDG_CONFIG_DIRS", &["/etc/xdg"], None)
            .into_iter()
            .map(|base| base.join(APP_NAME))
            .collect()
    }

    /// `~/.local/share/psd-timelapse/` — User data (manifests, outputs).
    #[must_use]
    pub fn data_dir() -> PathBuf {
        get_xdg_dir("XDG_DATA_HOME", ".local/share", None).join(APP_NAME)
    }

    /// Preference-ordered system data search dirs (`$XDG_DATA_DIRS / APP_NAME`).
    #[must_use]
    pub fn data_dirs() -> Vec<PathBuf> {
        get_xdg_dirs("XDG_DATA_DIRS", &["/usr/local/share", "/usr/share"], None)
            .into_iter()
            .map(|base| base.join(APP_NAME))
            .collect()
    }

    /// `~/.local/share/psd-timelapse/venv/` — Legacy isolated Python virtual environment.
    #[must_use]
    pub fn venv_dir() -> PathBuf {
        Self::data_dir().join("venv")
    }

    /// `<data_dir>/manifest/` — Manifests for renders without a PSD stem.
    #[must_use]
    pub fn manifest_dir() -> PathBuf {
        Self::data_dir().join("manifest")
    }

    /// `~/.cache/psd-timelapse/` — Temporary rendered frames and intermediate files.
    #[must_use]
    pub fn cache_dir() -> PathBuf {
        get_xdg_dir("XDG_CACHE_HOME", ".cache", None).join(APP_NAME)
    }

    /// `~/.local/state/psd-timelapse/` — Logs and history.
    #[must_use]
    pub fn state_dir() -> PathBuf {
        get_xdg_dir("XDG_STATE_HOME", ".local/state", None).join(APP_NAME)
    }

    /// `$XDG_RUNTIME_DIR/psd-timelapse/` — Sockets and PID files.
    ///
    /// Per the Base Directory spec, `XDG_RUNTIME_DIR` has no fallback: returns
    /// `None` when unset, empty, or relative.
    #[must_use]
    pub fn runtime_dir() -> Option<PathBuf> {
        let raw = env_value(None, "XDG_RUNTIME_DIR");
        if raw.is_empty() {
            return None;
        }
        let path = Path::new(&raw);
        if !path.is_absolute() {
            return None;
        }
        Some(path.join(APP_NAME))
    }

    /// `<data_dir>/<psd-stem>-<timestamp>/` — Per-PSD output root.
    #[must_use]
    pub fn psd_output_dir(psd_stem: &str, timestamp: Option<&str>) -> PathBuf {
        let ts = match timestamp {
            Some(value) if !value.is_empty() => value.to_owned(),
            _ => Local::now().format(RUN_FOLDER_TIMESTAMP_FORMAT).to_string(),
        };
        Self::data_dir().join(format!("{psd_stem}-{ts}"))
    }

    #[cfg(test)]
    #[must_use]
    pub fn config_dir_with_env(env_map: Option<&HashMap<String, String>>) -> PathBuf {
        get_xdg_dir("XDG_CONFIG_HOME", ".config", env_map).join(APP_NAME)
    }

    #[cfg(test)]
    #[must_use]
    pub fn config_dirs_with_env(env_map: Option<&HashMap<String, String>>) -> Vec<PathBuf> {
        get_xdg_dirs("XDG_CONFIG_DIRS", &["/etc/xdg"], env_map)
            .into_iter()
            .map(|base| base.join(APP_NAME))
            .collect()
    }

    #[cfg(test)]
    #[must_use]
    pub fn data_dir_with_env(env_map: Option<&HashMap<String, String>>) -> PathBuf {
        get_xdg_dir("XDG_DATA_HOME", ".local/share", env_map).join(APP_NAME)
    }

    #[cfg(test)]
    #[must_use]
    pub fn data_dirs_with_env(env_map: Option<&HashMap<String, String>>) -> Vec<PathBuf> {
        get_xdg_dirs(
            "XDG_DATA_DIRS",
            &["/usr/local/share", "/usr/share"],
            env_map,
        )
        .into_iter()
        .map(|base| base.join(APP_NAME))
        .collect()
    }

    #[cfg(test)]
    #[must_use]
    pub fn venv_dir_with_env(env_map: Option<&HashMap<String, String>>) -> PathBuf {
        Self::data_dir_with_env(env_map).join("venv")
    }

    #[cfg(test)]
    #[must_use]
    pub fn manifest_dir_with_env(env_map: Option<&HashMap<String, String>>) -> PathBuf {
        Self::data_dir_with_env(env_map).join("manifest")
    }

    #[cfg(test)]
    #[must_use]
    pub fn cache_dir_with_env(env_map: Option<&HashMap<String, String>>) -> PathBuf {
        get_xdg_dir("XDG_CACHE_HOME", ".cache", env_map).join(APP_NAME)
    }

    #[cfg(test)]
    #[must_use]
    pub fn state_dir_with_env(env_map: Option<&HashMap<String, String>>) -> PathBuf {
        get_xdg_dir("XDG_STATE_HOME", ".local/state", env_map).join(APP_NAME)
    }

    #[cfg(test)]
    #[must_use]
    pub fn runtime_dir_with_env(env_map: Option<&HashMap<String, String>>) -> Option<PathBuf> {
        let raw = match env_map {
            Some(map) => map.get("XDG_RUNTIME_DIR").cloned().unwrap_or_default(),
            None => env::var("XDG_RUNTIME_DIR").unwrap_or_default(),
        };
        if raw.is_empty() {
            return None;
        }
        let path = Path::new(&raw);
        if !path.is_absolute() {
            return None;
        }
        Some(path.join(APP_NAME))
    }

    #[cfg(test)]
    #[must_use]
    pub fn psd_output_dir_with_env(
        psd_stem: &str,
        timestamp: Option<&str>,
        env_map: Option<&HashMap<String, String>>,
    ) -> PathBuf {
        let ts = match timestamp {
            Some(value) if !value.is_empty() => value.to_owned(),
            _ => Local::now().format(RUN_FOLDER_TIMESTAMP_FORMAT).to_string(),
        };
        Self::data_dir_with_env(env_map).join(format!("{psd_stem}-{ts}"))
    }
}

#[cfg(test)]
mod tests {
    use super::XDGPaths;
    use std::collections::HashMap;
    use std::path::PathBuf;

    #[test]
    fn xdg_paths_fallback_to_home_when_unset_or_relative() {
        let mut env_map = HashMap::new();
        env_map.insert(String::from("HOME"), String::from("/home/tester"));
        env_map.insert(
            String::from("XDG_CONFIG_HOME"),
            String::from("relative/cfg"),
        );
        env_map.insert(String::from("XDG_DATA_HOME"), String::from(""));

        assert_eq!(
            XDGPaths::config_dir_with_env(Some(&env_map)),
            PathBuf::from("/home/tester/.config/psd-timelapse")
        );
        assert_eq!(
            XDGPaths::data_dir_with_env(Some(&env_map)),
            PathBuf::from("/home/tester/.local/share/psd-timelapse")
        );
        assert_eq!(
            XDGPaths::cache_dir_with_env(Some(&env_map)),
            PathBuf::from("/home/tester/.cache/psd-timelapse")
        );
        assert_eq!(
            XDGPaths::state_dir_with_env(Some(&env_map)),
            PathBuf::from("/home/tester/.local/state/psd-timelapse")
        );
    }
}
