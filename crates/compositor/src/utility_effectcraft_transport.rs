//! EffectCraft transport utility helpers (MCP stdio framing).
//!
//! Pure/stateless helpers only (AES404): spawn arguments, request framing,
//! and payload parsing. The stateful `McpStdioTransport` (child process,
//! pipes, read deadline) lives in the session capability file
//! (`capabilities_compositor_effectcraft_session.rs`, ARCH-S1-003).

use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::{Value, json};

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
