//! EffectCraft session capability.
//!
//! `connect` resolves the `EffectcraftTransportConfig` to the internal
//! transport enum. `McpStdio` lands in PR2 and Subprocess delegation in
//! PR5; PR3 implements the `BridgeTcp` path: a persistent TCP connection
//! to `effectcraft --control PORT` with an HMAC-SHA256 challenge
//! handshake, JSON-lines request/response, and automatic fallback to
//! `McpStdio` on connect/handshake failure.
//!
//! Implements `ICompositorEffectcraftSessionProtocol` (AES403).

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use hmac::{Hmac, Mac};
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use serde_json::{Value, json};
use sha2::Sha256;
use std::io::{BufReader, Write};
use std::net::{Shutdown, TcpStream};
use std::path::Path;

type HmacSha256 = Hmac<Sha256>;

// Copied from EffectCraft effectcraft-automation BridgeClient (MIT, private
// source; re-sync manually on protocol changes).

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Internal runtime transport enum (owned by `EffectcraftSession`).
///
/// `Fake` is test-only and not part of `EffectcraftTransportConfig`; it
/// lands with the `EffectcraftSession::fake()` helper in PR4.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum EffectcraftTransport {
    /// Spawn a fresh `effectcraft-cli` per call (current behaviour).
    #[default]
    Subprocess,
    /// Persistent `effectcraft-cli mcp` over stdio (headless).
    McpStdio,
    /// Persistent TCP bridge to `effectcraft --control` GUI.
    BridgeTcp,
}

/// Persistent EffectCraft session.
///
/// Implements `ICompositorEffectcraftSessionProtocol`. The `connect`
/// helper resolves `EffectcraftTransportConfig` to `EffectcraftTransport`.
/// Production callers use `EffectcraftTransportConfig` only.
///
/// `Default` means not connected yet: the transport kind defaults to
/// `Subprocess`, and command methods report not-connected until
/// `connect` is called.
#[derive(Default, Debug)]
pub struct EffectcraftSession {
    /// Selected transport kind; read by every command method.
    transport: EffectcraftTransport,
    /// Bridge connection handle (used when transport == `BridgeTcp`).
    bridge_conn: Option<TcpStream>,
    /// Bridge address string, e.g. `"127.0.0.1:9877"`.
    bridge_addr: Option<String>,
    /// Bridge auth token (from token file, env var, or caller-supplied).
    bridge_token: Option<String>,
}

/// Effect type unifying subprocess, MCP, and bridge failures.
///
/// Internal to the capabilities layer. Carries infrastructure payloads
/// (`io::Error`, `serde_json::Error`, `String`). Mapped to
/// `CompositorDomainError` at the `ICompositorEffectcraftSessionProtocol`
/// boundary.
///
/// `Bridge` is produced on handshake or connection failures in PR3;
/// `Mcp`/`Json`/`Timeout` by PR2; `Spawn` by PR2/PR5.
#[derive(Debug, thiserror::Error)]
pub enum EffectcraftError {
    #[error("spawn failed: {0}")]
    Spawn(std::io::Error),
    #[error("transport not connected")]
    NotConnected,
    #[error("MCP error: {0}")]
    Mcp(String),
    #[error("bridge error: {0}")]
    Bridge(String),
    #[error("JSON parse: {0}")]
    Json(serde_json::Error),
    #[error("IO: {0}")]
    Io(std::io::Error),
    #[error("timeout after {secs}s")]
    Timeout { secs: u64 },
}

impl From<EffectcraftError> for CompositorDomainError {
    fn from(e: EffectcraftError) -> Self {
        match e {
            EffectcraftError::Spawn(err) | EffectcraftError::Io(err) => {
                CompositorDomainError::Io(err.to_string())
            }
            other => CompositorDomainError::Validation(other.to_string()),
        }
    }
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftSessionProtocol for EffectcraftSession {
    fn connect(
        &mut self,
        config: EffectcraftTransportConfig,
        addr: Option<&str>,
        token: Option<&str>,
    ) -> Result<(), CompositorDomainError> {
        // McpStdio spawn lands in PR2; Subprocess delegation in PR5.
        // PR3: BridgeTcp runs the HMAC challenge handshake over TCP.
        match config {
            EffectcraftTransportConfig::Subprocess => {
                self.transport = EffectcraftTransport::Subprocess;
            }
            EffectcraftTransportConfig::McpStdio => {
                self.transport = EffectcraftTransport::McpStdio;
            }
            EffectcraftTransportConfig::BridgeTcp => {
                // `connect_bridge` sets `self.transport` on success OR
                // fallback; read it back to avoid overwriting the fallback.
                self.connect_bridge(addr, token)?;
            }
        }
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        self.send_request(&json!({ "id": command, "params": params }))
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        let items: Vec<Value> = steps
            .into_iter()
            .map(|(id, params)| json!({ "id": id, "params": params }))
            .collect();
        let response = self.send_request(&json!({ "steps": items }))?;
        match response {
            Value::Array(results) => Ok(results),
            _ => Ok(vec![response]),
        }
    }

    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        self.send_request(&json!({ "command": "info" }))
    }

    fn save(&mut self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        let response = self.send_request(&json!({
            "command": "file.save",
            "params": { "path": ecproj_path.to_string_lossy() }
        }))?;
        match response {
            Value::Bool(ok) if !ok => {
                Err(EffectcraftError::Bridge("save rejected by server".to_string()).into())
            }
            _ => Ok(()),
        }
    }

    fn close(&mut self) -> Result<(), CompositorDomainError> {
        if let Some(conn) = self.bridge_conn.as_mut() {
            let _ = conn.shutdown(Shutdown::Both);
        }
        self.bridge_conn = None;
        Ok(())
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl EffectcraftSession {
    /// Return the resolved transport kind (observable after `connect`).
    #[must_use]
    pub fn transport(&self) -> EffectcraftTransport {
        self.transport
    }
}

impl EffectcraftSession {
    /// Connect to the bridge TCP endpoint and run the HMAC challenge handshake.
    ///
    /// Resolves the auth token from the caller-supplied value, the
    /// `EFFECTCRAFT_CONTROL_TOKEN` env var, or the token file at
    /// `~/.config/effectcraft/control/<port>.token` (file-first, env fallback).
    /// On any failure the session falls back to `McpStdio` with a warning.
    fn connect_bridge(
        &mut self,
        addr: Option<&str>,
        token: Option<&str>,
    ) -> Result<(), CompositorDomainError> {
        let Some(addr) = addr else {
            // Missing addr: fall back rather than erroring, so the caller
            // still gets a usable (non-bridge) session.
            tracing::warn!("BridgeTcp requires addr; falling back to MCP stdio");
            self.transport = EffectcraftTransport::McpStdio;
            return Ok(());
        };

        let resolved_token = match resolve_bridge_token(addr, token) {
            Some(t) => t,
            None => {
                tracing::warn!("no bridge auth token available; falling back to MCP stdio");
                self.transport = EffectcraftTransport::McpStdio;
                return Ok(());
            }
        };

        let conn_result: Result<TcpStream, EffectcraftError> = TcpStream::connect(addr)
            .map_err(|e| EffectcraftError::Bridge(format!("TCP connect failed: {e}")))
            .and_then(|conn| run_bridge_handshake(conn, &resolved_token));
        match conn_result {
            Ok(conn) => {
                self.bridge_conn = Some(conn);
                self.bridge_addr = Some(addr.to_owned());
                self.bridge_token = Some(resolved_token);
                self.transport = EffectcraftTransport::BridgeTcp;
                Ok(())
            }
            Err(e) => {
                tracing::warn!("Bridge connect failed: {e}; falling back to MCP stdio");
                self.transport = EffectcraftTransport::McpStdio;
                Ok(())
            }
        }
    }

    /// Send one JSON-lines request over the bridge connection and read the reply.
    ///
    /// Returns `EffectcraftError::Bridge("connection lost")` if the TCP
    /// stream has been dropped (read 0 bytes or write error).
    fn send_request(&mut self, request: &Value) -> Result<Value, CompositorDomainError> {
        let conn = self
            .bridge_conn
            .as_mut()
            .ok_or(EffectcraftError::NotConnected)?;

        let mut payload = serde_json::to_string(request).map_err(EffectcraftError::Json)?;
        payload.push('\n');
        conn.write_all(payload.as_bytes())
            .map_err(|e| EffectcraftError::Bridge(format!("connection lost: {e}")))?;

        let mut reader = BufReader::new(conn.try_clone().map_err(EffectcraftError::Io)?);
        let mut line = String::new();
        let bytes = std::io::BufRead::read_line(&mut reader, &mut line)
            .map_err(|e| EffectcraftError::Bridge(format!("bridge read failed: {e}")))?;
        if bytes == 0 {
            return Err(EffectcraftError::Bridge("connection lost".to_string()).into());
        }
        let trimmed = line.trim();
        if trimmed.is_empty() {
            return Err(EffectcraftError::Bridge("connection lost".to_string()).into());
        }
        let value: Value = serde_json::from_str(trimmed).map_err(EffectcraftError::Json)?;
        match value.get("error") {
            Some(Value::String(msg)) if !msg.is_empty() => {
                return Err(EffectcraftError::Bridge(format!("bridge error: {msg}")).into());
            }
            _ => {}
        }
        Ok(value)
    }
}

/// Run the HMAC challenge handshake over an already-connected `TcpStream`.
///
/// Protocol: server sends a JSON nonce line, client responds with the
/// hex-encoded HMAC-SHA256 of the nonce keyed by the auth token. The
/// server replies with `{"ok":true}` on success.
///
/// Copied from EffectCraft effectcraft-automation BridgeClient (MIT,
/// private source; re-sync manually on protocol changes).
fn run_bridge_handshake(mut conn: TcpStream, token: &str) -> Result<TcpStream, EffectcraftError> {
    // Set a generous read timeout so the handshake does not hang indefinitely
    // when the server is unresponsive. The timeout is applied on a cloned
    // handle (shared fd) and cleared on the original before returning.
    {
        let stream = conn.try_clone().map_err(EffectcraftError::Io)?;
        stream
            .set_read_timeout(Some(std::time::Duration::from_secs(15)))
            .map_err(EffectcraftError::Io)?;
        let mut nonce_line = String::new();
        let mut reader = BufReader::new(stream);
        let bytes = std::io::BufRead::read_line(&mut reader, &mut nonce_line)
            .map_err(EffectcraftError::Io)?;
        if bytes == 0 {
            return Err(EffectcraftError::Bridge(
                "bridge closed before nonce".to_string(),
            ));
        }
        // The nonce line is a JSON object: {"nonce":"<hex-string>"}.
        let nonce_value: Value =
            serde_json::from_str(nonce_line.trim()).map_err(EffectcraftError::Json)?;
        let nonce: &str = nonce_value
            .get("nonce")
            .and_then(Value::as_str)
            .ok_or_else(|| EffectcraftError::Bridge("bridge nonce missing".to_string()))?;

        let mut mac = HmacSha256::new_from_slice(token.as_bytes())
            .map_err(|_| EffectcraftError::Bridge("HMAC key init failed".to_string()))?;
        Mac::update(&mut mac, nonce.as_bytes());
        let tag = Mac::finalize(mac).into_bytes();
        let tag_hex: String = tag.iter().map(|b| format!("{b:02x}")).collect();

        let write_line = format!("{tag_hex}\n");
        conn.write_all(write_line.as_bytes())
            .map_err(|e| EffectcraftError::Bridge(format!("handshake write failed: {e}")))?;
        conn.set_read_timeout(None).map_err(EffectcraftError::Io)?;
    }

    let mut ok_line = String::new();
    let mut ok_reader = BufReader::new(conn);
    let ok_bytes =
        std::io::BufRead::read_line(&mut ok_reader, &mut ok_line).map_err(EffectcraftError::Io)?;
    if ok_bytes == 0 {
        return Err(EffectcraftError::Bridge(
            "bridge closed after challenge".to_string(),
        ));
    }
    let ok_value: Value = serde_json::from_str(ok_line.trim()).map_err(EffectcraftError::Json)?;
    let ok = ok_value.get("ok").and_then(Value::as_bool).unwrap_or(false);
    if !ok {
        return Err(EffectcraftError::Bridge(
            "bridge handshake rejected".to_string(),
        ));
    }
    let conn = ok_reader.into_inner();
    Ok(conn)
}

/// Resolve the bridge auth token.
///
/// Precedence (store-first, env fallback — mirrors `utility_common_auth.rs`
/// pattern):
/// 1. Caller-supplied `token` (non-empty).
/// 2. `EFFECTCRAFT_CONTROL_TOKEN` env var.
/// 3. `~/.config/effectcraft/control/<port>.token` file (path constructed
///    from the port parsed out of `addr`).
///
/// Returns `None` when no source yields a usable token.
fn resolve_bridge_token(addr: &str, token: Option<&str>) -> Option<String> {
    // Store-first: caller-supplied token.
    if let Some(t) = token {
        let trimmed = t.trim();
        if !trimmed.is_empty() {
            return Some(trimmed.to_owned());
        }
    }
    // Env fallback.
    if let Ok(env_token) = std::env::var("EFFECTCRAFT_CONTROL_TOKEN") {
        let trimmed = env_token.trim();
        if !trimmed.is_empty() {
            return Some(trimmed.to_owned());
        }
    }
    // Token file: ~/.config/effectcraft/control/<port>.token
    let port = addr.rsplit(':').next()?.trim().parse::<u16>().ok()?;
    let home = std::env::var("HOME").ok()?;
    let path = std::path::PathBuf::from(home)
        .join(".config")
        .join("effectcraft")
        .join("control")
        .join(format!("{port}.token"));
    let content = std::fs::read_to_string(path).ok()?;
    let trimmed = content.trim();
    if trimmed.is_empty() {
        return None;
    }
    Some(trimmed.to_owned())
}
