# DATA — shared

## Data Overview

This kernel manages the value objects, error envelopes, constants, and stateless utility helpers that every feature crate depends on. The shared layer owns the domain language of pipeline state, geometry primitives, paths, logging vocabulary, XDG locations, and transport/auth policy constants. All feature crates read these data shapes; only this layer writes their definitions.

## Data Requirements

### DT-SHARED-001: Pipeline state values

| Type | Description |
|------|-------------|
| pipeline_stage | Current stage of the render pipeline |
| pipeline_progress | Percentage and frame count during render |
| pipeline_config | Immutable render configuration (dimensions, crf, preset, codec) |
| pipeline_error | Structured error envelope for domain and pipeline state failures |
| job_state | Terminal state variants (completed/failed/cancelled) |

### DT-SHARED-002: Common geometry and visual values

| Type | Description |
|------|-------------|
| uuid | Universally unique identifier value object |
| file_path | Filesystem path value object |
| duration | Time duration in seconds |
| frame_count | Number of total frames |
| frame_rate | Frames per second configuration |
| rect_2d | Two-dimensional rectangle geometry |
| bounds | Spatial bounds of a layer or region within the canvas |
| blend_mode | Photoshop layer blend mode vocabulary |
| opacity | Visual opacity scalar between 0.0 and 1.0 |

### DT-SHARED-003: Path and XDG values

| Type | Description |
|------|-------------|
| psd_file_path | Absolute path to a PSD input file |
| manifest_path | Filesystem path where a render manifest is written |
| xdg_paths | Linux XDG Base Directory specification paths |

### DT-SHARED-004: Logging and request context vocabulary

| Type | Description |
|------|-------------|
| logging_constants | Logger identity, rotation limits, environment switches, and valid levels |
| request_id_token | Correlation identifier token for request-scoped tracing |

### DT-SHARED-005: Auth, network, and output policy vocabulary

| Type | Description |
|------|-------------|
| auth_constants | Bearer/CSRF environment switches, header names, and PBKDF2 parameters |
| transport_constants | Loopback host lists, wildcard hosts, hosted profile switch, and output confinement override |
| effectcraft_transport_config | EffectCraft transport selection vocabulary: `mcp-stdio` (default, plan `d77e51ff` PR8) \| `subprocess` (explicit selection or automatic fallback on connect/spawn failure) \| `bridge-tcp` \| `fake` (in-memory test transport, plan `d77e51ff` PR6/PR7) |
| effectcraft_env_vars | EffectCraft environment switch names: `EFFECTCRAFT_TRANSPORT` (transport selection; overridden by `--effectcraft-transport` on `debug compositor`, invalid env warns and falls back to `McpStdio` while invalid CLI exits 1; `effectcraft_mcp` feature removed in PR8), `EFFECTCRAFT_BRIDGE_ADDR` (bridge TCP endpoint), `EFFECTCRAFT_CONTROL_TOKEN` (bridge auth token) |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
