//! EffectCraft session capability.
//!
//! In PR2 the `McpStdio` transport is live: `connect` spawns
//! `effectcraft-cli mcp` headlessly, and `exec`/`batch`/`info`/`save`
//! speak JSON-RPC 2.0 over the child's stdio (line-delimited),
//! correlating responses by id under a 65s read deadline. `Subprocess`
//! mode delegates to the stateless `run_effectcraft` helper in PR5, and
//! the `BridgeTcp` handshake lands in PR3.
//!
//! The 65s deadline is enforced with a reader thread + channel: each
//! blocking `read_line` happens on a spawned thread that owns the
//! `BufReader`, and the main thread waits with `recv_timeout`. Chosen
//! over `set_read_timeout` (unavailable on child pipes in stable Rust)
//! and over a persistent reader loop (which would need a select-style
//! event source std does not expose for pipes). The reader is returned
//! to the session after each correlated read, so sequential calls keep
//! one reader; a timeout loses the reader (held by the blocked thread)
//! and the caller must reconnect.
//!
//! Implements `ICompositorEffectcraftSessionProtocol` (AES403).

use crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use serde_json::{Value, json};
use std::io::{BufReader, Write};
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};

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
/// helper resolves `EffectcraftTransportConfig` to `EffectcraftTransport`
/// and, for `McpStdio`, spawns the child MCP process. The `child`,
/// `stdin`, `reader`, and `next_id` fields carry the MCP transport
/// state (all `None`/`0` outside an `McpStdio` session).
///
/// `Default` means not connected yet: the transport kind defaults to
/// `Subprocess`, and command methods report not-connected until
/// `connect` is called.
#[derive(Debug, Default)]
pub struct EffectcraftSession {
    /// Selected transport kind; read by every command method.
    transport: EffectcraftTransport,
    /// Child `effectcraft-cli mcp` process (McpStdio only).
    child: Option<Child>,
    /// Child stdin pipe for writing JSON-RPC requests (McpStdio only).
    stdin: Option<std::process::ChildStdin>,
    /// Child stdout reader for JSON-RPC responses (McpStdio only).
    reader: Option<BufReader<std::process::ChildStdout>>,
    /// Next JSON-RPC correlation id (monotonic per session).
    next_id: u64,
}

/// Effect type unifying subprocess, MCP, and bridge failures.
///
/// Internal to the capabilities layer. Carries infrastructure payloads
/// (`io::Error`, `serde_json::Error`, `String`). Mapped to
/// `CompositorDomainError` at the `ICompositorEffectcraftSessionProtocol`
/// boundary.
///
/// `Spawn`/`Io` are produced by the McpStdio pipe I/O; `Mcp` and
/// `Timeout` by the JSON-RPC read loop; `Bridge` is forward surface for
/// PR3; `NotConnected` is produced when a command method runs before
/// `connect`.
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
        match config {
            EffectcraftTransportConfig::Subprocess => {
                self.transport = EffectcraftTransport::Subprocess;
            }
            EffectcraftTransportConfig::McpStdio => {
                self.connect_mcp_stdio()?;
            }
            EffectcraftTransportConfig::BridgeTcp => {
                // PR3: handshake stores addr/token.
                let _ = (addr, token);
                self.transport = EffectcraftTransport::BridgeTcp;
            }
        }
        Ok(())
    }

    fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::McpStdio => {
                // 1:1 mapping (plan d77e51ff, Open Question 2): the engine
                // command id and params feed the MCP `command_run` tool.
                let args = json!({ "id": command, "params": params });
                mcp_tool_result(self, "command_run", args)
            }
            EffectcraftTransport::Subprocess | EffectcraftTransport::BridgeTcp => {
                // Subprocess delegation to `run_effectcraft` and the
                // BridgeTcp handshake land in PR5/PR3; until then the
                // session reports not-connected for those transports.
                let _ = (command, params);
                Err(EffectcraftError::NotConnected.into())
            }
        }
    }

    fn batch(&mut self, steps: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::McpStdio => {
                // One MCP request carries every step; the server runs it
                // as a single engine.batch undo step.
                let step_objs: Vec<Value> = steps
                    .into_iter()
                    .map(|(id, params)| json!({ "id": id, "params": params }))
                    .collect();
                let args = json!({ "steps": step_objs });
                let result = mcp_tool_result(self, "command_batch", args)?;
                result
                    .get("results")
                    .and_then(Value::as_array)
                    .cloned()
                    .ok_or_else(|| {
                        CompositorDomainError::from(EffectcraftError::Mcp(
                            "command_batch response missing results".to_string(),
                        ))
                    })
            }
            EffectcraftTransport::Subprocess | EffectcraftTransport::BridgeTcp => {
                let _ = (steps,);
                Err(EffectcraftError::NotConnected.into())
            }
        }
    }

    fn info(&mut self) -> Result<Value, CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::McpStdio => mcp_tool_result(self, "get_project", json!({})),
            EffectcraftTransport::Subprocess | EffectcraftTransport::BridgeTcp => {
                // Subprocess maps to `run_effectcraft(ecproj, ["--json", "info"])`
                // in PR5; the session tracks no ecproj path yet, so until
                // then report not-connected.
                Err(EffectcraftError::NotConnected.into())
            }
        }
    }

    fn save(&mut self, ecproj_path: &Path) -> Result<(), CompositorDomainError> {
        match self.transport {
            EffectcraftTransport::McpStdio => {
                let args = json!({ "path": ecproj_path.display().to_string() });
                mcp_tool_result(self, "save_project", args)?;
                Ok(())
            }
            EffectcraftTransport::Subprocess | EffectcraftTransport::BridgeTcp => {
                let _ = (ecproj_path,);
                Err(EffectcraftError::NotConnected.into())
            }
        }
    }

    fn close(&mut self) -> Result<(), CompositorDomainError> {
        if let Some(mut child) = self.child.take() {
            child.kill().map_err(EffectcraftError::Io)?;
            child.wait().map_err(EffectcraftError::Io)?;
        }
        self.stdin = None;
        self.reader = None;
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

    /// Spawn the headless `effectcraft-cli mcp` child and arm the MCP
    /// pipe state (`child`, `stdin`, `reader`, `next_id`).
    fn connect_mcp_stdio(&mut self) -> Result<(), EffectcraftError> {
        let mut child = Command::new("effectcraft-cli")
            .arg("mcp")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .map_err(EffectcraftError::Spawn)?;
        let stdin = child
            .stdin
            .take()
            .ok_or_else(|| EffectcraftError::Mcp("child stdin handle unavailable".to_string()))?;
        let stdout = child
            .stdout
            .take()
            .ok_or_else(|| EffectcraftError::Mcp("child stdout handle unavailable".to_string()))?;
        self.child = Some(child);
        self.stdin = Some(stdin);
        self.reader = Some(BufReader::new(stdout));
        self.next_id = 0;
        self.transport = EffectcraftTransport::McpStdio;
        Ok(())
    }
}

/// Build the JSON-RPC 2.0 `tools/call` request line for one MCP tool.
///
/// The integration test in `crates/compositor/tests/unit_compositor_session.rs`
/// exercises this exact production framing (method, params, correlation id,
/// line termination) rather than a reimplementation.
pub fn build_mcp_request_line(id: u64, tool: &str, args: &Value) -> String {
    let request = json!({
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": { "name": tool, "arguments": args },
        "id": id,
    });
    serde_json::to_string(&request).expect("JSON-RPC request serialization cannot fail") + "\n"
}

/// Send one `tools/call` JSON-RPC request over the McpStdio pipes and
/// return the parsed engine result.
///
/// The request is written as one line to child stdin; the response is
/// read one line at a time from child stdout until the id correlates.
/// The server wraps tool payloads in a single text content entry whose
/// body is the engine JSON, so the text is parsed back into a `Value`
/// before returning (a JSON `null` payload yields `Value::Null`, not an
/// error).
fn mcp_tool_result(
    session: &mut EffectcraftSession,
    tool: &str,
    args: Value,
) -> Result<Value, CompositorDomainError> {
    let id = session.next_id;
    session.next_id += 1;
    let line = build_mcp_request_line(id, tool, &args);
    let stdin = session
        .stdin
        .as_mut()
        .ok_or(EffectcraftError::NotConnected)?;
    stdin
        .write_all(line.as_bytes())
        .map_err(EffectcraftError::Io)?;
    stdin.flush().map_err(EffectcraftError::Io)?;

    let reader = session
        .reader
        .take()
        .ok_or(EffectcraftError::NotConnected)?;
    // 65s read deadline: the server itself times out requests at 60s, so
    // the client budget exceeds the server's by 5s (plan d77e51ff §6).
    // `BufReader` over a child pipe has no `set_read_timeout` on stable
    // Rust, so the deadline is enforced with a reader thread that owns
    // the `BufReader`, blocks on `read_line`, and sends the result (and
    // the reader back, for the next line) via a channel; the main
    // thread waits with `recv_timeout`. On timeout the reader is lost
    // (held by the still-blocked thread); the session is broken and the
    // caller must reconnect.
    let deadline = Instant::now() + Duration::from_secs(65);
    let mut owned_reader = reader;
    let response_value;
    loop {
        let remaining = deadline
            .checked_duration_since(Instant::now())
            .ok_or(EffectcraftError::Timeout { secs: 65 })?;
        if remaining == Duration::ZERO {
            // The reader was moved into a still-blocked reader thread on
            // the previous iteration and cannot be recovered; the session
            // is broken. Leave `session.reader` unset so the next call
            // reports not-connected.
            return Err(EffectcraftError::Timeout { secs: 65 }.into());
        }
        // Spawn a reader thread that owns the `BufReader`, blocks on
        // `read_line`, and sends the result plus the reader back.
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let mut buf = String::new();
            let result = std::io::BufRead::read_line(&mut owned_reader, &mut buf);
            // I/O errors surface as a zero-byte read: the main side
            // reports "process died" (pipe closed/failed).
            let n: usize = result.unwrap_or_default();
            let _ = tx.send((n, buf, owned_reader));
        });
        let (read, line, next_reader) = rx
            .recv_timeout(remaining)
            .map_err(|_| EffectcraftError::Timeout { secs: 65 })?;
        if read == 0 {
            session.reader = Some(next_reader);
            return Err(EffectcraftError::Mcp("process died".to_string()).into());
        }
        let response: Value = serde_json::from_str(&line).map_err(EffectcraftError::Json)?;
        if response.get("id").and_then(Value::as_u64) == Some(id) {
            if let Some(error) = response.get("error") {
                session.reader = Some(next_reader);
                return Err(EffectcraftError::Mcp(error.to_string()).into());
            }
            response_value = response
                .get("result")
                .cloned()
                .ok_or_else(|| EffectcraftError::Mcp("response missing result".to_string()))?;
            session.reader = Some(next_reader);
            break;
        }
        // Non-matching id (notification or stray line): keep reading.
        owned_reader = next_reader;
    }

    let result = &response_value;
    let text = result
        .get("content")
        .and_then(Value::as_array)
        .and_then(|items| items.iter().find_map(|item| item.get("text")))
        .and_then(Value::as_str)
        .ok_or_else(|| EffectcraftError::Mcp("MCP result has no text content".to_string()))?;
    let payload: Value = serde_json::from_str(text).map_err(EffectcraftError::Json)?;
    if result.get("isError").and_then(Value::as_bool) == Some(true) {
        let message = payload
            .as_str()
            .map_or_else(|| format!("tool {tool} failed: {payload}"), str::to_string);
        return Err(EffectcraftError::Mcp(message).into());
    }
    Ok(payload)
}

// PR4 adds the `#[cfg(test)]` `fake()` helper.
