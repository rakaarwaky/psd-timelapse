//! EffectCraft MCP stdio transport capability (ARCH-S1-003).
//!
//! Owns the persistent `effectcraft-cli mcp` child, the headless JSON-RPC 2.0
//! framing over stdio, and the 65 s read deadline. Implements
//! `ICompositorEffectcraftMcpTransportProtocol`; the composition root injects
//! it into `EffectcraftSession`, so the session capability never names this
//! module (AES201 scope 8). Stateless framing helpers live in
//! `utility_effectcraft_transport` (AES404).

use crate::contract_compositor_protocol::ICompositorEffectcraftMcpTransportProtocol;
use crate::taxonomy_compositor_constant::EFFECTCRAFT_CLI;
use crate::taxonomy_compositor_error::{CompositorDomainError, EffectcraftError};
use crate::utility_effectcraft_transport::{
    build_mcp_request_line, mcp_spawn_args, parse_mcp_tool_payload,
};
use serde_json::Value;
use std::io::{BufReader, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::time::{Duration, Instant};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Process-backed MCP stdio transport for `EffectcraftSession`.
///
/// Owns the persistent `effectcraft-cli mcp` child, the headless JSON-RPC 2.0
/// framing over stdio, and the 65 s read deadline. Injected into
/// `EffectcraftSession` by the composition root; the stateless framing
/// helpers are in `utility_effectcraft_transport` (ARCH-S1-003, AES404).
#[derive(Debug, Default)]
pub struct McpStdioTransport {
    /// Child `effectcraft-cli mcp` process.
    child: Option<Child>,
    /// Child stdin pipe for writing JSON-RPC requests.
    stdin: Option<ChildStdin>,
    /// Child stdout reader for JSON-RPC responses.
    reader: Option<BufReader<ChildStdout>>,
    /// Next JSON-RPC correlation id (monotonic per session).
    next_id: u64,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftMcpTransportProtocol for McpStdioTransport {
    fn spawn(&mut self) -> Result<(), EffectcraftError> {
        Self::spawn(self)
    }
    fn close(&mut self) -> Result<(), EffectcraftError> {
        Self::close(self)
    }
    fn call(&mut self, tool: &str, args: Value) -> Result<Value, CompositorDomainError> {
        Self::call(self, tool, args)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl McpStdioTransport {
    /// Construct a fresh (disconnected) MCP stdio transport.
    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }

    /// Spawn the headless `effectcraft-cli mcp` child and arm the pipes.
    ///
    /// # Errors
    ///
    /// Returns [`EffectcraftError`] when the child cannot be spawned or its
    /// pipes are unavailable.
    pub fn spawn(&mut self) -> Result<(), EffectcraftError> {
        let mut child = Command::new(EFFECTCRAFT_CLI)
            .args(mcp_spawn_args())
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
        Ok(())
    }

    /// Kill and reap the child, dropping the pipe handles.
    ///
    /// The stdin/reader handles are cleared even when `kill()` fails so the
    /// session never stays half-closed (BE-S3-007).
    ///
    /// # Errors
    ///
    /// Returns [`EffectcraftError`] when killing or waiting on the child fails.
    pub fn close(&mut self) -> Result<(), EffectcraftError> {
        let result = if let Some(mut child) = self.child.take() {
            child
                .kill()
                .map_err(EffectcraftError::Io)
                .and_then(|()| child.wait().map_err(EffectcraftError::Io))
                .map(|_| ())
        } else {
            Ok(())
        };
        self.stdin = None;
        self.reader = None;
        result
    }

    /// Send one `tools/call` JSON-RPC request and return the parsed engine result.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when not connected, the child dies, the
    /// response cannot be parsed, or the 65 s deadline elapses.
    pub fn call(&mut self, tool: &str, args: Value) -> Result<Value, CompositorDomainError> {
        mcp_tool_result(self, tool, args)
    }
}

/// Kill and reap the child on drop so a session dropped without `close()`
/// (panic or early-return path) never leaks the `effectcraft-cli` child
/// (BE-S3-007).
impl Drop for McpStdioTransport {
    fn drop(&mut self) {
        let _ = self.close();
    }
}

/// Send one `tools/call` JSON-RPC request over the McpStdio pipes and return
/// the parsed engine result.
fn mcp_tool_result(
    session: &mut McpStdioTransport,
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
    // 65 s read deadline: the server itself times out requests at 60 s, so the
    // client budget exceeds the server's by 5 s. A reader thread owns the
    // `BufReader` and blocks on `read_line`; the main thread waits with
    // `recv_timeout`. On timeout the reader is lost (held by the still-blocked
    // thread); the session is broken and the caller must reconnect.
    let deadline = Instant::now() + Duration::from_secs(65);
    let mut owned_reader = reader;
    let response_value;
    loop {
        let remaining = deadline
            .checked_duration_since(Instant::now())
            .ok_or(EffectcraftError::Timeout("timeout after 65s".to_string()))?;
        if remaining == Duration::ZERO {
            return Err(EffectcraftError::Timeout("timeout after 65s".to_string()).into());
        }
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let mut buf = String::new();
            let result = std::io::BufRead::read_line(&mut owned_reader, &mut buf);
            let n: usize = result.unwrap_or_default();
            let _ = tx.send((n, buf, owned_reader));
        });
        let (read, line, next_reader) = rx
            .recv_timeout(remaining)
            .map_err(|_| EffectcraftError::Timeout("timeout after 65s".to_string()))?;
        if read == 0 {
            session.reader = Some(next_reader);
            return Err(EffectcraftError::Mcp("process died".to_string()).into());
        }
        // A stray non-JSON stdout line (e.g. a log line) is skipped without
        // destroying the session: keep the reader and continue (BE-S3-007).
        let Ok(response) = serde_json::from_str::<Value>(&line) else {
            owned_reader = next_reader;
            continue;
        };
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
    parse_mcp_tool_payload(result)
}
