//! Unit tests for the EffectCraft session (PR1 skeleton + PR2 McpStdio).

#[path = "fixture_recording_session.rs"]
pub mod recording_session;

use psd_animator::build_animator_orchestrator;
use psd_compositor::CompositorRequestVO;
use psd_compositor::capabilities_compositor_effectcraft_session::{
    EffectcraftError, EffectcraftSession,
};
use psd_compositor::capabilities_compositor_session_drive::CapabilitiesCompositorEffectcraftSessionDrive;
use psd_compositor::contract_compositor_protocol::{
    ICompositorEffectcraftSessionDriveProtocol, ICompositorEffectcraftSessionProtocol,
};
use psd_compositor::root_compositor_container::CompositorContainer;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_scripting::LayerManifest;
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};
use psd_shared::EffectcraftTransportConfig;
use serde_json::Value;
use std::path::Path;
use std::sync::Arc;

/// Minimal typed scripting-manifest layer entry for unit tests.
fn test_manifest_layer(id: &str, name: &str) -> LayerManifest {
    LayerManifest {
        id: id.to_owned(),
        name: name.to_owned(),
        bounds: psd_shared::taxonomy_common_vo::Rect2D::default(),
        visible: true,
        sequence_folder: String::new(),
        animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::None,
        motion: String::new(),
        source_direction: String::new(),
        visible_range: (0, 0),
        duration: 0.0,
        clip_duration: 0.0,
        blend_mode: "normal".to_owned(),
        mask_texture_path: None,
    }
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
    let mut session = EffectcraftSession::new(Box::new(
        psd_compositor::capabilities_compositor_effectcraft_mcp_transport::McpStdioTransport::new(),
    ));
    if !effectcraft_cli_on_path() {
        // effectcraft-cli not on PATH: McpStdio spawn must fail cleanly
        // with a Spawn error mapped to Io, not panic or hang.
        let result = session.connect(EffectcraftTransportConfig::McpStdio);
        assert!(
            matches!(result, Err(CompositorDomainError::Io(_))),
            "McpStdio connect without CLI must be an Io error: {result:?}"
        );
        return;
    }
    session
        .connect(EffectcraftTransportConfig::McpStdio)
        .unwrap();
    assert_eq!(session.transport(), EffectcraftTransportConfig::McpStdio);
    session.close().unwrap();
}

#[test]
fn container_wires_effectcraft_session_default_state() {
    // The container stores a fresh `EffectcraftSession::default()`; pin that
    // the wiring mirrors `new()` exactly (transport is `McpStdio`, the
    // not-connected default) so a silent change to the container's
    // construction is caught. This is a state pin: the getter hands out
    // `&EffectcraftSession`, so `exec` (which takes `&mut self`) cannot be
    // exercised through it. The behavioral half — a default session reports
    // not-connected — is covered by `default_session_without_connect_reports_not_connected`.
    let container = CompositorContainer::new();
    assert_eq!(
        container.effectcraft_session().transport(),
        EffectcraftTransportConfig::McpStdio
    );
}

#[test]
fn exec_reports_not_connected_skeleton() {
    let mut session = EffectcraftSession::default();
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
        CompositorDomainError::from(EffectcraftError::Timeout("timeout after 5s".to_string())),
        CompositorDomainError::Validation("timeout after 5s".to_string())
    );
    let json_err = serde_json::from_str::<serde_json::Value>("not json").expect_err("bad json");
    let json_display = json_err.to_string();
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Json(json_err)),
        CompositorDomainError::Validation(format!("JSON parse: {json_display}"))
    );
    assert_eq!(
        CompositorDomainError::from(EffectcraftError::Mcp("no mcp".to_string())),
        CompositorDomainError::Validation("MCP error: no mcp".to_string())
    );
}

// `EffectcraftTransportConfig::default()` is compile-verified by the `#[default]`
// attribute and pinned consumer-side by `default_resolves_to_mcp_stdio` in
// `crates/shared/src/taxonomy_effectcraft_transport_vo.rs`.

// ─── G1: EFFECTCRAFT_TRANSPORT env-matrix ───────────────────────────────────

// The workspace forbids `unsafe` (workspace.lints `unsafe_code = "forbid"`),
// and Edition 2024 makes `std::env::set_var`/`remove_var` unsafe — so the
// matrix cannot mutate the process env. Instead it observes the value the
// env already carries: in a clean test environment (CI and local) the
// variable is unset, so `resolve_transport(None)` must return `McpStdio`
// for the unset value, while every other documented value resolves to
// its variant.
//
// PR8 note: `resolve_transport(cli_value)` with a valid CLI value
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
                EffectcraftSession::resolve_transport(Some("mcp-stdio")),
                EffectcraftTransportConfig::McpStdio,
                "CLI flag must resolve to McpStdio"
            );
            // Unrecognized CLI value falls back to the default (McpStdio).
            assert_eq!(
                EffectcraftSession::resolve_transport(Some("bogus")),
                default,
                "unrecognized CLI value must fall back to the default (McpStdio)"
            );
            // `fake` resolves to EffectcraftTransportConfig::Fake.
            assert_eq!(
                EffectcraftSession::resolve_transport(Some("fake")),
                EffectcraftTransportConfig::Fake,
            );
        }
        Some(env_value) => {
            // No CLI value: env value wins.
            let env_resolved = EffectcraftSession::resolve_transport(None);
            match env_value {
                "mcp-stdio" => assert_eq!(env_resolved, EffectcraftTransportConfig::McpStdio),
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
        EffectcraftTransportConfig::McpStdio,
        EffectcraftTransportConfig::Fake,
    ] {
        assert_eq!(
            EffectcraftSession::resolve_transport(Some(config.as_cli_value())),
            config,
            "CLI override {config:?} must win regardless of env or feature default"
        );
    }
    // The None arm must fall back to the env/default resolution. The ambient
    // `EFFECTCRAFT_TRANSPORT` env var is outside test control, so tolerate
    // both the default and a recognized env value.
    let expected_env_or_default = match std::env::var("EFFECTCRAFT_TRANSPORT") {
        Ok(raw) if !raw.trim().is_empty() => {
            EffectcraftTransportConfig::parse_cli_value(raw.trim(), true).unwrap_or_default()
        }
        _ => EffectcraftTransportConfig::default(),
    };
    assert_eq!(
        EffectcraftSession::resolve_transport(None),
        expected_env_or_default,
        "None must resolve via the env/default precedence"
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
                EffectcraftSession::resolve_transport(None),
                default,
                "unset/empty EFFECTCRAFT_TRANSPORT must default to McpStdio"
            );
            assert!(
                !EffectcraftSession::fake_transport_selected(),
                "unset EFFECTCRAFT_TRANSPORT must not select the Fake transport"
            );
        }
        Some(value) if value == "mcp-stdio" || value == r#""mcp-stdio""# => {
            assert_eq!(
                EffectcraftSession::resolve_transport(None),
                EffectcraftTransportConfig::McpStdio,
                "EFFECTCRAFT_TRANSPORT={value:?} must resolve to McpStdio"
            );
        }
        Some(value) if value == "fake" || value == r#""fake""# => {
            assert_eq!(
                EffectcraftSession::resolve_transport(None),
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
                EffectcraftSession::resolve_transport(None),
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
        "fake" => {
            assert_eq!(
                EffectcraftSession::resolve_transport(None),
                EffectcraftTransportConfig::Fake,
                "EFFECTCRAFT_TRANSPORT={raw:?} must resolve to Fake"
            );
            assert!(EffectcraftSession::fake_transport_selected());
        }
        "mcp-stdio" => {
            assert_eq!(
                EffectcraftSession::resolve_transport(None),
                EffectcraftTransportConfig::McpStdio
            );
        }
        _ => {
            assert!(
                matches!(
                    EffectcraftSession::resolve_transport(None),
                    EffectcraftTransportConfig::McpStdio | EffectcraftTransportConfig::Fake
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
    let mut session = EffectcraftSession::with_fake_transport();
    assert!(session.close().is_ok());
    assert!(session.close().is_ok(), "second close must be a no-op");
}

// G2: pin that `connect` after a successful close re-arms the transport
// (the runner's close-on-error path must not leave the session unusable).
#[test]
fn connect_after_close_rearms_transport() {
    let mut session = EffectcraftSession::with_fake_transport();
    session.connect(EffectcraftTransportConfig::Fake).unwrap();
    session.close().unwrap();
    session.connect(EffectcraftTransportConfig::Fake).unwrap();
    assert_eq!(session.transport(), EffectcraftTransportConfig::Fake);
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
    let mut session = EffectcraftSession::new(Box::new(
        psd_compositor::capabilities_compositor_effectcraft_mcp_transport::McpStdioTransport::new(),
    ));
    session
        .connect(EffectcraftTransportConfig::McpStdio)
        .expect("McpStdio spawn");
    assert_eq!(session.transport(), EffectcraftTransportConfig::McpStdio);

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
    let mut session = EffectcraftSession::new(Box::new(
        psd_compositor::capabilities_compositor_effectcraft_mcp_transport::McpStdioTransport::new(),
    ));
    assert!(
        session
            .connect(EffectcraftTransportConfig::McpStdio)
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
    let err =
        CompositorDomainError::from(EffectcraftError::Timeout("timeout after 65s".to_string()));
    assert_eq!(
        err,
        CompositorDomainError::Validation("timeout after 65s".to_string())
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

    let container = CompositorContainer::new()
        .with_fake_transport()
        .with_aggregates(
            Arc::new(build_scripting_orchestrator(
                Arc::new(CapabilitiesPsdAdapter::new()),
                Arc::new(CapabilitiesLayerClassifier::new()),
                Arc::new(CapabilitiesTimelineCalculator::new()),
                Arc::new(CapabilitiesManifestWriter::new()),
            )),
            Arc::new(build_animator_orchestrator(None, None, None, None)),
        );
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));
    let err = agg
        .execute(
            CompositorRequestVO::prepare_scene(fixture, dir.path().to_path_buf())
                .with_effectcraft_transport(EffectcraftTransportConfig::McpStdio),
        )
        .expect_err("explicit MCP must override injected fake and fail when CLI is absent");
    assert!(
        matches!(
            err,
            CompositorDomainError::Io(ref msg) if msg.contains("not found on PATH")
        ),
        "missing effectcraft-cli must surface an actionable Io error: {err:?}"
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
        Arc::new(build_animator_orchestrator(None, None, None, None)),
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

    // Each manifest layer is imported separately by the simulator, so keyframes
    // cannot silently collapse onto one synthetic EffectCraft layer.
    let manifest: Value =
        serde_json::from_slice(&std::fs::read(&scene.scripting_manifest_path).unwrap()).unwrap();
    let layers = manifest["layers"].as_array().unwrap();
    assert!(
        layers.len() >= 2,
        "fixture must exercise distinct layer bindings"
    );
    let saved: Value = serde_json::from_slice(&std::fs::read(&scene.ecproj_path).unwrap()).unwrap();
    let names = saved["manifest_layer_names"].as_array().unwrap();
    assert_eq!(names.len(), layers.len());
    let added = saved["added_layers"].as_array().unwrap();
    assert!(added.len() >= layers.len());
    let ids: std::collections::HashSet<_> = added
        .iter()
        .take(layers.len())
        .map(|layer| layer["id"].as_u64().unwrap())
        .collect();
    assert_eq!(ids.len(), layers.len());
    for (name, layer) in names.iter().zip(layers) {
        assert_eq!(name, &layer["name"]);
    }

    // Flat work-dir layout invariant: prepare_scene writes all manifests
    // (scripting, camera, brush, drag, animator) directly into the work dir
    // and must never create a `manifest/` subdirectory. A nested
    // `work_dir/manifest/` directory would break the single-level layout
    // that downstream consumers (debug work dirs, render jobs) rely on.
    let manifest_subdir = dir.path().join("manifest");
    assert!(
        !manifest_subdir.exists(),
        "prepare_scene must not create a manifest/ subdirectory; layout must stay flat"
    );
    for name in [
        "scripting-manifest.json",
        "camera-manifest.json",
        "brush-manifest.json",
        "drag-manifest.json",
    ] {
        assert!(
            dir.path().join(name).is_file(),
            "prepare_scene must write {name} flat into the work dir"
        );
    }
}

#[test]
fn drive_persistent_session_enables_3d_switches_for_camera_manifest_three_d_layers() {
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::taxonomy_compositor_vo::SessionPreparationParams;
    use serde_json::json;

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj_path = dir.path().join("out.ecproj");
    let source_path = dir.path().join("in.psd");
    std::fs::write(&source_path, b"fake psd").unwrap();
    let camera_manifest = dir.path().join("camera-manifest.json");
    std::fs::write(
        &camera_manifest,
        serde_json::to_string(&json!({
            "camera_keyframes": [],
            "three_d_layers": ["Layer 1", "GhostLayer"]
        }))
        .unwrap(),
    )
    .unwrap();
    let brush_manifest = dir.path().join("brush-manifest.json");
    let drag_manifest = dir.path().join("drag-manifest.json");

    let manifest_layers: Vec<LayerManifest> = vec![test_manifest_layer("layer_1", "Layer 1")];

    let mut session = EffectcraftSession::with_fake_transport();
    let drive = CapabilitiesCompositorEffectcraftSessionDrive::new();
    let mask_reveal = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let camera = psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera::new();

    let params = SessionPreparationParams {
        ecproj_path: &ecproj_path,
        source_path: &source_path,
        fps_f64: 30.0,
        duration_sec: 2.0,
        total_frames: 60,
        manifest_layers: &manifest_layers,
        manifest_canvas: None,
        camera_manifest_path: &camera_manifest,
        brush_manifest_path: &brush_manifest,
        drag_manifest_path: &drag_manifest,
    };

    drive
        .drive_session_preparation(
            &mut session,
            &|| Ok(()),
            &mask_reveal,
            &camera,
            psd_compositor::contract_compositor_protocol::EffectcraftManifestApplySeams {
                drag_apply: &psd_compositor::capabilities_compositor_effectcraft_drag_apply::CapabilitiesCompositorEffectcraftDragApply::new(),
                brush_apply: &psd_compositor::capabilities_compositor_effectcraft_brush_apply::CapabilitiesCompositorEffectcraftBrushApply::new(),
            },
            params,
        )
        .expect("drive must succeed");

    // The matched "Layer 1" entry got threeD enabled and motionBlur disabled on
    // the fake layer 1; "GhostLayer" is unmatched and adds no switches.
    // The import loop records the two switch-on calls; the drive's
    // three_d_layers enforcement is a no-op duplicate.
    let saved_raw = std::fs::read_to_string(&ecproj_path).expect("read persisted .ecproj");
    let saved: serde_json::Value = serde_json::from_str(&saved_raw).expect("parse .ecproj");
    assert!(
        saved["comp_switch_calls"]
            .as_array()
            .expect("composition switches recorded")
            .iter()
            .any(|call| call["switch"] == "motionBlur" && call["value"] == false),
        "generated composition must have motion blur disabled"
    );
    let switches = saved["switch_calls"]
        .as_array()
        .expect("switch_calls recorded");
    // Every recorded switch must be on layer 1; no unmatched entry may
    // add switches on any other layer.
    assert!(
        switches
            .iter()
            .all(|s| s["layers"] == serde_json::json!([1])),
        "unmatched three_d_layers entries must not enable switches on other layers: {switches:?}"
    );
    let three_d: Vec<_> = switches
        .iter()
        .filter(|s| s["switch"] == "threeD" && s["value"] == true)
        .collect();
    let motion_blur: Vec<_> = switches
        .iter()
        .filter(|s| s["switch"] == "motionBlur" && s["value"] == false)
        .collect();
    assert!(
        !three_d.is_empty(),
        "matched three_d_layers entry must enable the threeD switch: {switches:?}"
    );
    assert!(
        !motion_blur.is_empty(),
        "matched three_d_layers entry must disable the motionBlur switch: {switches:?}"
    );
}

// S2: capsule-name binding path — a brush manifest with one motion-bearing
// layer produces a `BrushReveal_layer_1` shape; a camera manifest listing
// that shape name in `three_d_layers` must resolve the shape id and enable
// the threeD and motionBlur switches on it end-to-end.
#[test]
fn drive_persistent_session_resolves_brush_capsule_shape_name_in_three_d_layers() {
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::taxonomy_compositor_vo::SessionPreparationParams;
    use serde_json::json;

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj_path = dir.path().join("out.ecproj");
    let source_path = dir.path().join("in.psd");
    std::fs::write(&source_path, b"fake psd").unwrap();

    // Camera manifest lists both the imported layer and the capsule shape name.
    let camera_manifest = dir.path().join("camera-manifest.json");
    std::fs::write(
        &camera_manifest,
        serde_json::to_string(&json!({
            "camera_keyframes": [],
            "three_d_layers": ["Layer 1", "BrushReveal_layer_1"]
        }))
        .unwrap(),
    )
    .unwrap();

    // Brush manifest: one motion-bearing layer (id layer_1, name "Layer 1").
    let brush_manifest = dir.path().join("brush-manifest.json");
    std::fs::write(
        &brush_manifest,
        serde_json::to_string(&json!({
            "brush_layers": {
                "Layer 1": {
                    "name": "layer_1",
                    "animation_type": "brush",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 0, "opacity": 1.0, "scale": 0.0, "position": { "x": 10.0, "y": 20.0, "z": 0.0 } },
                        { "frame": 30, "opacity": 1.0, "scale": 0.0, "position": { "x": 200.0, "y": 200.0, "z": 0.0 } }
                    ]
                }
            }
        }))
        .unwrap(),
    )
    .unwrap();

    // Drag manifest is intentionally absent: the reader's is_file() guard
    // no-ops it, so the drag path is not exercised by this test.
    let drag_manifest = dir.path().join("drag-manifest.json");
    let manifest_layers: Vec<LayerManifest> = vec![LayerManifest {
        visible_range: (1, 60),
        ..test_manifest_layer("layer_1", "Layer 1")
    }];

    let mut session = EffectcraftSession::with_fake_transport();
    let drive = CapabilitiesCompositorEffectcraftSessionDrive::new();
    let mask_reveal = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let camera =
        psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera::new();

    let params = SessionPreparationParams {
        ecproj_path: &ecproj_path,
        source_path: &source_path,
        fps_f64: 30.0,
        duration_sec: 2.0,
        total_frames: 60,
        manifest_layers: &manifest_layers,
        manifest_canvas: None,
        camera_manifest_path: &camera_manifest,
        brush_manifest_path: &brush_manifest,
        drag_manifest_path: &drag_manifest,
    };

    drive
        .drive_session_preparation(
            &mut session,
            &|| Ok(()),
            &mask_reveal,
            &camera,
            psd_compositor::contract_compositor_protocol::EffectcraftManifestApplySeams {
                drag_apply: &psd_compositor::capabilities_compositor_effectcraft_drag_apply::CapabilitiesCompositorEffectcraftDragApply::new(),
                brush_apply: &psd_compositor::capabilities_compositor_effectcraft_brush_apply::CapabilitiesCompositorEffectcraftBrushApply::new(),
            },
            params,
        )
        .expect("drive must succeed");

    let saved_raw = std::fs::read_to_string(&ecproj_path).expect("read persisted .ecproj");
    let saved: Value = serde_json::from_str(&saved_raw).expect("parse .ecproj");

    // The fake transport assigns the first shape id 100.
    let shape_id = 100u32;
    let switches = saved["switch_calls"]
        .as_array()
        .expect("switch_calls recorded");
    let matched: Vec<_> = switches
        .iter()
        .filter(|s| s["layers"] == serde_json::json!([shape_id]))
        .collect();
    assert!(
        matched
            .iter()
            .any(|s| s["switch"] == "threeD" && s["value"] == true),
        "capsule shape layer must have threeD switch enabled: {switches:?}"
    );
    assert!(
        matched
            .iter()
            .any(|s| s["switch"] == "motionBlur" && s["value"] == false),
        "capsule shape layer must have motionBlur switch disabled: {switches:?}"
    );

    // The shape layer is recorded by the fake transport under "shapes".
    let shapes = saved["shapes"].as_array().expect("shapes recorded");
    assert!(
        shapes
            .iter()
            .any(|s| s["id"] == shape_id && s["name"] == "BrushReveal_layer_1"),
        "capsule shape layer must be recorded as BrushReveal_layer_1: {shapes:?}"
    );

    // The reveal grows the capsule and moves its center over the brush motion.
    let keyframes = saved["keyframes"].as_array().expect("keyframes recorded");
    let brush_times: Vec<_> = keyframes
        .iter()
        .filter(|k| k["layer"] != shape_id && k["path"] == "transform/position")
        .map(|k| k["time"].as_f64().unwrap())
        .collect();
    assert_eq!(brush_times, [1.0 / 30.0, 1.0]);
    for (path, dimensions) in [
        ("contents/group/contents/rect/size", 2),
        ("transform/position", 3),
    ] {
        let keys: Vec<_> = keyframes
            .iter()
            .filter(|k| k["layer"] == shape_id && k["path"] == path)
            .collect();
        assert_eq!(keys.len(), brush_times.len());
        for &time in &brush_times {
            assert!(
                keys.iter().any(|k| k["time"] == time
                    && k["value"]
                        .as_array()
                        .is_some_and(|v| v.len() == dimensions && v.iter().all(Value::is_number))),
                "capsule must have a {dimensions}-component {path} key at {time}s: {keys:?}"
            );
        }
        assert_ne!(keys[0]["value"], keys[1]["value"], "{path} must animate");
    }
}

#[test]
fn drive_persistent_session_applies_blend_modes_by_imported_layer_position() {
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::taxonomy_compositor_vo::SessionPreparationParams;
    use serde_json::json;

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj_path = dir.path().join("out.ecproj");
    let source_path = dir.path().join("in.psd");
    std::fs::write(&source_path, b"fake psd").unwrap();
    let camera_manifest = dir.path().join("camera-manifest.json");
    std::fs::write(
        &camera_manifest,
        serde_json::to_string(&json!({
            "camera_keyframes": [],
            "three_d_layers": []
        }))
        .unwrap(),
    )
    .unwrap();
    let brush_manifest = dir.path().join("brush-manifest.json");
    let drag_manifest = dir.path().join("drag-manifest.json");

    let manifest_layers = [
        LayerManifest {
            blend_mode: "multiply".to_owned(),
            ..test_manifest_layer("layer_1", "[FX]")
        },
        LayerManifest {
            blend_mode: "overlay".to_owned(),
            ..test_manifest_layer("layer_2", "[FX]")
        },
        LayerManifest {
            blend_mode: "soft_light".to_owned(),
            ..test_manifest_layer("layer_3", "[FX]")
        },
        LayerManifest {
            blend_mode: "screen".to_owned(),
            ..test_manifest_layer("layer_4", "Legacy")
        },
    ];

    let mut session = recording_session::RecordingSession::with_imported_psd_layers(vec![
        json!({"name": "[FX]", "blendMode": "Normal"}),
        json!({"name": "[FX] 2", "blendMode": "Overlay"}),
        json!({"name": "[FX] 3", "blendMode": "Soft Light"}),
        json!({"name": "Legacy"}),
    ]);
    let drive = CapabilitiesCompositorEffectcraftSessionDrive::new();
    let mask_reveal = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let camera = psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera::new();

    let params = SessionPreparationParams {
        ecproj_path: &ecproj_path,
        source_path: &source_path,
        fps_f64: 30.0,
        duration_sec: 2.0,
        total_frames: 60,
        manifest_layers: &manifest_layers,
        manifest_canvas: None,
        camera_manifest_path: &camera_manifest,
        brush_manifest_path: &brush_manifest,
        drag_manifest_path: &drag_manifest,
    };

    drive
        .drive_session_preparation(
            &mut session,
            &|| Ok(()),
            &mask_reveal,
            &camera,
            psd_compositor::contract_compositor_protocol::EffectcraftManifestApplySeams {
                drag_apply: &psd_compositor::capabilities_compositor_effectcraft_drag_apply::CapabilitiesCompositorEffectcraftDragApply::new(),
                brush_apply: &psd_compositor::capabilities_compositor_effectcraft_brush_apply::CapabilitiesCompositorEffectcraftBrushApply::new(),
            },
            params,
        )
        .expect("drive must succeed");

    let blend_calls: Vec<_> = session
        .calls
        .into_iter()
        .filter_map(|(command, params)| (command == "layer.setBlendMode").then_some(params))
        .collect();

    // EffectCraft renamed the three same-named PSD layers. The first layer
    // must keep Normal despite a conflicting manifest entry. Only the layer
    // without imported blendMode metadata falls back to the manifest.
    assert_eq!(
        blend_calls,
        [
            json!({"layers": [106], "mode": "Screen"}),
            json!({"layers": [105], "mode": "Soft Light"}),
            json!({"layers": [104], "mode": "Overlay"}),
        ],
    );
}
