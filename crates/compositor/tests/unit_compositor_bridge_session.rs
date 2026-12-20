//! PR3: BridgeTcp handshake, JSON-lines exec, and close tests.
//!
//! These tests spin up a real TCP server on localhost (port 0) that mimics
//! the `effectcraft --control` handshake: it sends a JSON nonce, verifies
//! the HMAC-SHA256 response, and then serves JSON-lines requests. No
//! external EffectCraft GUI or CLI is required.

use psd_compositor::capabilities_compositor_effectcraft_session::{
    EffectcraftSession, EffectcraftTransport,
};
use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::EffectcraftTransportConfig;
use serde_json::{Value, json};
use std::io::{BufRead, Write};
use std::net::TcpListener;
use std::sync::mpsc;
use std::thread;

fn effectcraft_cli_on_path() -> bool {
    std::env::var_os("PATH")
        .map(|paths| std::env::split_paths(&paths).any(|dir| dir.join("effectcraft-cli").is_file()))
        .unwrap_or(false)
}

// ── Test helpers ──────────────────────────────────────────────────────────────

/// Start a minimal bridge TCP server in a background thread.
///
/// The server:
/// 1. Accepts one connection.
/// 2. Sends `{"nonce":"<32-hex>"}` to the client.
/// 3. Reads one line (the client's HMAC-SHA256 hex digest of the nonce
///    keyed by `auth_token`) and replies `{"ok":true}`.
/// 4. Serves JSON-lines requests: reads `{"id":...}`, replies `{"result":...}`.
/// 5. Sends the received request lines over a channel so the test can
///    assert on them, then exits.
fn start_bridge_server(auth_token: &str, request_tx: mpsc::Sender<Vec<String>>) -> String {
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind listener");
    let addr = listener.local_addr().expect("local addr");
    let addr_str = addr.to_string();
    let token_owned = auth_token.to_owned();

    thread::spawn(move || {
        let (mut conn, _) = listener.accept().expect("accept");
        // Step 1: send nonce.
        let nonce = "0123456789abcdef0123456789abcdef";
        let nonce_json = format!(r#"{{"nonce":"{nonce}"}}"#);
        conn.write_all(nonce_json.as_bytes()).expect("send nonce");
        conn.write_all(b"\n").expect("send nonce newline");

        // Step 2: read the HMAC line and verify it.
        let mut line = String::new();
        {
            let mut reader = std::io::BufReader::new(&conn);
            reader.read_line(&mut line).expect("read hmac line");
        }
        let expected_mac = hex_hmac_sha256(&token_owned, nonce);
        let got_mac = line.trim().to_string();
        let ok_json = if got_mac == expected_mac {
            r#"{"ok":true}"#.to_string()
        } else {
            r#"{"ok":false}"#.to_string()
        };
        conn.write_all(ok_json.as_bytes()).expect("send ok");
        conn.write_all(b"\n").expect("send ok newline");

        // Step 3: serve JSON-lines requests until the client disconnects.
        // Read on a cloned handle (shared fd) wrapped in `BufReader`, write on
        // the original so the borrow checker does not see simultaneous
        // `&conn` / `&mut conn`.
        let mut requests: Vec<String> = Vec::new();
        let mut read_side = std::io::BufReader::new(conn.try_clone().expect("clone for reads"));
        loop {
            let mut req_line = String::new();
            match read_side.read_line(&mut req_line) {
                Ok(0) => break,
                Ok(_) => {
                    let trimmed = req_line.trim().to_string();
                    if trimmed.is_empty() {
                        continue;
                    }
                    requests.push(trimmed.clone());
                    let reply = r#"{"result":true}"#;
                    if conn.write_all(reply.as_bytes()).is_err() {
                        break;
                    }
                    let _ = conn.write_all(b"\n");
                }
                Err(_) => break,
            }
        }
        let _ = request_tx.send(requests);
    });

    addr_str
}

/// Compute the lowercase hex HMAC-SHA256 of `message` keyed by `key`.
///
/// Mirrors the computation in `capabilities_compositor_effectcraft_session.rs`.
fn hex_hmac_sha256(key: &str, message: &str) -> String {
    use hmac::{Hmac, Mac};
    use sha2::Sha256;

    type HmacSha256 = Hmac<Sha256>;
    let mut mac = HmacSha256::new_from_slice(key.as_bytes()).expect("hmac key");
    mac.update(message.as_bytes());
    let tag = mac.finalize().into_bytes();
    tag.iter().map(|b| format!("{b:02x}")).collect()
}

// ── Tests ─────────────────────────────────────────────────────────────────────

#[test]
fn bridge_tcp_connect_handshake_and_exec() {
    let (tx, rx) = mpsc::channel();
    let addr_str = start_bridge_server("test-token-abc", tx);

    let mut session = EffectcraftSession::default();
    session
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some(&addr_str),
            Some("test-token-abc"),
        )
        .expect("bridge connect should succeed");
    assert_eq!(
        session.transport(),
        EffectcraftTransport::BridgeTcp,
        "handshake should leave transport at BridgeTcp"
    );

    let result = session
        .exec("comp.new", json!({"name": "TestComp"}))
        .expect("exec should succeed");
    assert_eq!(result, json!({"result": true}));

    session.close().expect("close should succeed");

    let requests = rx.recv().expect("server should report requests");
    assert!(!requests.is_empty(), "at least one request expected");
    let first: Value = serde_json::from_str(&requests[0]).expect("parse first request");
    assert_eq!(first.get("id"), Some(&json!("comp.new")));
}

#[test]
fn bridge_tcp_exec_connection_lost_returns_bridge_error() {
    // Bind and immediately drop the listener so the client connects to a
    // closed port -> handshake fails -> falls back to McpStdio (succeeds if
    // effectcraft-cli is on PATH, or returns Io spawn error if absent).
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
    let addr_str = listener.local_addr().expect("addr").to_string();
    drop(listener);

    let mut session = EffectcraftSession::default();
    let res = session.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some(&addr_str),
        Some("tok"),
    );
    if effectcraft_cli_on_path() {
        res.expect("fallback to McpStdio must succeed when effectcraft-cli is on PATH");
        assert_eq!(session.transport(), EffectcraftTransport::McpStdio);
        session.close().expect("close");
    } else {
        assert!(
            matches!(res, Err(CompositorDomainError::Io(_))),
            "fallback without effectcraft-cli must surface Io spawn error: {res:?}"
        );
    }
    // After close() or failed connect(), `exec` reports not-connected.
    let err = session.exec("comp.new", Value::Null).unwrap_err();
    assert!(
        err.to_string().contains("not connected") || err.to_string().contains("MCP"),
        "exec error: {err}"
    );
}

#[test]
fn bridge_tcp_wrong_token_falls_back_to_mcp_stdio() {
    // The server authenticates with "good-token"; the client presents
    // "bad-token", so the HMAC check returns {"ok":false} and the session
    // falls back to McpStdio (or returns Io spawn error if CLI is absent).
    let (_tx, rx) = mpsc::channel::<Vec<String>>();
    let addr_str = start_bridge_server("good-token", _tx);

    let mut session = EffectcraftSession::default();
    let res = session.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some(&addr_str),
        Some("bad-token"),
    );
    if effectcraft_cli_on_path() {
        res.expect("fallback to McpStdio must succeed when CLI is on PATH");
        assert_eq!(
            session.transport(),
            EffectcraftTransport::McpStdio,
            "wrong-token handshake must downgrade to McpStdio"
        );
        session.close().expect("close");
    } else {
        assert!(
            matches!(res, Err(CompositorDomainError::Io(_))),
            "wrong-token fallback without CLI must return Io spawn error: {res:?}"
        );
    }
    // The server's loop exits as soon as the client disconnects after
    // the handshake rejection.
    let _ = rx.recv();
}

#[test]
fn bridge_tcp_token_env_var_fallback() {
    // No real server: use a port that is not listening. When the token is
    // missing (no env var, no file), connect_bridge falls back to McpStdio
    // (succeeds if CLI is on PATH, or returns Io spawn error if absent).
    let mut session = EffectcraftSession::default();
    let result = session.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some("127.0.0.1:1"),
        None,
    );
    if effectcraft_cli_on_path() {
        assert!(
            result.is_ok(),
            "fallback should succeed with CLI on PATH: {result:?}"
        );
        assert_eq!(session.transport(), EffectcraftTransport::McpStdio);
        session.close().expect("close");
    } else {
        assert!(
            matches!(result, Err(CompositorDomainError::Io(_))),
            "fallback without CLI must return Io spawn error: {result:?}"
        );
    }
}

#[test]
fn bridge_tcp_batch_over_tcp() {
    let (tx, rx) = mpsc::channel();
    let addr_str = start_bridge_server("batch-token", tx);

    let mut session = EffectcraftSession::default();
    session
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some(&addr_str),
            Some("batch-token"),
        )
        .expect("connect");

    let steps = vec![
        ("comp.new".to_string(), json!({"name": "B"})),
        ("layer.setSwitch".to_string(), json!({"layer": 1})),
    ];
    let results = session.batch(steps).expect("batch should succeed");
    assert_eq!(results.len(), 1); // server returns one flat result

    session.close().expect("close");
    let _ = rx.recv();
}

#[test]
fn bridge_tcp_info_and_save_over_tcp() {
    let (tx, _rx) = mpsc::channel();
    let addr_str = start_bridge_server("info-token", tx);

    let mut session = EffectcraftSession::default();
    session
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some(&addr_str),
            Some("info-token"),
        )
        .expect("connect");

    let info = session.info().expect("info");
    assert_eq!(info, json!({"result": true}));

    // `save` sends `{"command":"file.save","params":{...}}`; the mock server
    // replies `{"result":true}`, which is not `Value::Bool(false)`, so
    // save returns `Ok(())`.
    session
        .save(std::path::Path::new("/tmp/test.ecproj"))
        .expect("save");

    session.close().expect("close");
}

#[test]
fn bridge_tcp_connect_failure_falls_back_to_mcp_stdio() {
    // Use a port that is very unlikely to be listening.
    let mut session = EffectcraftSession::default();
    let result = session.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some("127.0.0.1:1"),
        Some("tok"),
    );
    // Connection refused -> fallback to McpStdio (succeeds if CLI is on PATH,
    // or returns Io spawn error if absent).
    if effectcraft_cli_on_path() {
        assert!(
            result.is_ok(),
            "fallback should succeed with CLI on PATH: {result:?}"
        );
        assert_eq!(session.transport(), EffectcraftTransport::McpStdio);
        session.close().expect("close");
    } else {
        assert!(
            matches!(result, Err(CompositorDomainError::Io(_))),
            "fallback without CLI must return Io spawn error: {result:?}"
        );
    }
}
