# PSD Timelapse — Debugging & Diagnostics Guide

This document outlines the workflow, CLI commands, and diagnostic methodology for troubleshooting rendering, layer geometry, safe zones, and cursor motion issues in the PSD-to-MP4 pipeline.

The commands below mirror the debug subset of the CLI. [modules/cli/DESIGN.md](modules/cli/DESIGN.md) owns the accepted verbs, flags, JSON error envelope, and exit codes; [TEST.md](TEST.md) covers the fixtures and acceptance matrix they run against.

---

## 🛠️ CLI Diagnostic Commands Overview

All diagnostic features can be executed directly using the `psd-timelapse` CLI or the `psd` shorthand alias:

| Command | Options | Primary Function |
|---|---|---|
| `psd-timelapse debug inspect <file.psd>` | `--json` | Structured JSON or formatted summary of scene space geometry diagnostics. |
| `psd-timelapse debug mockup <file.psd>` | `--frame <idx>`, `--output-dir <dir>`, `--contact-sheet` | Renders visual debug frames with safe-area grid overlays, viewport outlines, and contact sheet strips. |
| `psd-timelapse debug cursor <file.psd>` | `--frame <idx>`, `--output-dir <dir>` | Renders isolated cursor pointer and brush ring overlay animations against a neutral checkerboard background. |

---

## 🔍 Diagnostic Workflows

### 1. Investigating Clipped Layers or Misaligned Positions (*Geometry & Clipping*)

**Symptom:**
- Artwork shifted away from the t-shirt/hoodie mockup center.
- Artwork abruptly clipped at the edge of the document canvas.
- Canvas fitting scale is disproportionate or distorted.

**Diagnostic Command:**
```bash
psd-timelapse debug inspect fixtures/sycan-front-shirt.psd
```

**Example Output:**
```text
Parsed 4 layers from fixtures/sycan-front-shirt.psd:
  1. mockup only hoodie
  2. design left
  3. design right
  4. design center
2.5D Scene Geometry for fixtures/sycan-front-shirt.psd:
  Scene Size   : 1254 x 1298 px
  Scene Origin : (145, 80)
  Doc Rect     : (109, 259) 971 x 1358 px
  Output Size  : 1080 x 1920 px
```

Add `-j` to `debug inspect` for the machine-readable form of the same geometry:

```bash
psd-timelapse debug inspect fixtures/sycan-front-shirt.psd -j
```

```json
{
  "file": "fixtures/sycan-front-shirt.psd",
  "scene_size": { "width": 1254, "height": 1298 },
  "scene_origin": { "x": 145, "y": 80 },
  "document_rect": { "x": 109, "y": 259, "width": 971, "height": 1358 },
  "output_size": { "width": 1080, "height": 1920 }
}
```

**Inspection Checklist:**
1. **Scene Size / Scene Origin**: the tight bounds of all visible layer content in scene space. Values that are larger than the artwork expects point at a layer carrying stray or fully-transparent pixels.
2. **Doc Rect**: the fixed document viewport the scene is fit into for the 1080×1920 output. Scene content projected outside it is clipped at the canvas edge.
3. **Parsed layer count**: confirms which root layers the loader picked up. A missing artwork layer here means it is hidden or empty in the PSD, not that the projector dropped it.

---

### 2. Auditing Safe Areas & Viewport Bounds (*Safe-Area Auditing*)

**Symptom:**
- Artwork design gets clipped at the edges of the output frame.

**Diagnostic Command:**
```bash
# Render frame 50 into the debug directory
psd-timelapse debug mockup fixtures/sycan-front-shirt.psd --frame 50 --output-dir "${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse/debug/mockup"
```

**Overlay Line & Region Legend (`frame-0050.png`):**

| Line Style & Color | Region Label | Description / Constraint |
|---|---|---|
| 🟩 **Green Dashed Box** | `DESIGN SAFE AREA` | **Primary Design Safe Area.** All important t-shirt graphics must remain inside this box. |
| 🟨 **Solid Yellow Box** | `DOCUMENT VIEWPORT` | Active document viewport boundaries. |
| 🔴 **Red Crosshairs** | *Center Crosshair* | Mathematical center of the active document viewport. |

---

### 3. Rapid Animation Progression Audit (*Contact Sheet*)

**Symptom:**
- Need to verify layer reveal sequencing (brush stroke or drag-and-drop) without waiting for full MP4 encoding or scrubbing video players.

**Diagnostic Command:**
```bash
psd-timelapse debug mockup fixtures/sycan-front-shirt.psd --output-dir "${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse/debug/mockup" --contact-sheet
```

**Outcome:**
- Generates `"${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse/debug/mockup/contact-sheet.png"`.
- Displays a horizontal strip of keyframe snapshots (`frame 0`, `frame 71`, `frame 142`, `frame 213`, `frame 284`).
- Instantly verify layer reveal ordering and timing progression in a single image.

---

### 4. Verifying Cursor Motion & Brush Ring Precision (*Cursor Motion*)

**Symptom:**
- Cursor paints off-target or brush ring radius is improperly scaled.

**Diagnostic Command:**
```bash
psd-timelapse debug cursor fixtures/sycan-front-shirt.psd --frame 50 --output-dir "${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse/debug/cursor"
```

**Outcome:**
- Generates `"${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse/debug/cursor/cursor-frame-0050.png"`.
- Renders the cursor pointer icon and circular brush ring on a neutral checkerboard background to inspect `(X, Y)` position alignment and radius scaling.

---

## 🏛️ Architecture & Module Organization

The layer model behind these files: [ARCHITECTURE.md](ARCHITECTURE.md). The rule index and severities for naming, import, orphan, and document checks live there and are enforced by `lint-arwaky-cli`.

All debugging utilities adhere to the **Agentic Engineering System (AES)** standard. AES702 keeps feature `src/` folders to `capabilities_*` and `agent_*` files. The debug feature is owned by `modules/debug/`, which composes the visual-debug surface via `DebugContainer` (AES505) and `DebugOrchestrator` (AES402):

```
modules/
├── cli/
│   ├── src/
│   │   └── surface_cli_debug_command.py     # Smart Surface: DebugCommand (mockup, cursor, inspect)
│   └── tests/
│       └── test_cli_debug_command.py         # Automated acceptance & unit tests
└── debug/
    ├── src/
    │   ├── agent_debug_orchestrator.py       # Agent: DebugOrchestrator (DebugAggregate)
    │   ├── root_debug_container.py           # Container: DebugContainer (AES505)
    │   ├── capabilities_debug_composition.py # Capability: DebugAggregateImpl (frame composition, I/O)
    │   ├── capabilities_debug_inspection.py  # Capability: CapabilitiesDebugInspection (IDebugInspectionProtocol)
    │   ├── contract_debug_aggregate.py      # Contract: DebugAggregate ABC
    │   ├── contract_debug_protocol.py       # Contract: IDebugInspectionProtocol
    │   ├── taxonomy_debug_vo.py              # Taxonomy: DebugRequestVO, DebugResponseVO, DebugOperationVO
    │   └── utility_debug_visualizer.py      # Utility: Grid, checkerboard, contact sheet
    ├── FRD.md
    └── BACKLOG.md
└── root_cli_main_entry.py                   # Canonical CLI entrypoint (psd & psd-timelapse)
```

