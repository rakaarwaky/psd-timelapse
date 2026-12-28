# PSD Timelapse — Debugging & Diagnostics Guide

This document outlines the workflow, CLI commands, and diagnostic methodology for troubleshooting rendering, layer geometry, and compositing issues in the PSD-to-MP4 pipeline. The commands below mirror the debug subset of the CLI. The `debug` subcommand routes through scripting, animator, and compositor aggregates, with a single-frame render command. Output goes to stderr (errors/human-readable) and stdout (manifest paths).

---

## 🛠️ CLI Diagnostic Commands Overview

All diagnostic features are executed using the `psd-timelapse` CLI's `debug` subcommand:

| Command | Primary Function |
|---|---|
| `psd-timelapse debug scripting <file.psd>` | Runs the Scripting stage, writes `<stem>.manifest.json` next to the PSD. |
| `psd-timelapse debug animator <file.psd>` | Runs Scripting + Animator sequentially; writes the camera manifest and applicable brush and drag manifests into `.debug/<psd-stem>/`. |
| `psd-timelapse debug compositor <file.psd>` | Runs Scripting + Animator + Compositor sequentially; produces an EffectCraft `.ecproj` file. |
| `psd-timelapse debug render <file.psd> --frame <N>` | Builds the project and renders one PNG frame. |

---

## 🔧 Debug Command Details

### `debug scripting <input.psd>`

Runs the Scripting stage only. Outputs a JSON manifest describing layer classification (`NONE`, `BRUSH`, `DRAG`), sequential timing, and the scripting manifest path.

```bash
psd-timelapse debug scripting fixtures/fixture-simple.psd
```

**Example output:**
```text
debug [scripting]: generating scripting manifest for fixtures/fixture-simple.psd
debug [scripting]: manifest written to /path/to/fixtures/fixture-simple.manifest.json
```

### `debug animator <input.psd>`

Runs Scripting + Animator. Writes the camera manifest and the applicable brush and drag manifests into `.debug/<psd-stem>/` at the current working directory:

- `camera-manifest.json`
- `brush-manifest.json`
- `drag-manifest.json`

```bash
psd-timelapse debug animator fixtures/fixture-simple.psd
```

### `debug compositor <input.psd>`

Runs Scripting → Animator → Compositor. The Compositor builds an EffectCraft `.ecproj` via `effectcraft-cli`; this command does not render or encode an MP4.

```bash
psd-timelapse debug compositor fixtures/fixture-simple.psd
```

**Example output:**
```text
debug [compositor]: generating EffectCraft .ecproj for fixtures/fixture-simple.psd
debug [compositor]: .ecproj written to /path/to/.debug/fixture-simple/psd-timelapse.ecproj
```

### `debug render <input.psd> --frame <N>`

Builds the EffectCraft project and renders the requested zero-based frame to `.debug/<psd-stem>/frame-<NNNNN>.png` in the current working directory. This command does not create a job record.

```bash
psd-timelapse debug render fixtures/fixture-simple.psd --frame 0
```

---

## 🔍 Inspecting Output

- Manifest JSONs are plain-text JSON: `<stem>.manifest.json` sits next to the input PSD; the camera, brush and drag manifests, project, and debug frames land in `.debug/<psd-stem>/` at the current working directory. Brush and drag manifests are written when their corresponding layers exist.
- The `.ecproj` file is the EffectCraft project that `effectcraft-cli render` consumes. It can be re-rendered or inspected with EffectCraft tooling.
- All error and progress messages are emitted to **stderr** with bracketed stage labels: `debug [scripting] error: …`, `debug [animator] …`, `debug [compositor] …`.

---

## 🏛️ Architecture & Module Organization

The layer model behind these crates: [ARCHITECTURE.md](ARCHITECTURE.md). The rule index and severities for naming, import, orphan, and document checks live there and are enforced by `lint-arwaky-cli`.

The debug surface is a thin AES406 smart surface in the CLI crate; it owns no pipeline logic and delegates to the upstream aggregates:

```
crates/
├── cli/
│   ├── src/
│   │   ├── surface_debug_command.rs   # Smart Surface: debug scripting|animator|compositor|render
│   │   ├── surface_job_command.rs     # Smart Surface: job run|list|status|cancel
│   │   ├── surface_init_command.rs    # Smart Surface: init
│   │   └── surface_help_command.rs    # Help/usage text
│   └── DESIGN.md                      # CLI verbs, flags, JSON error envelope, exit codes
├── scripting/
│   └── src/                           # Agent/Root/Capabilities/Contract/Taxonomy (PSD → manifest)
├── animator/
│   └── src/                           # Agent/Root/Capabilities/Contract/Taxonomy (camera/brush/drag)
├── compositor/
│   └── src/                           # Agent/Root/Capabilities/Contract/Taxonomy (EffectCraft .ecproj)
└── root_cli_main_entry.rs            # Canonical CLI entrypoint (psd-timelapse)
```

---

## 📦 Prerequisites for Debug/Compositor

- `effectcraft-cli` on PATH — the Compositor stage shells out to EffectCraft (see [EffectCraft](https://github.com/storytold/effectcraft)) to build the `.ecproj` composition; `debug compositor` writes that project, and `effectcraft-cli render` consumes it to produce frames.
- `ffmpeg`/`ffprobe` on PATH — MP4 encoding of the rendered frames in the full render path.
