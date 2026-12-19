//! Unit tests for the EffectCraft session skeleton (PR1).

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

#[test]
fn connect_resolves_mcp_stdio_transport() {
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::McpStdio, None, None)
        .unwrap();
    assert_eq!(session.transport(), EffectcraftTransport::McpStdio);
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
