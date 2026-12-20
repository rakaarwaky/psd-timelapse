//! EffectCraft transport utility helpers (MCP stdio framing & Bridge TCP).
//!
//! Pure/stateless helpers extracted from `capabilities_compositor_effectcraft_session.rs`
//! to keep session implementation files below the AES301 size threshold and to
//! allow direct unit testing of MCP payload parsing and spawn arguments.

use crate::taxonomy_compositor_error::CompositorDomainError;
use hmac::{Hmac, Mac};
use serde_json::{Value, json};
use sha2::Sha256;
use std::io::{BufReader, Write};
use std::net::TcpStream;

/// Arguments passed when spawning headless `effectcraft-cli mcp`.
///
/// `/` is passed for `--automation-read-root` and `--automation-write-root`
/// because `psd-timelapse` accepts arbitrary user-supplied PSD paths, reads
/// shared assets from the repo/binary tree, and writes `.ecproj` files to
/// arbitrary workspace or `/tmp` paths. `effectcraft-cli` (v0.27.0) accepts a
/// single root per flag, so `/` avoids rejecting valid cross-directory paths.
/// Note: this grants the spawned headless `effectcraft-cli` child process
/// filesystem read/write access across `/`.
#[must_use]
pub const fn mcp_spawn_args() -> [&'static str; 6] {
    [
        "mcp",
        "--headless",
        "--automation-read-root",
        "/",
        "--automation-write-root",
        "/",
    ]
}

/// Build the JSON-RPC 2.0 `tools/call` request line for one MCP tool.
///
/// The integration test in `crates/compositor/tests/unit_compositor_session.rs`
/// exercises this exact production framing (method, params, correlation id,
/// line termination) rather than a reimplementation.
#[must_use]
pub fn build_mcp_request_line(id: u64, tool: &str, args: &Value) -> String {
    let request = json!({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": { "name": tool, "arguments": args },
        "id": id,
    });
    let line = serde_json::to_string(&request).unwrap_or_else(|_| String::new());
    format!("{line}\n")
}

/// Parse the `result` object from an MCP `tools/call` response.
///
/// Checks `isError == true` *before* parsing `content[0].text` as JSON so
/// plain-text MCP error messages surface as `CompositorDomainError::Validation`
/// with `"MCP error: ..."` rather than a JSON parse error. Empty text yields
/// `Value::Null`.
///
/// # Errors
///
/// Returns `CompositorDomainError::Validation` when `content[0].text` is
/// missing, `isError == true`, or non-empty non-error text fails to parse as JSON.
pub fn parse_mcp_tool_payload(result: &Value) -> Result<Value, CompositorDomainError> {
    let text = result
        .get("content")
        .and_then(Value::as_array)
        .and_then(|items| items.iter().find_map(|item| item.get("text")))
        .and_then(Value::as_str)
        .ok_or_else(|| {
            CompositorDomainError::Validation(
                "MCP error: MCP result has no text content".to_owned(),
            )
        })?;
    if result.get("isError").and_then(Value::as_bool) == Some(true) {
        return Err(CompositorDomainError::Validation(format!(
            "MCP error: {text}"
        )));
    }
    if text.trim().is_empty() {
        return Ok(Value::Null);
    }
    serde_json::from_str(text)
        .map_err(|e| CompositorDomainError::Validation(format!("JSON parse: {e}")))
}

/// Run the HMAC challenge handshake over an already-connected `TcpStream`.
///
/// Protocol: server sends a JSON nonce line, client responds with the
/// hex-encoded HMAC-SHA256 of the nonce keyed by the auth token. The
/// server replies with `{"ok":true}` on success.
///
/// # Errors
///
/// Returns `CompositorDomainError` when the handshake fails or is rejected.
pub fn run_bridge_handshake(
    mut conn: TcpStream,
    token: &str,
) -> Result<TcpStream, CompositorDomainError> {
    {
        let stream = conn
            .try_clone()
            .map_err(|e| CompositorDomainError::Io(e.to_string()))?;
        stream
            .set_read_timeout(Some(std::time::Duration::from_secs(15)))
            .map_err(|e| CompositorDomainError::Io(e.to_string()))?;
        let mut nonce_line = String::new();
        let mut reader = BufReader::new(stream);
        let bytes = std::io::BufRead::read_line(&mut reader, &mut nonce_line)
            .map_err(|e| CompositorDomainError::Io(e.to_string()))?;
        if bytes == 0 {
            return Err(CompositorDomainError::Validation(
                "bridge error: bridge closed before nonce".to_owned(),
            ));
        }
        let nonce_value: Value = serde_json::from_str(nonce_line.trim())
            .map_err(|e| CompositorDomainError::Validation(format!("JSON parse: {e}")))?;
        let nonce: &str = nonce_value
            .get("nonce")
            .and_then(Value::as_str)
            .ok_or_else(|| {
                CompositorDomainError::Validation("bridge error: bridge nonce missing".to_owned())
            })?;

        let mut mac = Hmac::<Sha256>::new_from_slice(token.as_bytes()).map_err(|_| {
            CompositorDomainError::Validation("bridge error: HMAC key init failed".to_owned())
        })?;
        Mac::update(&mut mac, nonce.as_bytes());
        let tag = Mac::finalize(mac).into_bytes();
        let tag_hex: String = tag.iter().map(|b| format!("{b:02x}")).collect();

        let write_line = format!("{tag_hex}\n");
        conn.write_all(write_line.as_bytes()).map_err(|e| {
            CompositorDomainError::Validation(format!("bridge error: handshake write failed: {e}"))
        })?;
        conn.set_read_timeout(None)
            .map_err(|e| CompositorDomainError::Io(e.to_string()))?;
    }

    let mut ok_line = String::new();
    let mut ok_reader = BufReader::new(conn);
    let ok_bytes = std::io::BufRead::read_line(&mut ok_reader, &mut ok_line)
        .map_err(|e| CompositorDomainError::Io(e.to_string()))?;
    if ok_bytes == 0 {
        return Err(CompositorDomainError::Validation(
            "bridge error: bridge closed after challenge".to_owned(),
        ));
    }
    let ok_value: Value = serde_json::from_str(ok_line.trim())
        .map_err(|e| CompositorDomainError::Validation(format!("JSON parse: {e}")))?;
    let ok = ok_value.get("ok").and_then(Value::as_bool).unwrap_or(false);
    if !ok {
        return Err(CompositorDomainError::Validation(
            "bridge error: bridge handshake rejected".to_owned(),
        ));
    }
    Ok(ok_reader.into_inner())
}

/// Resolve the bridge auth token.
///
/// Precedence (caller first, env fallback):
/// 1. Caller-supplied `token` (non-empty).
/// 2. `EFFECTCRAFT_CONTROL_TOKEN` env var.
/// 3. `~/.config/effectcraft/control/<port>.token` file.
#[must_use]
pub fn resolve_bridge_token(addr: &str, token: Option<&str>) -> Option<String> {
    if let Some(t) = token {
        let trimmed = t.trim();
        if !trimmed.is_empty() {
            return Some(trimmed.to_owned());
        }
    }
    if let Ok(env_token) = std::env::var("EFFECTCRAFT_CONTROL_TOKEN") {
        let trimmed = env_token.trim();
        if !trimmed.is_empty() {
            return Some(trimmed.to_owned());
        }
    }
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
