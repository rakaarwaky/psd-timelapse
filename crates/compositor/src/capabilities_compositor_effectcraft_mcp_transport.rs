//! EffectCraft MCP stdio transport capability.
//!
//! Owns the persistent `effectcraft-cli mcp` child process, the headless
//! JSON-RPC 2.0 request/response framing over stdio, and the 65 s read
//! deadline. `EffectcraftSession` keeps the EffectCraft domain operations on
//! top of this transport.
//!
//! The 65 s deadline is enforced with a reader thread + channel: each
//! blocking `read_line` happens on a spawned thread that owns the
//! `BufReader`, and the main thread waits with `recv_timeout` (chosen
//! over `set_read_timeout`, which is unavailable on child pipes in
//! stable Rust, and over a persistent reader loop). The reader is
//! returned to the transport after each correlated read; a timeout
//! loses the reader and the caller must reconnect.
//!
//! Implements `ICompositorEffectcraftMcpTransportProtocol` (AES403).

use crate::contract_compositor_protocol::ICompositorEffectcraftMcpTransportProtocol;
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

/// Map transport failures to the compositor domain error at the protocol
/// boundary. `Spawn`/`Io` become `Io`; everything else becomes `Validation`.
///
/// `NotFound` spawn errors carry the install hint constant from the spawn
/// utility.
impl From<EffectcraftError> for CompositorDomainError {
    fn from(e: EffectcraftError) -> Self {
        match e {
            EffectcraftError::Spawn(err) if err.kind() == std::io::ErrorKind::NotFound => {
                CompositorDomainError::Io(
                    crate::utility_effectcraft_spawn::EFFECTCRAFT_CLI_NOT_FOUND.to_owned(),
                )
            }
            EffectcraftError::Spawn(err) | EffectcraftError::Io(err) => {
                CompositorDomainError::Io(err.to_string())
            }
            other => CompositorDomainError::Validation(other.to_string()),
        }
    }
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftMcpTransportProtocol for McpStdioTransport {
    fn spawn(&mut self) -> Result<(), EffectcraftError> {
        let mut child = crate::utility_effectcraft_spawn::spawn_effectcraft(
            Command::new(crate::utility_effectcraft_spawn::EFFECTCRAFT_CLI)
                .args(mcp_spawn_args())
                .stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .stderr(Stdio::null()),
        )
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

    fn close(&mut self) -> Result<(), EffectcraftError> {
        if let Some(mut child) = self.child.take() {
            child.kill().map_err(EffectcraftError::Io)?;
            child.wait().map_err(EffectcraftError::Io)?;
        }
        self.stdin = None;
        self.reader = None;
        Ok(())
    }

    fn call(&mut self, tool: &str, args: Value) -> Result<Value, CompositorDomainError> {
        mcp_tool_result(self, tool, args)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl McpStdioTransport {
    /// Construct a fresh (disconnected) MCP stdio transport.
    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }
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
    // 65 s read deadline: the server itself times out requests at 60 s,
    // so the client budget exceeds the server's by 5 s.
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
            .ok_or(EffectcraftError::Timeout("timeout after 65s".to_string()))?;
        if remaining == Duration::ZERO {
            // The reader was moved into a still-blocked reader thread on
            // the previous iteration and cannot be recovered; the session
            // is broken. Leave `session.reader` unset so the next call
            // reports not-connected.
            return Err(EffectcraftError::Timeout("timeout after 65s".to_string()).into());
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
            .map_err(|_| EffectcraftError::Timeout("timeout after 65s".to_string()))?;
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
    parse_mcp_tool_payload(result)
}
