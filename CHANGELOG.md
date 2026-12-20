# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [Unreleased]

### Added

- Default EffectCraft transport flipped to `McpStdio` and `effectcraft_mcp` Cargo feature removed (plan `d77e51ff` PR8): `EffectcraftTransportConfig::default()` is now `McpStdio` (persistent headless JSON-RPC 2.0 over stdio), `Subprocess` is used only on explicit selection (`--effectcraft-transport subprocess` / `EFFECTCRAFT_TRANSPORT=subprocess`) or automatic fallback when persistent connect/spawn fails, and CI runs the single standard `cargo test --workspace` gate.
- EffectCraft transport selection surface (plan `d77e51ff` PR7): `--effectcraft-transport <subprocess|mcp-stdio|bridge-tcp|fake>` CLI flag on `debug compositor` overrides `EFFECTCRAFT_TRANSPORT`. Transport precedence: CLI flag > `EFFECTCRAFT_TRANSPORT` env > default (`McpStdio`).
- Session-driven EffectCraft preparation: `EFFECTCRAFT_TRANSPORT` env selection (`subprocess` | `mcp-stdio` | `bridge-tcp` | `fake`, default `mcp-stdio`); persistent transports drive all steps in one process with a single end-of-run `save`. The `fake` value routes the persistent drive path through the in-memory Fake session (`EffectcraftSession::with_fake_transport()`), so `PrepareScene` succeeds without `effectcraft-cli` on PATH (plan `d77e51ff` PR6).
- BridgeTcp transport for `EffectcraftSession`: TCP connection to a running `effectcraft --control` service with HMAC-SHA256 challenge handshake, JSON-lines command protocol, 65 s read timeout. Token resolution precedence: caller → `EFFECTCRAFT_CONTROL_TOKEN` env → `~/.config/effectcraft/control/<port>.token`. Falls back to `McpStdio` with a `tracing::warn!` when the bridge is unreachable or auth fails.

## [1.10.0] - 2026-12-20

### Added

- EffectCraft transport types and EffectcraftSession skeleton (#617)

### Fixed

- Release tag extraction from the merged PR title now works (#615)

## [1.9.0] - 2026-12-19

### Added

- Psd-animator merger-clean — SAFE+CAREFUL tier findings implementation (#607)

### Other

- Finalize Rust workspace migration (#599)
