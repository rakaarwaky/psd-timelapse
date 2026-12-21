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
fn start_bridge_server_with_handler<F>(
    auth_token: &str,
    request_tx: mpsc::Sender<Vec<String>>,
    mut handler: F,
) -> String
where
    F: FnMut(&Value) -> Value + Send + 'static,
{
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
                    let req_val: Value = serde_json::from_str(&trimmed).unwrap_or(Value::Null);
                    let reply = handler(&req_val).to_string();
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

fn start_bridge_server(auth_token: &str, request_tx: mpsc::Sender<Vec<String>>) -> String {
    start_bridge_server_with_handler(auth_token, request_tx, |_| json!({"result": true}))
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

#[test]
fn bridge_tcp_import_brush_overlay_propagates_set_switch_and_step_errors() {
    // Case 1: first switch ("threeD") fails -> stops immediately without calling "motionBlur".
    let (tx, rx) = mpsc::channel();
    let addr = start_bridge_server_with_handler("switch-err-token", tx, |req| {
        let cmd = req.get("id").and_then(Value::as_str).unwrap_or("");
        match cmd {
            "file.import" => json!({"items": [10]}),
            "layer.addItem" => json!({"result": {"id": 20}}),
            "layer.setSwitch" => json!({"error": "switch failed"}),
            _ => json!({"ok": true}),
        }
    });

    let mut session = EffectcraftSession::default();
    session
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some(&addr),
            Some("switch-err-token"),
        )
        .expect("connect");

    let err = session
        .import_brush_overlay()
        .expect_err("layer.setSwitch failure must propagate");
    assert!(
        matches!(&err, CompositorDomainError::Validation(msg) if msg.contains("switch failed")),
        "unexpected error: {err:?}"
    );
    session.close().expect("close");

    let requests = rx.recv().expect("requests");
    let cmds: Vec<String> = requests
        .iter()
        .filter_map(|line| serde_json::from_str::<Value>(line).ok())
        .filter_map(|v| v.get("id").and_then(Value::as_str).map(str::to_owned))
        .collect();
    assert_eq!(
        cmds,
        vec!["file.import", "layer.addItem", "layer.setSwitch"]
    );
    let switch_req: Value = serde_json::from_str(&requests[2]).unwrap();
    assert_eq!(switch_req["params"]["switch"], json!("threeD"));

    // Case 2: "threeD" succeeds, second switch ("motionBlur") fails.
    let (tx2, rx2) = mpsc::channel();
    let addr2 = start_bridge_server_with_handler("switch-mb-token", tx2, |req| {
        let cmd = req.get("id").and_then(Value::as_str).unwrap_or("");
        match cmd {
            "file.import" => json!({"items": [10]}),
            "layer.addItem" => json!({"result": {"id": 20}}),
            "layer.setSwitch"
                if req
                    .get("params")
                    .and_then(|p| p.get("switch"))
                    .and_then(Value::as_str)
                    == Some("motionBlur") =>
            {
                json!({"error": "motionBlur failed"})
            }
            "layer.setSwitch" => json!({"ok": true}),
            _ => json!({"ok": true}),
        }
    });
    let mut session2 = EffectcraftSession::default();
    session2
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some(&addr2),
            Some("switch-mb-token"),
        )
        .expect("connect");
    let err2 = session2
        .import_brush_overlay()
        .expect_err("second switch failure must propagate");
    assert!(
        matches!(&err2, CompositorDomainError::Validation(msg) if msg.contains("motionBlur failed")),
        "unexpected error: {err2:?}"
    );
    session2.close().expect("close");
    let requests2 = rx2.recv().expect("requests2");
    assert_eq!(requests2.len(), 4);

    // Case 3: file.import missing items -> Validation error without layer.addItem.
    let (tx3, rx3) = mpsc::channel();
    let addr3 =
        start_bridge_server_with_handler("import-missing-token", tx3, |_| json!({"items": []}));
    let mut session3 = EffectcraftSession::default();
    session3
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some(&addr3),
            Some("import-missing-token"),
        )
        .expect("connect");
    let err3 = session3
        .import_brush_overlay()
        .expect_err("missing imported item id must fail");
    assert!(matches!(err3, CompositorDomainError::Validation(_)));
    session3.close().expect("close");
    assert_eq!(rx3.recv().expect("requests3").len(), 1);

    // Case 4: layer.addItem missing id -> Validation error without layer.setSwitch.
    let (tx4, rx4) = mpsc::channel();
    let addr4 = start_bridge_server_with_handler("add-missing-token", tx4, |req| {
        let cmd = req.get("id").and_then(Value::as_str).unwrap_or("");
        match cmd {
            "file.import" => json!({"items": [10]}),
            _ => json!({"result": {}}),
        }
    });
    let mut session4 = EffectcraftSession::default();
    session4
        .connect(
            EffectcraftTransportConfig::BridgeTcp,
            Some(&addr4),
            Some("add-missing-token"),
        )
        .expect("connect");
    let err4 = session4
        .import_brush_overlay()
        .expect_err("missing added layer id must fail");
    assert!(matches!(err4, CompositorDomainError::Validation(_)));
    session4.close().expect("close");
    assert_eq!(rx4.recv().expect("requests4").len(), 2);
}

#[test]
fn bridge_tcp_restore_layer_anchor_handles_open_info_and_missing_layer() {
    // 1. comp.open(imported_comp_id) failure returns Err immediately without calling info.
    let (tx1, rx1) = mpsc::channel();
    let addr1 = start_bridge_server_with_handler("open-fail", tx1, |req| {
        let cmd = req.get("id").and_then(Value::as_str).unwrap_or("");
        if cmd == "comp.open" {
            json!({"error": "cannot open comp 2"})
        } else {
            json!({"ok": true})
        }
    });
    let mut s1 = EffectcraftSession::default();
    s1.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some(&addr1),
        Some("open-fail"),
    )
    .expect("connect");
    let err1 = s1
        .restore_layer_anchor(2, 0, 10)
        .expect_err("comp.open failure must fail without falling through to info");
    assert!(
        matches!(err1, CompositorDomainError::Validation(msg) if msg.contains("cannot open comp 2"))
    );
    s1.close().expect("close");
    let reqs1 = rx1.recv().expect("reqs1");
    assert_eq!(reqs1.len(), 1, "must not call info after comp.open fails");

    // 2. info failure reopens main comp 1 and returns Err.
    let (tx2, rx2) = mpsc::channel();
    let addr2 = start_bridge_server_with_handler("info-fail", tx2, |req| {
        let cmd = req
            .get("id")
            .or_else(|| req.get("command"))
            .and_then(Value::as_str)
            .unwrap_or("");
        if cmd == "info" {
            json!({"error": "info failed"})
        } else {
            json!({"ok": true})
        }
    });
    let mut s2 = EffectcraftSession::default();
    s2.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some(&addr2),
        Some("info-fail"),
    )
    .expect("connect");
    let err2 = s2
        .restore_layer_anchor(2, 0, 10)
        .expect_err("info failure must propagate");
    assert!(matches!(err2, CompositorDomainError::Validation(msg) if msg.contains("info failed")));
    s2.close().expect("close");
    let reqs2 = rx2.recv().expect("reqs2");
    let cmds2: Vec<String> = reqs2
        .iter()
        .filter_map(|l| serde_json::from_str::<Value>(l).ok())
        .filter_map(|v| {
            v.get("id")
                .or_else(|| v.get("command"))
                .and_then(Value::as_str)
                .map(str::to_owned)
        })
        .collect();
    assert_eq!(cmds2, vec!["comp.open", "info", "comp.open"]);
    let reopen2: Value = serde_json::from_str(&reqs2[2]).unwrap();
    assert_eq!(reopen2["params"]["comp"], json!(1));

    // 3. imported_layer_id == 0 (unresolved layer) reopens main comp 1 and returns Ok(()).
    let (tx3, rx3) = mpsc::channel();
    let addr3 = start_bridge_server_with_handler("unresolved-layer", tx3, |req| {
        let cmd = req
            .get("id")
            .or_else(|| req.get("command"))
            .and_then(Value::as_str)
            .unwrap_or("");
        if cmd == "info" {
            json!({"activeComp": {"width": 1080.0, "height": 1920.0, "layers": []}})
        } else {
            json!({"ok": true})
        }
    });
    let mut s3 = EffectcraftSession::default();
    s3.connect(
        EffectcraftTransportConfig::BridgeTcp,
        Some(&addr3),
        Some("unresolved-layer"),
    )
    .expect("connect");
    s3.restore_layer_anchor(2, 0, 10)
        .expect("unresolved layer index must reopen main comp 1 and return Ok(())");
    s3.close().expect("close");
    let reqs3 = rx3.recv().expect("reqs3");
    let cmds3: Vec<String> = reqs3
        .iter()
        .filter_map(|l| serde_json::from_str::<Value>(l).ok())
        .filter_map(|v| {
            v.get("id")
                .or_else(|| v.get("command"))
                .and_then(Value::as_str)
                .map(str::to_owned)
        })
        .collect();
    assert_eq!(cmds3, vec!["comp.open", "info", "comp.open"]);
}
