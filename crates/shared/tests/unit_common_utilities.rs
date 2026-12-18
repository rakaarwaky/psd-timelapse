use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::thread;

use psd_shared::{
    ALLOW_ANY_OUTPUT_ENV_VAR, API_CORS_ORIGINS_ENV_VAR, HOSTED_PROFILE_ENV_VAR,
    any_output_allowed_from_map, bearer_token_valid, bind_request_id, create_account_at,
    csrf_token_valid, current_request_id, delete_account_at, ensure_dirs_private,
    ensure_runtime_dir_at, extra_cors_origins_from_map, has_parent_traversal,
    hash_account_password, hash_password, hosted_profile_enabled_from_map, is_fx_layer,
    is_loopback_host, list_usernames_at, load_accounts_at, manifest_timestamp, new_request_id,
    reset_request_id, resolve_for_write, scope_request_id, under_managed_root,
    verify_account_password, verify_login_at, verify_password, with_request_id,
};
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
fn request_context_bind_reset_guard_and_thread_isolation() {
    let id_a = new_request_id();
    let id_b = new_request_id();
    assert_eq!(id_a.len(), 32);
    assert_ne!(id_a, id_b);
    assert!(
        id_a.chars()
            .all(|ch| ch.is_ascii_digit() || ('a'..='f').contains(&ch))
    );
    assert_eq!(current_request_id(), "");

    let outer = bind_request_id("req-outer");
    assert_eq!(current_request_id(), "req-outer");

    // Child thread must not inherit parent thread-local request ID
    let child_id = thread::spawn(current_request_id)
        .join()
        .expect("child thread should join");
    assert_eq!(child_id, "");

    let inner = bind_request_id("");
    assert_eq!(inner.current.len(), 32);
    assert_eq!(current_request_id(), inner.current);

    reset_request_id(inner);
    assert_eq!(current_request_id(), "req-outer");

    // RAII guard restores automatically on drop
    {
        let guard = scope_request_id("req-guarded");
        assert_eq!(guard.current(), "req-guarded");
        assert_eq!(current_request_id(), "req-guarded");
    }
    assert_eq!(current_request_id(), "req-outer");

    // Scoped closure helper restores automatically
    let seen = with_request_id("req-scoped", current_request_id);
    assert_eq!(seen, "req-scoped");
    assert_eq!(current_request_id(), "req-outer");

    reset_request_id(outer);
    assert_eq!(current_request_id(), "");
}

#[test]
fn filesystem_provisioning_and_timestamp() {
    let ts = manifest_timestamp();
    assert_eq!(ts.len(), 15);
    assert!(ts.contains('_'));

    let dir = TempDir::new().expect("tempdir should be created");
    let targets = vec![dir.path().join("cfg"), dir.path().join("data")];
    ensure_dirs_private(&targets).expect("ensure_dirs_private should succeed");
    assert!(targets[0].is_dir());
    assert!(targets[1].is_dir());

    assert_eq!(
        ensure_runtime_dir_at(None).expect("None runtime dir should return Ok(None)"),
        None
    );
    let rt = dir.path().join("runtime");
    assert_eq!(
        ensure_runtime_dir_at(Some(rt.clone())).expect("runtime dir creation should succeed"),
        Some(rt.clone())
    );
    assert!(rt.is_dir());

    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        for path in [&targets[0], &targets[1], &rt] {
            let meta = fs::metadata(path).expect("directory metadata should be readable");
            assert_eq!(meta.permissions().mode() & 0o777, 0o700);
        }
    }

    // Negative cases: regular file blocking directory creation returns Err
    let blocker = dir.path().join("blocker");
    fs::write(&blocker, b"not a directory").expect("blocker file should be created");
    assert!(ensure_dirs_private(std::slice::from_ref(&blocker)).is_err());
    assert!(ensure_runtime_dir_at(Some(blocker)).is_err());
}

#[test]
fn account_store_pbkdf2_lifecycle() {
    let dir = TempDir::new().expect("tempdir should be created");
    let store = dir.path().join("nested").join("accounts.json");

    // Missing store returns empty map
    assert!(load_accounts_at(&store).is_empty());

    create_account_at(&store, "alice", "s3cr3t!").expect("account creation should succeed");
    create_account_at(&store, "charlie", "pass-c").expect("account creation should succeed");
    create_account_at(&store, "bob", "pass-b").expect("account creation should succeed");
    assert_eq!(
        list_usernames_at(&store),
        vec![
            String::from("alice"),
            String::from("bob"),
            String::from("charlie"),
        ]
    );
    assert!(verify_login_at(&store, "alice", "s3cr3t!", None, None));
    assert!(!verify_login_at(&store, "alice", "wrong", None, None));
    assert!(!verify_login_at(&store, "nobody", "s3cr3t!", None, None));

    // Updating an existing account replaces its password
    create_account_at(&store, "alice", "new-s3cr3t!").expect("account update should succeed");
    assert!(!verify_login_at(&store, "alice", "s3cr3t!", None, None));
    assert!(verify_login_at(&store, "alice", "new-s3cr3t!", None, None));

    // Store-over-env precedence: existing user with wrong password must NOT fall back to env
    let env_alice_hash = hash_password("env-alice-pass").expect("hash_password should succeed");
    assert!(!verify_login_at(
        &store,
        "alice",
        "env-alice-pass",
        Some("alice"),
        Some(&env_alice_hash),
    ));

    // Env fallback accepts both legacy pbkdf2$ and preferred pbkdf2_sha256$ hashes
    let env_legacy_hash =
        hash_account_password("envpass").expect("hash_account_password should succeed");
    let env_legacy_hash_2 =
        hash_account_password("envpass").expect("second hash_account_password should succeed");
    assert_ne!(env_legacy_hash, env_legacy_hash_2);
    assert!(verify_account_password("envpass", &env_legacy_hash));
    assert!(!verify_account_password("wrong", &env_legacy_hash));
    assert!(verify_login_at(
        &store,
        "envuser",
        "envpass",
        Some("  envuser  "),
        Some(&format!("  {env_legacy_hash}  ")),
    ));

    let env_modern_hash = hash_password("modernpass").expect("hash_password should succeed");
    assert!(verify_account_password("modernpass", &env_modern_hash));
    assert!(!verify_account_password("wrong", &env_modern_hash));
    assert!(verify_login_at(
        &store,
        "modernuser",
        "modernpass",
        Some("modernuser"),
        Some(&env_modern_hash),
    ));
    assert!(!verify_login_at(
        &store,
        "modernuser",
        "wrong",
        Some("modernuser"),
        Some(&env_modern_hash),
    ));
    assert!(!verify_login_at(
        &store,
        "otheruser",
        "modernpass",
        Some("modernuser"),
        Some(&env_modern_hash),
    ));

    // Malformed hashes rejected by verify_account_password
    for malformed in [
        "",
        "malformed",
        "pbkdf2$aa",
        "pbkdf2$aa$bb$cc",
        "pbkdf2$zz$zz",
        "pbkdf2$aa$",
        "pbkdf2$$00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff",
        "pbkdf2$aabb$0011",
        "pbkdf2_sha256$0$AAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        "pbkdf2_sha256$abc$AAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        "pbkdf2_sha256$100$$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        "pbkdf2_sha256$100$AAAA$",
    ] {
        assert!(
            !verify_account_password("envpass", malformed),
            "should reject malformed hash: {malformed}"
        );
    }

    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let parent_meta = fs::metadata(store.parent().expect("store should have parent"))
            .expect("parent dir metadata should be readable");
        assert_eq!(parent_meta.permissions().mode() & 0o777, 0o700);
        let file_meta = fs::metadata(&store).expect("store file metadata should be readable");
        assert_eq!(file_meta.permissions().mode() & 0o777, 0o600);
    }

    assert!(delete_account_at(&store, "alice").expect("delete should succeed"));
    assert!(!delete_account_at(&store, "alice").expect("second delete should return false"));
    assert!(delete_account_at(&store, "bob").expect("delete should succeed"));
    assert!(delete_account_at(&store, "charlie").expect("delete should succeed"));
    assert!(list_usernames_at(&store).is_empty());

    // Corrupted JSON store returns empty map
    fs::write(&store, b"{not valid json").expect("corrupt store should write");
    assert!(load_accounts_at(&store).is_empty());
}

#[test]
fn auth_tokens_traversal_and_password_hashes() {
    assert!(bearer_token_valid("", ""));
    assert!(bearer_token_valid("Bearer tok-123", "tok-123"));
    assert!(!bearer_token_valid("Basic tok-123", "tok-123"));
    assert!(!bearer_token_valid("bearer tok-123", "tok-123"));
    assert!(!bearer_token_valid("Bearer   ", "tok-123"));
    assert!(!bearer_token_valid("Bearer wrong", "tok-123"));

    assert!(csrf_token_valid("", ""));
    assert!(csrf_token_valid(" csrf-ok ", "csrf-ok"));
    assert!(!csrf_token_valid("", "csrf-ok"));
    assert!(!csrf_token_valid("   ", "csrf-ok"));
    assert!(!csrf_token_valid("csrf-no", "csrf-ok"));
    assert!(!csrf_token_valid("short", "csrf-ok"));

    assert!(has_parent_traversal(".."));
    assert!(has_parent_traversal("../secret.psd"));
    assert!(has_parent_traversal("a/.."));
    assert!(has_parent_traversal(r"a\..\b.psd"));
    assert!(!has_parent_traversal("/abs/./safe/file.psd"));
    assert!(!has_parent_traversal("foo..bar/baz.psd"));

    let hashed_1 = hash_password("hunter2").expect("hash_password should succeed");
    let hashed_2 = hash_password("hunter2").expect("second hash_password should succeed");
    assert!(hashed_1.starts_with("pbkdf2_sha256$"));
    assert_ne!(hashed_1, hashed_2);
    assert!(verify_password("hunter2", &hashed_1));
    assert!(!verify_password("wrong", &hashed_1));

    let account_hash =
        hash_account_password("legacy").expect("hash_account_password should succeed");
    assert!(verify_password("legacy", &account_hash));
    assert!(!verify_password("wrong", &account_hash));

    for malformed in [
        "",
        "unknown$100$aa$bb",
        "pbkdf2_sha256$0$AAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        "pbkdf2_sha256$notanumber$AAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        "pbkdf2_sha256$100$AAAA",
        "pbkdf2_sha256$100$AAAA$BBBB$CCCC",
        "pbkdf2_sha256$100$!!!$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        "pbkdf2_sha256$100$AAAA$",
        "pbkdf2_sha256$100$$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
        "pbkdf2_sha256$100$AAAA$AA==",
        "pbkdf2$aa",
        "pbkdf2$aa$bb$cc",
        "pbkdf2$zz$zz",
        "pbkdf2$aa$",
        "pbkdf2$$00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff",
        "pbkdf2$aabb$0011",
    ] {
        assert!(
            !verify_password("hunter2", malformed),
            "should reject malformed hash: {malformed}"
        );
    }
}

#[test]
fn network_policy_helpers() {
    assert!(is_loopback_host("127.0.0.1"));
    assert!(is_loopback_host(" 127.0.0.1 "));
    assert!(is_loopback_host("127.0.1.5"));
    assert!(is_loopback_host("LOCALHOST"));
    assert!(is_loopback_host("::1"));
    assert!(is_loopback_host("[::1]"));
    assert!(!is_loopback_host(""));
    assert!(!is_loopback_host("*"));
    assert!(!is_loopback_host("::"));
    assert!(!is_loopback_host("0.0.0.0"));
    assert!(!is_loopback_host("127.evil.com"));
    assert!(!is_loopback_host("127.0.0.1.example.com"));
    assert!(!is_loopback_host("127.999.0.1"));

    let mut env_map = HashMap::new();
    assert!(extra_cors_origins_from_map(&env_map).is_empty());

    env_map.insert(
        String::from(API_CORS_ORIGINS_ENV_VAR),
        String::from(" , * , "),
    );
    assert!(extra_cors_origins_from_map(&env_map).is_empty());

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
    for truthy in ["1", "true", "TRUE", "YES", " on ", "  yes  "] {
        env_map.insert(String::from(HOSTED_PROFILE_ENV_VAR), String::from(truthy));
        assert!(
            hosted_profile_enabled_from_map(&env_map),
            "expected truthy for {truthy:?}"
        );
    }
    for falsy in ["0", "false", "no", "", "   ", "off"] {
        env_map.insert(String::from(HOSTED_PROFILE_ENV_VAR), String::from(falsy));
        assert!(
            !hosted_profile_enabled_from_map(&env_map),
            "expected falsy for {falsy:?}"
        );
    }
}

#[test]
fn output_policy_confinement_and_resolution() {
    let mut env_map = HashMap::new();
    assert!(!any_output_allowed_from_map(&env_map));

    // Only exact "1" enables the override; "true" does not
    env_map.insert(String::from(ALLOW_ANY_OUTPUT_ENV_VAR), String::from("true"));
    assert!(!any_output_allowed_from_map(&env_map));

    env_map.insert(String::from(ALLOW_ANY_OUTPUT_ENV_VAR), String::from("1"));
    assert!(any_output_allowed_from_map(&env_map));

    // Any truthy HOSTED value (including "YES") blocks the override
    env_map.insert(String::from(HOSTED_PROFILE_ENV_VAR), String::from("YES"));
    assert!(!any_output_allowed_from_map(&env_map));

    let dir = TempDir::new().expect("tempdir should be created");
    let managed = dir.path().join("managed");
    let managed_two = dir.path().join("managed_two");
    let managed_evil = dir.path().join("managed_evil");
    let outside = dir.path().join("outside");
    fs::create_dir_all(&managed).expect("managed dir should be created");
    fs::create_dir_all(&managed_two).expect("second managed dir should be created");
    fs::create_dir_all(&managed_evil).expect("sibling dir should be created");
    fs::create_dir_all(&outside).expect("outside dir should be created");

    let roots = vec![managed.clone()];

    // Nonexistent nested path inside managed root -> allowed
    let new_file = managed.join("sub").join("render.mp4");
    let resolved = resolve_for_write(&new_file);
    assert!(under_managed_root(&resolved, &roots).is_some());

    // Existing file inside managed root -> allowed
    let existing = managed.join("existing.mp4");
    fs::write(&existing, b"ok").expect("existing file should be written");
    assert!(under_managed_root(&resolve_for_write(&existing), &roots).is_some());

    // Outside path -> rejected
    let outside_file = resolve_for_write(&outside.join("escape.mp4"));
    assert!(under_managed_root(&outside_file, &roots).is_none());

    // Nonexistent managed root -> rejected
    assert!(under_managed_root(&outside_file, &[PathBuf::from("/nonexistent_root_xyz")]).is_none());

    // Parent traversal after missing segment -> must NOT bypass confinement
    let traversal = managed
        .join("missing")
        .join("..")
        .join("..")
        .join("outside")
        .join("escape.mp4");
    let resolved_traversal = resolve_for_write(&traversal);
    assert!(under_managed_root(&resolved_traversal, &roots).is_none());

    // Sibling prefix directory (managed_evil) -> must NOT match managed
    let sibling = resolve_for_write(&managed_evil.join("out.mp4"));
    assert!(under_managed_root(&sibling, &roots).is_none());

    // Multi-root matching: second root matches
    let multi_roots = vec![managed.clone(), managed_two.clone()];
    let second_root_file = resolve_for_write(&managed_two.join("out.mp4"));
    assert_eq!(
        under_managed_root(&second_root_file, &multi_roots),
        Some(fs::canonicalize(&managed_two).expect("managed_two should canonicalize"))
    );

    // Bare relative filename resolves against cwd and is not under an unrelated managed root
    let bare_resolved = resolve_for_write(Path::new("bare_output.mp4"));
    assert!(bare_resolved.is_absolute());
    assert!(bare_resolved.ends_with("bare_output.mp4"));
    assert!(under_managed_root(&bare_resolved, &roots).is_none());

    #[cfg(unix)]
    {
        use std::os::unix::fs::symlink;

        // Existing symlink escaping managed root -> rejected
        let existing_target = outside.join("real.mp4");
        fs::write(&existing_target, b"real").expect("target file should be written");
        let existing_link = managed.join("existing_link.mp4");
        symlink(&existing_target, &existing_link).expect("existing symlink should be created");
        assert!(under_managed_root(&resolve_for_write(&existing_link), &roots).is_none());

        // Dangling symlink pointing outside managed root -> rejected
        let dangling_link = managed.join("dangling_link.mp4");
        symlink(outside.join("new_escape.mp4"), &dangling_link)
            .expect("dangling symlink should be created");
        assert!(under_managed_root(&resolve_for_write(&dangling_link), &roots).is_none());

        // Relative dangling symlink escaping via .. -> rejected
        let rel_dangling = managed.join("rel_dangling.mp4");
        symlink(Path::new("../outside/rel_escape.mp4"), &rel_dangling)
            .expect("relative dangling symlink should be created");
        assert!(under_managed_root(&resolve_for_write(&rel_dangling), &roots).is_none());

        // Symlink loop inside managed root -> fails closed (empty path, rejected)
        let loop_a = managed.join("loop_a.mp4");
        let loop_b = managed.join("loop_b.mp4");
        symlink(&loop_b, &loop_a).expect("loop_a symlink should be created");
        symlink(&loop_a, &loop_b).expect("loop_b symlink should be created");
        let resolved_loop = resolve_for_write(&loop_a);
        assert!(resolved_loop.as_os_str().is_empty());
        assert!(under_managed_root(&resolved_loop, &roots).is_none());

        // Symlink chain exceeding MAX_SYMLINK_HOPS (41 hops) terminating outside -> fails closed
        let hop_escape = outside.join("hop_escape.mp4");
        for idx in (0..=40).rev() {
            let link_path = managed.join(format!("hop_{idx}.mp4"));
            let target_path = if idx == 40 {
                hop_escape.clone()
            } else {
                managed.join(format!("hop_{}.mp4", idx + 1))
            };
            symlink(&target_path, &link_path).expect("chain symlink should be created");
        }
        let resolved_chain = resolve_for_write(&managed.join("hop_0.mp4"));
        assert!(resolved_chain.as_os_str().is_empty());
        assert!(under_managed_root(&resolved_chain, &roots).is_none());
    }
}
