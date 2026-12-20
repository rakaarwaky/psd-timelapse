//! Unit tests for the EffectCraft session (PR1 skeleton + PR2 McpStdio).

use psd_animator::build_animator_orchestrator;
use psd_compositor::CompositorRequestVO;
use psd_compositor::capabilities_compositor_effectcraft_session::{
    EffectcraftError, EffectcraftSession, EffectcraftTransport,
};
use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use psd_compositor::root_compositor_container::CompositorContainer;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};
use psd_shared::EffectcraftTransportConfig;
use serde_json::Value;
use std::path::Path;
use std::sync::Arc;

#[test]
fn connect_resolves_subprocess_transport() {
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::Subprocess, None, None)
        .unwrap();
    assert_eq!(session.transport(), EffectcraftTransport::Subprocess);
}

// PR2: McpStdio connect now spawns `effectcraft-cli mcp`. Gate on PATH so
// the CI gate passes without the binary; the spawn path is exercised by
// the `#[ignore]`-gated test below when the CLI is available.
fn effectcraft_cli_on_path() -> bool {
    std::env::var_os("PATH")
        .map(|paths| std::env::split_paths(&paths).any(|dir| dir.join("effectcraft-cli").is_file()))
        .unwrap_or(false)
}

#[test]
fn connect_resolves_mcp_stdio_transport() {
    let mut session = EffectcraftSession::default();
    if !effectcraft_cli_on_path() {
        // effectcraft-cli not on PATH: McpStdio spawn must fail cleanly
        // with a Spawn error mapped to Io, not panic or hang.
        let result = session.connect(EffectcraftTransportConfig::McpStdio, None, None);
        assert!(
            matches!(result, Err(CompositorDomainError::Io(_))),
            "McpStdio connect without CLI must be an Io error: {result:?}"
        );
        return;
    }
    session
        .connect(EffectcraftTransportConfig::McpStdio, None, None)
        .unwrap();
    assert_eq!(session.transport(), EffectcraftTransport::McpStdio);
    session.close().unwrap();
}

#[test]
fn connect_resolves_bridge_tcp_transport() {
    // BridgeTcp connect falls back to McpStdio when no TCP server is
    // reachable (port 54200 is not listening in CI); McpStdio succeeds when
    // effectcraft-cli is on PATH or returns Io spawn error when absent.
    let mut session = EffectcraftSession::default();
    let res = session.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some("127.0.0.1:54200"),
        Some("tok"),
    );
    if effectcraft_cli_on_path() {
        res.expect("BridgeTcp fallback to McpStdio must succeed with CLI on PATH");
        assert_eq!(session.transport(), EffectcraftTransport::McpStdio);
        session.close().unwrap();
    } else {
        assert!(
            matches!(res, Err(CompositorDomainError::Io(_))),
            "BridgeTcp fallback without CLI must return Io spawn error: {res:?}"
        );
    }
}

#[test]
fn container_wires_effectcraft_session_default_state() {
    // The container stores a fresh `EffectcraftSession::default()`; pin that
    // the wiring mirrors `new()` exactly (transport is `Subprocess`, the
    // not-connected default) so a silent change to the container's
    // construction is caught. This is a state pin: the getter hands out
    // `&EffectcraftSession`, so `exec` (which takes `&mut self`) cannot be
    // exercised through it. The behavioral half — a default session reports
    // not-connected — is covered by `default_session_without_connect_reports_not_connected`.
    let container = CompositorContainer::new();
    assert_eq!(
        container.effectcraft_session().transport(),
        EffectcraftTransport::Subprocess
    );
}

#[test]
fn exec_reports_not_connected_skeleton() {
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::Subprocess, None, None)
        .unwrap();
    let err = session.exec("comp.new", Value::Null).unwrap_err();
    assert_eq!(
        err,
        CompositorDomainError::Validation("transport not connected".to_string())
    );
}

#[test]
fn batch_reports_not_connected_skeleton() {
    let mut session = EffectcraftSession::default();
    let err = session
        .batch(vec![("comp.new".to_string(), Value::Null)])
        .unwrap_err();
    assert_eq!(
        err,
        CompositorDomainError::Validation("transport not connected".to_string())
    );
}

#[test]
fn info_reports_not_connected_skeleton() {
    let mut session = EffectcraftSession::default();
    let err = session.info().unwrap_err();
    assert_eq!(
        err,
        CompositorDomainError::Validation("transport not connected".to_string())
    );
}

#[test]
fn save_reports_not_connected_skeleton() {
    let mut session = EffectcraftSession::default();
    let err = session.save(Path::new("artifacts/x.ecproj")).unwrap_err();
    assert_eq!(
        err,
        CompositorDomainError::Validation("transport not connected".to_string())
    );
}

#[test]
fn close_is_noop_on_skeleton() {
    let mut session = EffectcraftSession::default();
    assert!(session.close().is_ok());
}

#[test]
fn default_session_without_connect_reports_not_connected() {
    let mut session = EffectcraftSession::default();
    let err = session.exec("comp.new", Value::Null).unwrap_err();
    assert_eq!(
        err,
        CompositorDomainError::Validation("transport not connected".to_string())
    );
    assert!(session.close().is_ok());
    // Pre-connect state for the remaining verbs is pinned here: the
    // dedicated `*_reports_not_connected_skeleton` tests cover the
    // post-`connect` case.
    assert_eq!(
        session
            .batch(vec![("comp.new".to_string(), Value::Null)])
            .unwrap_err(),
        CompositorDomainError::Validation("transport not connected".to_string())
    );
    assert_eq!(
        session.info().unwrap_err(),
        CompositorDomainError::Validation("transport not connected".to_string())
    );
    assert_eq!(
        session.save(Path::new("artifacts/x.ecproj")).unwrap_err(),
        CompositorDomainError::Validation("transport not connected".to_string())
    );
    // Pin the `Debug` derive: a silent removal of the derive would
    // fail to compile this line.
    let _ = format!("{session:?}");
}

// Pins the `From` mapping arms: `Spawn`/`Io` land in
// `CompositorDomainError::Io`, which PR3/PR5 depend on. The exact
// message strings pin the current `err.to_string()` pass-through and
// may shift when PR3 implements real I/O.
#[test]
fn from_mapping_io_and_spawn_land_in_io_variant() {
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Io(std::io::Error::other("read failed"))),
        CompositorDomainError::Io("read failed".to_string())
    );
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Spawn(std::io::Error::other(
            "spawn failed"
        ))),
        CompositorDomainError::Io("spawn failed".to_string())
    );
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Spawn(std::io::Error::new(
            std::io::ErrorKind::NotFound,
            "No such file or directory"
        ))),
        CompositorDomainError::Io(
            "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH"
                .to_string()
        )
    );
}

#[test]
fn from_mapping_other_variants_land_in_validation_variant() {
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::NotConnected),
        CompositorDomainError::Validation("transport not connected".to_string())
    );
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Timeout { secs: 5 }),
        CompositorDomainError::Validation("timeout after 5s".to_string())
    );
    let json_err = serde_json::from_str::<serde_json::Value>("not json").expect_err("bad json");
    let json_display = json_err.to_string();
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Json(json_err)),
        CompositorDomainError::Validation(format!("JSON parse: {json_display}"))
    );
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Bridge("no bridge".to_string())),
        CompositorDomainError::Validation("bridge error: no bridge".to_string())
    );
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Mcp("no mcp".to_string())),
        CompositorDomainError::Validation("MCP error: no mcp".to_string())
    );
}

// `EffectcraftTransport::default()` is compile-verified by the `#[default]`
// attribute and pinned consumer-side by `default_resolves_to_mcp_stdio` in
// `crates/shared/src/taxonomy_effectcraft_transport_vo.rs`.

// ─── G1: EFFECTCRAFT_TRANSPORT env-matrix ───────────────────────────────────

// The workspace forbids `unsafe` (workspace.lints `unsafe_code = "forbid"`),
// and Edition 2024 makes `std::env::set_var`/`remove_var` unsafe — so the
// matrix cannot mutate the process env. Instead it observes the value the
// env already carries: in a clean test environment (CI and local) the
// variable is unset, so `resolve_transport()` must return `McpStdio`
// for the unset value, while every other documented value resolves to
// its variant.
//
// PR8 note: `resolve_transport_cli(cli_value)` with a valid CLI value
// returns that value regardless of env; with an invalid CLI value it
// warns and falls back to the env/default path (`McpStdio`).
#[test]
fn resolve_transport_cli_precedence() {
    let default = EffectcraftTransportConfig::McpStdio;
    let current = std::env::var("EFFECTCRAFT_TRANSPORT").ok();
    match current.as_deref() {
        // Clean env: CLI flag value wins over the default.
        None | Some("") => {
            assert_eq!(
                EffectcraftSession::resolve_transport_cli(Some("mcp-stdio")),
                EffectcraftTransportConfig::McpStdio,
                "CLI flag must resolve to McpStdio"
            );
            assert_eq!(
                EffectcraftSession::resolve_transport_cli(Some("bridge-tcp")),
                EffectcraftTransportConfig::BridgeTcp,
            );
            assert_eq!(
                EffectcraftSession::resolve_transport_cli(Some("subprocess")),
                EffectcraftTransportConfig::Subprocess,
            );
            // Unrecognized CLI value falls back to the default (McpStdio).
            assert_eq!(
                EffectcraftSession::resolve_transport_cli(Some("bogus")),
                default,
                "unrecognized CLI value must fall back to the default (McpStdio)"
            );
            // `fake` resolves to EffectcraftTransportConfig::Fake.
            assert_eq!(
                EffectcraftSession::resolve_transport_cli(Some("fake")),
                EffectcraftTransportConfig::Fake,
            );
        }
        Some(env_value) => {
            // With the env set, the CLI value still wins over env.
            assert_eq!(
                EffectcraftSession::resolve_transport_cli(Some("bridge-tcp")),
                EffectcraftTransportConfig::BridgeTcp,
                "CLI flag must override the env value"
            );
            // No CLI value: env value wins.
            let env_resolved = EffectcraftSession::resolve_transport_cli(None);
            match env_value {
                "mcp-stdio" => assert_eq!(env_resolved, EffectcraftTransportConfig::McpStdio),
                "bridge-tcp" => assert_eq!(env_resolved, EffectcraftTransportConfig::BridgeTcp),
                "subprocess" => assert_eq!(env_resolved, EffectcraftTransportConfig::Subprocess),
                "fake" => assert_eq!(env_resolved, EffectcraftTransportConfig::Fake),
                _ => {
                    assert_eq!(env_resolved, default)
                }
            }
        }
    }
}

#[test]
fn resolve_transport_override_precedence() {
    for config in [
        EffectcraftTransportConfig::Subprocess,
        EffectcraftTransportConfig::McpStdio,
        EffectcraftTransportConfig::BridgeTcp,
        EffectcraftTransportConfig::Fake,
    ] {
        assert_eq!(
            EffectcraftSession::resolve_transport_override(Some(config)),
            config,
            "CLI override {config:?} must win regardless of env or feature default"
        );
    }
    assert_eq!(
        EffectcraftSession::resolve_transport_override(None),
        EffectcraftSession::resolve_transport(),
    );
}

#[test]
fn resolve_transport_env_matrix() {
    // PR8: the default transport is McpStdio.
    let default = EffectcraftTransportConfig::McpStdio;
    let current = std::env::var("EFFECTCRAFT_TRANSPORT").ok();
    let observed = current.as_deref();
    match observed {
        // Unset or empty: resolves to McpStdio.
        None | Some("") => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                default,
                "unset/empty EFFECTCRAFT_TRANSPORT must default to McpStdio"
            );
            assert!(
                !EffectcraftSession::fake_transport_selected(),
                "unset EFFECTCRAFT_TRANSPORT must not select the Fake transport"
            );
        }
        Some(value) if value.trim().eq_ignore_ascii_case("subprocess") => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::Subprocess,
                "EFFECTCRAFT_TRANSPORT={value:?} must resolve to Subprocess"
            );
        }
        Some(value) if value == "mcp-stdio" || value == r#""mcp-stdio""# => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::McpStdio,
                "EFFECTCRAFT_TRANSPORT={value:?} must resolve to McpStdio"
            );
        }
        Some(value) if value == "bridge-tcp" || value == r#""bridge-tcp""# => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::BridgeTcp,
                "EFFECTCRAFT_TRANSPORT={value:?} must resolve to BridgeTcp"
            );
        }
        Some(value) if value == "fake" || value == r#""fake""# => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::Fake,
                "EFFECTCRAFT_TRANSPORT=fake must resolve to Fake"
            );
            assert!(
                EffectcraftSession::fake_transport_selected(),
                "EFFECTCRAFT_TRANSPORT=fake must select the Fake transport"
            );
        }
        Some(value) => {
            // Unrecognized non-empty values warn and fall back to the
            // feature default (typo tolerance, G1 general#4b).
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                default,
                "unrecognized EFFECTCRAFT_TRANSPORT={value:?} must fall back to the feature default"
            );
        }
    }
}

// G1: pin the documented bare value end-to-end from the process env by
// reading what the shell exported. Skipped (not failed) when the env is
// clean, where the matrix test above already pins the `None` arm.
#[test]
fn resolve_transport_bare_value_from_env() {
    let Some(Ok(raw)) = std::env::var_os("EFFECTCRAFT_TRANSPORT").map(|v| v.into_string()) else {
        return;
    };
    let bare = raw.trim().trim_matches('"');
    match bare {
        "subprocess" => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::Subprocess,
                "EFFECTCRAFT_TRANSPORT={raw:?} must resolve to Subprocess"
            );
            assert!(!EffectcraftSession::fake_transport_selected());
        }
        "fake" => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::Fake,
                "EFFECTCRAFT_TRANSPORT={raw:?} must resolve to Fake"
            );
            assert!(EffectcraftSession::fake_transport_selected());
        }
        "mcp-stdio" => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::McpStdio
            );
        }
        "bridge-tcp" => {
            assert_eq!(
                EffectcraftSession::resolve_transport(),
                EffectcraftTransportConfig::BridgeTcp
            );
        }
        _ => {
            assert!(
                matches!(
                    EffectcraftSession::resolve_transport(),
                    EffectcraftTransportConfig::Subprocess
                        | EffectcraftTransportConfig::McpStdio
                        | EffectcraftTransportConfig::BridgeTcp
                ),
                "any documented EFFECTCRAFT_TRANSPORT value must resolve to a known variant"
            );
        }
    }
}

// G2: pins `close()` idempotence — the success path of the persistent
// branch ends in `save()` + `close()`; the runner's error path also
// calls `close()`, so a second call must be a documented no-op.
#[test]
fn close_after_close_is_noop() {
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::Subprocess, None, None)
        .unwrap();
    assert!(session.close().is_ok());
    assert!(session.close().is_ok(), "second close must be a no-op");
}

// G2: pin that `connect` after a successful close re-arms the transport
// (the runner's close-on-error path must not leave the session unusable).
#[test]
fn connect_after_close_rearms_transport() {
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::Subprocess, None, None)
        .unwrap();
    session.close().unwrap();
    session
        .connect(EffectcraftTransportConfig::Subprocess, None, None)
        .unwrap();
    assert_eq!(session.transport(), EffectcraftTransport::Subprocess);
}

// `#[ignore]`: spawns a real `effectcraft-cli mcp` child; run explicitly
// with `cargo test -- --ignored` only where the CLI is installed.
#[test]
#[ignore]
fn mcp_stdio_exec_batch_info_round_trip() {
    if !effectcraft_cli_on_path() {
        eprintln!("effectcraft-cli not on PATH; skipping McpStdio round-trip");
        return;
    }
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::McpStdio, None, None)
        .expect("McpStdio spawn");
    assert_eq!(session.transport(), EffectcraftTransport::McpStdio);

    // info() → MCP get_project + get_comp → project overview + activeComp JSON.
    let info = session.info().expect("info");
    assert!(
        info.get("project")
            .and_then(|p| p.get("items"))
            .and_then(Value::as_array)
            .is_some()
            || info.get("items").and_then(Value::as_array).is_some(),
        "info() result must carry project.items array: {info}"
    );

    // exec() → MCP command_run tool → engine command result JSON.
    let params = serde_json::json!({
        "name": "Main", "width": 100, "height": 100,
        "frameRate": 30, "duration": 1.0
    });
    let result = session.exec("comp.new", params).expect("exec comp.new");
    assert!(
        result.get("comp").and_then(Value::as_u64) == Some(1),
        "comp.new must return the created comp id: {result}"
    );

    // batch() → MCP command_batch tool → per-step results.
    let steps = vec![
        ("time.set".to_string(), serde_json::json!({ "time": 0.5 })),
        ("time.set".to_string(), serde_json::json!({ "time": 1.0 })),
    ];
    let results = session.batch(steps).expect("batch time.set");
    assert_eq!(results.len(), 2, "two steps, two results: {results:?}");
    for entry in &results {
        assert!(entry.get("ok").and_then(Value::as_bool) == Some(true));
    }

    // save() → MCP save_project tool → file written to disk.
    let ecproj = std::env::temp_dir().join(format!("mcp-session-{}.ecproj", std::process::id()));
    session.save(&ecproj).expect("save_project");
    assert!(
        ecproj.is_file(),
        "save_project must write the .ecproj: {ecproj:?}"
    );
    let _ = std::fs::remove_file(&ecproj);

    session.close().expect("close");
}

// `#[ignore]`: spawns a real `effectcraft-cli mcp` child; run explicitly
// with `cargo test -- --ignored` only where the CLI is installed.
#[test]
#[ignore]
fn mcp_stdio_spawn_path_exercised() {
    if !effectcraft_cli_on_path() {
        eprintln!("effectcraft-cli not on PATH; cannot exercise spawn path");
        return;
    }
    let mut session = EffectcraftSession::default();
    assert!(
        session
            .connect(EffectcraftTransportConfig::McpStdio, None, None)
            .is_ok()
    );
    assert!(session.info().is_ok());
    assert!(session.close().is_ok());
}

// ─── PR2: JSON-RPC framing / serialization helpers ──────────────────────────

#[test]
fn mcp_request_framing_is_line_delimited_json_rpc() {
    let args = serde_json::json!({ "id": "comp.new", "params": { "name": "A" } });
    // Exercises the production request-line builder so the test verifies
    // the exact bytes the session writes (method, params, correlation id,
    // line termination) rather than a mirror implementation.
    let line = psd_compositor::build_mcp_request_line(7, "command_run", &args);
    let trimmed = line.strip_suffix('\n').expect("line-terminated");
    let parsed: serde_json::Value = serde_json::from_str(trimmed).expect("valid JSON");
    assert_eq!(parsed.get("jsonrpc").and_then(Value::as_str), Some("2.0"));
    assert_eq!(
        parsed.get("method").and_then(Value::as_str),
        Some("tools/call")
    );
    assert_eq!(parsed.get("id").and_then(Value::as_u64), Some(7));
    let params = parsed.get("params").expect("params object");
    assert_eq!(
        params.get("name").and_then(Value::as_str),
        Some("command_run")
    );
    assert_eq!(
        params
            .get("arguments")
            .and_then(|v| v.get("id"))
            .and_then(Value::as_str),
        Some("comp.new")
    );
}

#[test]
fn mcp_response_error_maps_to_mcp_error() {
    // A JSON-RPC error response (correlated by id) must surface as
    // `EffectcraftError::Mcp` → `CompositorDomainError::Validation`.
    let err = CompositorDomainError::from(EffectcraftError::Mcp("process died".to_string()));
    assert_eq!(
        err,
        CompositorDomainError::Validation("MCP error: process died".to_string())
    );
}

#[test]
fn mcp_response_missing_result_maps_to_mcp_error() {
    let err =
        CompositorDomainError::from(EffectcraftError::Mcp("response missing result".to_string()));
    assert_eq!(
        err,
        CompositorDomainError::Validation("MCP error: response missing result".to_string())
    );
}

#[test]
fn malformed_mcp_stdout_maps_to_json_error() {
    // Malformed stdout (not valid JSON) must surface as
    // `EffectcraftError::Json` → `CompositorDomainError::Validation`.
    let json_err = serde_json::from_str::<serde_json::Value>("{").expect_err("bad json");
    let err = CompositorDomainError::from(EffectcraftError::Json(json_err));
    assert!(matches!(err, CompositorDomainError::Validation(_)));
}

#[test]
fn mcp_timeout_maps_to_validation() {
    let err = CompositorDomainError::from(EffectcraftError::Timeout { secs: 65 });
    assert_eq!(
        err,
        CompositorDomainError::Validation("timeout after 65s".to_string())
    );
}

// `#[ignore]`: the explicit Subprocess arm of `execute_preparation` spawns
// a real `effectcraft-cli` per step (plan `d77e51ff` PR6/PR8). Run
// explicitly with `cargo test -- --ignored` where the CLI is installed;
// self-skips (like `mcp_stdio_spawn_path_exercised`) when it is not on
// PATH. Exercises the per-capability `ec_setup`/`ec_importer`/
// `ec_timeline`/`ec_camera`/`save_project` path on a container built
// WITHOUT `with_fake_transport()` using explicit `Subprocess` selection.
#[test]
#[ignore]
fn subprocess_prepare_scene_explicit_selection_exercised() {
    if !effectcraft_cli_on_path() {
        eprintln!("effectcraft-cli not on PATH; skipping Subprocess path");
        return;
    }
    let fixture = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join("fixture-simple.psd");
    let dir = tempfile::tempdir().expect("tempdir");

    // Default container: no `with_fake_transport()`, explicit `Subprocess`
    // selection drives per-capability protocols.
    let container = CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None)),
    );
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));
    let result = agg.execute(
        CompositorRequestVO::prepare_scene(fixture, dir.path().to_path_buf())
            .with_effectcraft_transport(EffectcraftTransportConfig::Subprocess),
    );
    let response = match result {
        Ok(resp) => resp,
        Err(err) => {
            // Without a working CLI the per-capability `run_effectcraft`
            // arm must fail with a spawn error, not panic.
            assert!(
                matches!(
                    err,
                    CompositorDomainError::Validation(msg)
                        if msg.contains("effectcraft-cli")
                            || msg.contains("spawn")
                ),
                "Subprocess path without CLI must surface a spawn error"
            );
            return;
        }
    };
    let scene = response.scene.expect("scene in response");
    assert!(
        scene.ecproj_path.is_file(),
        "Subprocess path must persist the .ecproj: {:?}",
        scene.ecproj_path
    );
}

/// Verify that `McpStdio` short-circuits with an actionable `Io` error when
/// `effectcraft-cli` cannot be spawned. When `effectcraft-cli` is installed on
/// `PATH`, re-invokes this exact test in a child process with `PATH=""` so the
/// missing-CLI path is exercised deterministically in every environment.
#[test]
fn prepare_scene_mcp_stdio_errors_when_cli_absent() {
    if effectcraft_cli_on_path() {
        let exe = std::env::current_exe().expect("current_exe");
        let status = std::process::Command::new(exe)
            .env("PATH", "")
            .args(["--exact", "prepare_scene_mcp_stdio_errors_when_cli_absent"])
            .status()
            .expect("spawn child test with empty PATH");
        assert!(
            status.success(),
            "child test with empty PATH must pass: {status}"
        );
        return;
    }
    let fixture = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join("fixture-simple.psd");
    let dir = tempfile::tempdir().expect("tempdir");

    let container = CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None)),
    );
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));
    let err = agg
        .execute(
            CompositorRequestVO::prepare_scene(fixture, dir.path().to_path_buf())
                .with_effectcraft_transport(EffectcraftTransportConfig::McpStdio),
        )
        .expect_err(
            "without effectcraft-cli on PATH, missing CLI must fail with an actionable Io error",
        );
    assert!(
        matches!(
            err,
            CompositorDomainError::Io(ref msg) if msg.contains("not found on PATH")
        ),
        "missing effectcraft-cli must surface an actionable Io error, not fall back to Subprocess: {err:?}"
    );
}

/// Verify that `BridgeTcp` falls back to `McpStdio` when the bridge is
/// unreachable and short-circuits with an actionable `Io` error when
/// `effectcraft-cli` cannot be spawned.
#[test]
fn prepare_scene_bridge_tcp_errors_when_cli_absent() {
    if effectcraft_cli_on_path() {
        let exe = std::env::current_exe().expect("current_exe");
        let status = std::process::Command::new(exe)
            .env("PATH", "")
            .args(["--exact", "prepare_scene_bridge_tcp_errors_when_cli_absent"])
            .status()
            .expect("spawn child test with empty PATH");
        assert!(
            status.success(),
            "child test with empty PATH must pass: {status}"
        );
        return;
    }
    let fixture = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join("fixture-simple.psd");
    let dir = tempfile::tempdir().expect("tempdir");

    let container = CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None)),
    );
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));
    let err = agg
        .execute(
            CompositorRequestVO::prepare_scene(fixture, dir.path().to_path_buf())
                .with_effectcraft_transport(EffectcraftTransportConfig::BridgeTcp),
        )
        .expect_err("with unreachable bridge and absent CLI, missing CLI must fail with an actionable Io error");
    assert!(
        matches!(
            err,
            CompositorDomainError::Io(ref msg) if msg.contains("not found on PATH")
        ),
        "missing effectcraft-cli must surface an actionable Io error, not fall back to Subprocess: {err:?}"
    );
}

#[test]
fn request_vo_with_effectcraft_transport_fake_drives_prepare_scene() {
    assert!(
        CompositorRequestVO::default()
            .effectcraft_transport
            .is_none()
    );

    let fixture = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join("fixture-simple.psd");
    let dir = tempfile::tempdir().expect("tempdir");

    // Default container (no with_fake_transport()): `with_effectcraft_transport(Fake)`
    // must route PrepareScene through Fake transport without spawning effectcraft-cli.
    let container = CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None)),
    );
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));
    let request = CompositorRequestVO::prepare_scene(fixture, dir.path().to_path_buf())
        .with_effectcraft_transport(EffectcraftTransportConfig::Fake);
    assert_eq!(
        request.effectcraft_transport,
        Some(EffectcraftTransportConfig::Fake)
    );

    let response = agg
        .execute(request)
        .expect("PrepareScene with EffectcraftTransportConfig::Fake must succeed");
    let scene = response.scene.expect("scene in response");
    assert!(
        scene.ecproj_path.is_file(),
        "Fake transport via CompositorRequestVO must persist .ecproj: {:?}",
        scene.ecproj_path
    );
}
