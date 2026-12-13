use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;

use psd_shared::utility_common_account::{
    create_account_at, delete_account_at, hash_account_password, list_usernames_at,
    verify_account_password, verify_login_at,
};
use psd_shared::utility_common_auth::{
    bearer_token_valid, csrf_token_valid, has_parent_traversal, hash_password, verify_password,
};
use psd_shared::utility_common_filesystem::{
    ensure_dirs_private, ensure_runtime_dir_at, manifest_timestamp,
};
use psd_shared::utility_common_layer_name::is_fx_layer;
use psd_shared::utility_common_network::{
    extra_cors_origins_from_map, hosted_profile_enabled_from_map, is_loopback_host,
};
use psd_shared::utility_common_output_policy::{
    any_output_allowed_from_map, resolve_for_write, under_managed_root,
};
use psd_shared::utility_common_request_context::{
    bind_request_id, current_request_id, new_request_id, reset_request_id,
};
use psd_shared::{ALLOW_ANY_OUTPUT_ENV_VAR, API_CORS_ORIGINS_ENV_VAR, HOSTED_PROFILE_ENV_VAR};
use tempfile::TempDir;

#[test]
fn fx_layer_detection() {
    assert!(is_fx_layer("[FX]1"));
    assert!(is_fx_layer("  [fx] glow "));
    assert!(is_fx_layer("[FX]"));
    assert!(!is_fx_layer("fx_layer"));
    assert!(!is_fx_layer("background"));
}

#[test]
fn request_context_bind_and_reset() {
    assert_eq!(new_request_id().len(), 32);
    assert_eq!(current_request_id(), "");

    let outer = bind_request_id("req-outer");
    assert_eq!(current_request_id(), "req-outer");

    let inner = bind_request_id("");
    assert_eq!(inner.current.len(), 32);
    assert_eq!(current_request_id(), inner.current);

    reset_request_id(inner);
    assert_eq!(current_request_id(), "req-outer");

    reset_request_id(outer);
    assert_eq!(current_request_id(), "");
}

#[test]
fn filesystem_provisioning_and_timestamp() {
    let ts = manifest_timestamp();
    assert_eq!(ts.len(), 15);
    assert!(ts.contains('_'));

    let tmp = TempDir::new();
    assert!(tmp.is_ok());
    if let Ok(dir) = tmp {
        let targets = vec![dir.path().join("cfg"), dir.path().join("data")];
        assert!(ensure_dirs_private(&targets).is_ok());
        assert!(targets[0].is_dir());
        assert!(targets[1].is_dir());

        assert_eq!(ensure_runtime_dir_at(None).ok(), Some(None));
        let rt = dir.path().join("runtime");
        assert_eq!(
            ensure_runtime_dir_at(Some(rt.clone())).ok(),
            Some(Some(rt.clone()))
        );
        assert!(rt.is_dir());

        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            if let Ok(meta) = fs::metadata(&rt) {
                assert_eq!(meta.permissions().mode() & 0o777, 0o700);
            }
        }
    }
}

#[test]
fn account_store_pbkdf2_lifecycle() {
    let tmp = TempDir::new();
    assert!(tmp.is_ok());
    if let Ok(dir) = tmp {
        let store = dir.path().join("nested").join("accounts.json");
        assert!(create_account_at(&store, "alice", "s3cr3t!").is_ok());
        assert_eq!(list_usernames_at(&store), vec![String::from("alice")]);
        assert!(verify_login_at(&store, "alice", "s3cr3t!", None, None));
        assert!(!verify_login_at(&store, "alice", "wrong", None, None));
        assert!(!verify_login_at(&store, "bob", "s3cr3t!", None, None));

        // Env fallback when user not in store
        let env_hash = hash_account_password("envpass").unwrap_or_default();
        assert!(verify_account_password("envpass", &env_hash));
        assert!(!verify_account_password("envpass", "malformed"));
        assert!(verify_login_at(
            &store,
            "envuser",
            "envpass",
            Some("envuser"),
            Some(&env_hash),
        ));

        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            if let Ok(meta) = fs::metadata(&store) {
                assert_eq!(meta.permissions().mode() & 0o777, 0o600);
            }
        }

        assert_eq!(delete_account_at(&store, "alice").ok(), Some(true));
        assert_eq!(delete_account_at(&store, "alice").ok(), Some(false));
        assert!(list_usernames_at(&store).is_empty());
    }
}

#[test]
fn auth_tokens_traversal_and_password_hashes() {
    assert!(bearer_token_valid("", ""));
    assert!(bearer_token_valid("Bearer tok-123", "tok-123"));
    assert!(!bearer_token_valid("Basic tok-123", "tok-123"));
    assert!(!bearer_token_valid("Bearer wrong", "tok-123"));

    assert!(csrf_token_valid("", ""));
    assert!(csrf_token_valid(" csrf-ok ", "csrf-ok"));
    assert!(!csrf_token_valid("", "csrf-ok"));

    assert!(has_parent_traversal("../secret.psd"));
    assert!(has_parent_traversal(r"a\..\b.psd"));
    assert!(!has_parent_traversal("/abs/./safe/file.psd"));

    let hashed = hash_password("hunter2").unwrap_or_default();
    assert!(hashed.starts_with("pbkdf2_sha256$"));
    assert!(verify_password("hunter2", &hashed));
    assert!(!verify_password("wrong", &hashed));
    assert!(!verify_password("hunter2", ""));
    assert!(!verify_password("hunter2", "pbkdf2_sha256$0$abc$def"));

    let account_hash = hash_account_password("legacy").unwrap_or_default();
    assert!(verify_password("legacy", &account_hash));
}

#[test]
fn network_policy_helpers() {
    assert!(is_loopback_host("127.0.0.1"));
    assert!(is_loopback_host("127.0.1.5"));
    assert!(is_loopback_host("LOCALHOST"));
    assert!(is_loopback_host("::1"));
    assert!(!is_loopback_host(""));
    assert!(!is_loopback_host("*"));
    assert!(!is_loopback_host("::"));
    assert!(!is_loopback_host("0.0.0.0"));

    let mut env_map = HashMap::new();
    env_map.insert(
        String::from(API_CORS_ORIGINS_ENV_VAR),
        String::from("https://a.example, *,  https://b.example ,"),
    );
    assert_eq!(
        extra_cors_origins_from_map(&env_map),
        vec![
            String::from("https://a.example"),
            String::from("https://b.example"),
        ]
    );

    assert!(!hosted_profile_enabled_from_map(&env_map));
    env_map.insert(String::from(HOSTED_PROFILE_ENV_VAR), String::from("true"));
    assert!(hosted_profile_enabled_from_map(&env_map));
}

#[test]
fn output_policy_confinement_and_resolution() {
    let mut env_map = HashMap::new();
    assert!(!any_output_allowed_from_map(&env_map));

    env_map.insert(String::from(ALLOW_ANY_OUTPUT_ENV_VAR), String::from("1"));
    assert!(any_output_allowed_from_map(&env_map));

    env_map.insert(String::from(HOSTED_PROFILE_ENV_VAR), String::from("1"));
    assert!(!any_output_allowed_from_map(&env_map));

    let tmp = TempDir::new();
    assert!(tmp.is_ok());
    if let Ok(dir) = tmp {
        let managed = dir.path().join("managed");
        let outside = dir.path().join("outside");
        assert!(fs::create_dir_all(&managed).is_ok());
        assert!(fs::create_dir_all(&outside).is_ok());

        let new_file = managed.join("sub").join("render.mp4");
        let resolved = resolve_for_write(&new_file);
        let roots = vec![managed.clone()];
        assert!(under_managed_root(&resolved, &roots).is_some());

        let outside_file = resolve_for_write(&outside.join("escape.mp4"));
        assert!(under_managed_root(&outside_file, &roots).is_none());

        assert!(
            under_managed_root(&outside_file, &[PathBuf::from("/nonexistent_root_xyz")]).is_none()
        );
    }
}
