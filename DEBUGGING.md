# PSD Timelapse — Debugging & Diagnostics Guide

This document outlines the workflow, CLI commands, and diagnostic methodology for troubleshooting rendering, layer geometry, safe zones, and cursor motion issues in the PSD-to-MP4 pipeline.

The commands below mirror the debug subset of the CLI. [modules/cli/FRD.md](modules/cli/FRD.md) owns the accepted verbs, flags, JSON error envelope, and exit codes; [TEST.md](TEST.md) covers the fixtures and acceptance matrix they run against.

---

## 🛠️ CLI Diagnostic Commands Overview

All diagnostic features can be executed directly using the `psd-timelapse` CLI or the `psd` shorthand alias:

| Command | Options | Primary Function |
|---|---|---|
| `psd-timelapse compositor inspect <file.psd>` | `--json` | Calculates 2.5D geometry metrics, fitting scale ratios, viewport bounds, and 3D layer positions. |
| `psd-timelapse debug inspect <file.psd>` | `--json` | Structured JSON or formatted summary of scene space geometry diagnostics. |
| `psd-timelapse debug mockup <file.psd>` | `--frame <idx>`, `--output-dir <dir>`, `--contact-sheet` | Renders visual debug frames with Photoshop safe-area grid overlays, panel outlines, and contact sheet strips. |
| `psd-timelapse debug ui <file.psd>` | `--frame <idx>`, `--output <path>` | Renders a single transparent Photoshop UI shell frame (layers panel, toolbars, active layer highlight). |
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
psd-timelapse compositor inspect fixtures/sycan-front-shirt.psd
```

**Example Output:**
```text
=== PSD Scene Geometry Diagnostics: sycan-front-shirt.psd ===
  Scene Size        : 1254 x 1298 px
  Scene Origin      : (145, 80)
  Document Viewport : (107, 258, 973, 1358)
  Scene Fit Scale   : 0.7377
  UI Scale          : 1.16111
  World Clip Bounds : [-502.761, -462.122, 502.761, 815.1]
  Extracted Layers  : 4
    - mockup only hoodie   bounds=(145, 80, 1399, 1378) alpha=(0, 0, 1254, 1298) world=(0.0, 0.0, 0.0)
    - design left          bounds=(160, 756, 290, 1040) alpha=(0, 0, 130, 284)  world=(-403.524, -124.672, 0.0)
    - design right         bounds=(1244, 764, 1389, 1039) alpha=(0, 0, 145, 275) world=(401.68, -127.254, 0.0)
    - design center        bounds=(406, 482, 1152, 1156) alpha=(0, 0, 746, 674) world=(5.164, -66.393, 0.0)
```

**Inspection Checklist:**
1. **`world` coordinate**: The base template layer (`mockup only hoodie`) must always sit at `(0.0, 0.0, 0.0)` as the reference center.
2. **`World Clip Bounds`**: The `[-left, -top, right, bottom]` bounds constrain the orthographic projection inside the document viewport.
3. **`alpha_bbox`**: If `alpha_bbox` is `None`, the layer is empty or fully transparent.

---

### 2. Auditing Safe Areas & UI Overlaps (*Safe-Area Auditing*)

**Symptom:**
- Artwork design gets occluded by Photoshop toolbars or upper menu header.

**Diagnostic Command:**
```bash
# Render frame 50 into the debug directory
psd-timelapse debug mockup fixtures/sycan-front-shirt.psd --frame 50 --output-dir "${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse/debug/mockup"
```

**Overlay Line & Region Legend (`frame-0050.png`):**

| Line Style & Color | Region Label | Description / Constraint |
|---|---|---|
| 🟩 **Green Dashed Box** | `DESIGN SAFE AREA` | **Primary Design Safe Area.** All important t-shirt graphics must remain inside this box. |
| 🟨 **Solid Yellow Box** | `DOCUMENT VIEWPORT` | Active Photoshop canvas document viewport boundaries. |
| 🟥 **Red Top Box** | `HEADER SAFE AREA` | Photoshop title bar, menu bar, and document tabs. |
| 🟦 **Blue Left Box** | `LEFT TOOLBAR` | Photoshop vertical tool palette (brush, marquee, move tools). |
| 🟪 **Purple Right Box** | `RIGHT SIDEBAR` / `LAYERS PANEL` | Layer stack, color swatches, and history dock. |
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

### 5. Inspecting Photoshop Shell & Layer Selection (*UI Shell*)

**Symptom:**
- Layer visibility eye icons or active layer highlight states are incorrect in the sidebar.

**Diagnostic Command:**
```bash
psd-timelapse debug ui fixtures/sycan-front-shirt.psd --frame 50 --output "${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse/debug/test-ui.png"
```

**Outcome:**
- Produces an isolated, transparent PNG of the complete Photoshop UI shell.
- Inspects panel layout, layer item visibility, and active layer selection styling at frame 50.

---

## 🏛️ Architecture & Module Organization

The layer model behind these files: [ARCHITECTURE.md](ARCHITECTURE.md). The naming, import, and orphan checks CI enforces: [.agents/rules/RULES_AES.md](.agents/rules/RULES_AES.md).

All debugging utilities adhere to the **Agentic Engineering System (AES)** standard:

```
modules/
├── cli/
│   ├── src/
│   │   └── surface_cli_debug_command.py     # Smart Surface: DebugCommand (mockup, ui, cursor, inspect)
│   └── tests/
│       └── test_cli_debug_command.py         # Automated acceptance & unit tests
├── compositor/
│   └── src/
│       ├── utility_brush_reveal.py            # Stateless Utility: Soft-edge brush reveal, silhouette clip
│       ├── utility_camera_framing.py          # Stateless Utility: Camera targeting, zoom, layer weights
│       ├── utility_debug_visualizer.py        # Stateless Utility: Grid, checkerboard, contact sheet
│       ├── utility_manifest_archive.py        # Stateless Utility: Manifest backup to XDG storage
│       └── utility_psd_loader.py              # Stateless Utility: Root layer loader, silhouette discovery
└── root_cli_main_entry.py                   # Canonical CLI entrypoint (psd & psd-timelapse)
```

