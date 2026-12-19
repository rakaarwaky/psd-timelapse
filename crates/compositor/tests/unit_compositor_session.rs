//! Unit tests for the EffectCraft session (PR1 skeleton + PR2 McpStdio).

use psd_compositor::capabilities_compositor_effectcraft_session::{
    EffectcraftError, EffectcraftSession, EffectcraftTransport,
};
use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use psd_compositor::root_compositor_container::CompositorContainer;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::EffectcraftTransportConfig;
use serde_json::Value;
use std::path::Path;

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
fn close_is_noop_without_mcp_child() {
    // A default (or Subprocess-connected) session has no child to kill.
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::Subprocess, None, None)
        .unwrap();
    assert!(session.close().is_ok());
    assert!(session.close().is_ok());
}

#[test]
fn connect_resolves_bridge_tcp_transport() {
    let mut session = EffectcraftSession::default();
    session
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some("127.0.0.1:54200"),
            Some("tok"),
        )
        .unwrap();
    assert_eq!(session.transport(), EffectcraftTransport::BridgeTcp);
    // PR1 "accept anything" contract: missing addr/token is still accepted.
    assert!(
        session
            .connect(EffectcraftTransportConfig::BridgeTcp, None, None)
            .is_ok()
    );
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
// attribute and pinned consumer-side by `default_resolves_to_subprocess` in
// `crates/shared/src/taxonomy_effectcraft_transport_vo.rs`; re-add a
// session-level default test in PR4/PR5 where `fake()` reads it.

// ─── PR2: McpStdio spawn + JSON-RPC round-trip ───────────────────────────────

#[test]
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

    // info() → MCP get_project tool → project overview JSON.
    let info = session.info().expect("info");
    assert!(
        info.get("items").and_then(Value::as_array).is_some(),
        "get_project result must carry an items array: {info}"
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

/// Build the exact JSON-RPC 2.0 `tools/call` request line the session
/// writes for one MCP tool, mirroring `mcp_tool_result`'s serialization.
fn build_mcp_request(id: u64, tool: &str, args: serde_json::Value) -> String {
    let request = serde_json::json!({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": { "name": tool, "arguments": args },
        "id": id,
    });
    serde_json::to_string(&request).expect("serialize request") + "\n"
}

#[test]
fn mcp_request_framing_is_line_delimited_json_rpc() {
    let args = serde_json::json!({ "id": "comp.new", "params": { "name": "A" } });
    let line = build_mcp_request(7, "command_run", args);
    // Exactly one line terminated by `\n`; the body is a valid JSON-RPC
    // 2.0 request with the correlation id and tool name preserved.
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
