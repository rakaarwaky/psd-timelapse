use std::collections::HashMap;
use std::path::PathBuf;

use psd_shared::XDGPaths;

fn env_with_home(home: &str) -> HashMap<String, String> {
    let mut map = HashMap::new();
    map.insert(String::from("HOME"), String::from(home));
    map
}

#[test]
fn xdg_paths_fallback_to_home_when_unset_or_relative() {
    let mut env_map = env_with_home("/home/tester");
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

#[test]
fn xdg_paths_respect_absolute_env_overrides() {
    let mut env_map = env_with_home("/home/tester");
    env_map.insert(String::from("XDG_CONFIG_HOME"), String::from("/opt/cfg"));
    env_map.insert(String::from("XDG_DATA_HOME"), String::from("/opt/data"));
    env_map.insert(
        String::from("XDG_CONFIG_DIRS"),
        String::from("/etc/a:relative/skip:/etc/b"),
    );
    env_map.insert(
        String::from("XDG_DATA_DIRS"),
        String::from("/srv/one:/srv/two"),
    );

    assert_eq!(
        XDGPaths::config_dir_with_env(Some(&env_map)),
        PathBuf::from("/opt/cfg/psd-timelapse")
    );
    assert_eq!(
        XDGPaths::config_dirs_with_env(Some(&env_map)),
        vec![
            PathBuf::from("/etc/a/psd-timelapse"),
            PathBuf::from("/etc/b/psd-timelapse"),
        ]
    );
    assert_eq!(
        XDGPaths::data_dirs_with_env(Some(&env_map)),
        vec![
            PathBuf::from("/srv/one/psd-timelapse"),
            PathBuf::from("/srv/two/psd-timelapse"),
        ]
    );
}

#[test]
fn xdg_runtime_dir_has_no_fallback() {
    let empty_env = env_with_home("/home/tester");
    assert_eq!(XDGPaths::runtime_dir_with_env(Some(&empty_env)), None);

    let mut rel_env = env_with_home("/home/tester");
    rel_env.insert(String::from("XDG_RUNTIME_DIR"), String::from("rel/runtime"));
    assert_eq!(XDGPaths::runtime_dir_with_env(Some(&rel_env)), None);

    let mut abs_env = env_with_home("/home/tester");
    abs_env.insert(
        String::from("XDG_RUNTIME_DIR"),
        String::from("/run/user/1000"),
    );
    assert_eq!(
        XDGPaths::runtime_dir_with_env(Some(&abs_env)),
        Some(PathBuf::from("/run/user/1000/psd-timelapse"))
    );
}

#[test]
fn psd_output_dir_uses_explicit_timestamp_or_generates_one() {
    let mut env_map = env_with_home("/home/tester");
    env_map.insert(String::from("XDG_DATA_HOME"), String::from("/data"));

    assert_eq!(
        XDGPaths::psd_output_dir_with_env("hoodie", Some("2026-12-13_10h00m00s"), Some(&env_map)),
        PathBuf::from("/data/psd-timelapse/hoodie-2026-12-13_10h00m00s")
    );

    let auto = XDGPaths::psd_output_dir_with_env("hoodie", None, Some(&env_map));
    assert!(auto.starts_with("/data/psd-timelapse"));
    let leaf = auto
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or_default();
    assert!(leaf.starts_with("hoodie-"));
}
