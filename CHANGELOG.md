# Changelog

This changelog shows the current release in full plus a summary of the previous release.
Older releases are available as git tags.
## [1.12.0] - 2026-12-22

### Added

- *(cli/job)* Fix job render telemetry, signal handling, Unicode paths, and help precondition (#635) (#640)

### Fixed

- *(compositor)* Wire brush mask reveal and fix capsule/fit_transform/error propagation (#649)
- *(compositor)* Drag keyframe capability never imports or animates cursor.png overlay (#639)
- *(compositor)* Camera orientation uses radians instead of degrees, plus silent error swallowing and unescaped JSON (#644)
- Keyframed brush scale and opacity when brush_keyframes absent (#643)
## [1.11.0] - 2026-12-21

### Added

- *(compositor)* Persistent EffectCraft integration (PRs 1–8) (#625)
- *(job)* Add capabilities_job_render for EffectCraft MP4 output
- *(job,cli)* Support mp4 + png-sequence formats and expose job render CLI

### Fixed

- *(compositor)* Fix DF-033–DF-038 dogfood issues (#631)

### Other

- Deduplicate CLI binary entrypoint into thin psd_cli dispatcher (#627)

- Route `root_cli_main_entry.rs` directly to `psd_cli` surface handlers
  instead of maintaining duplicated command logic in the binary entrypoint.
- Align `surface_debug_command` stdout output (camera manifest and
  `.ecproj` path) and path helpers with the consolidated handlers.
- Return `0` from `run_job` on `--help`/`-h` instead of calling
  `std::process::exit(0)` so handlers can be unit tested in-process.
- Re-export `CliError` from `psd_cli` and add unit tests covering CLI
  surface handlers and argument parsing.
- Move compositor unit tests to integration test files and narrow visibility (#628)

- Extract `#[cfg(test)]` modules from `src/taxonomy_*.rs` and `src/utility_*.rs` into new `tests/unit_compositor_taxonomy.rs` and `tests/unit_compositor_utility.rs`, which also verifies the public API surface used by the tests
- Drop `pub` from crate-internal helpers no longer called across crates, including removing `locate_cursor_asset` and unused `PathBuf` imports
- Update brush.png asset in shared crate
## [Unreleased]

### Added

- Default EffectCraft transport flipped to `McpStdio` and `effectcraft_mcp` Cargo feature removed (plan `d77e51ff` PR8): `EffectcraftTransportConfig::default()` is now `McpStdio` (persistent headless JSON-RPC 2.0 over stdio), `Subprocess` is used only on explicit selection (`--effectcraft-transport subprocess` / `EFFECTCRAFT_TRANSPORT=subprocess`) or automatic fallback when persistent connect/spawn fails, and CI runs the single standard `cargo test --workspace` gate.
- EffectCraft transport selection surface (plan `d77e51ff` PR7): `--effectcraft-transport <subprocess|mcp-stdio|bridge-tcp|fake>` CLI flag on `debug compositor` overrides `EFFECTCRAFT_TRANSPORT`. Transport precedence: CLI flag > `EFFECTCRAFT_TRANSPORT` env > default (`McpStdio`).
- Session-driven EffectCraft preparation: `EFFECTCRAFT_TRANSPORT` env selection (`subprocess` | `mcp-stdio` | `bridge-tcp` | `fake`, default `mcp-stdio`); persistent transports drive all steps in one process with a single end-of-run `save`. The `fake` value routes the persistent drive path through the in-memory Fake session (`EffectcraftSession::with_fake_transport()`), so `PrepareScene` succeeds without `effectcraft-cli` on PATH (plan `d77e51ff` PR6).
- BridgeTcp transport for `EffectcraftSession`: TCP connection to a running `effectcraft --control` service with HMAC-SHA256 challenge handshake, JSON-lines command protocol, 65 s read timeout. Token resolution precedence: caller → `EFFECTCRAFT_CONTROL_TOKEN` env → `~/.config/effectcraft/control/<port>.token`. Falls back to `McpStdio` with a `tracing::warn!` when the bridge is unreachable or auth fails.

