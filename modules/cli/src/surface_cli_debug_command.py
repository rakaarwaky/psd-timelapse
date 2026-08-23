"""Smart CLI surface for visual debugging, safe-zone auditing, and geometry inspections."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from PIL import Image

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.compositor.src.utility_debug_renderer import (
    checkerboard,
    draw_safe_area_grid,
    infer_scene_bounds,
    inspect_psd_scene_geometry,
    render_debug_contact_sheet,
)
from modules.compositor.src.utility_frame_composer import (
    compute_frame_camera_state,
    load_psd_root_layers,
)
from modules.compositor.src.utility_photoshop_ui import (
    photoshop_document_rect,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasRect,
    SceneLayer,
)


class DebugCommand:
    """Smart CLI surface orchestrating visual debug rendering and geometric diagnostics."""

    def __init__(self) -> None:
        self._scripting = ScriptingContainer().orchestrator
        self._animator = AnimatorContainer().orchestrator
        compositor = CompositorContainer()
        self._design_mockup = compositor.design_mockup
        self._photoshop_ui = compositor.photoshop_ui
        self._interaction_ui = compositor.interaction_ui

    def run_inspect(
        self, file_path: PsdFilePathVO, json_output: bool = False
    ) -> int:
        """Inspect and print complete 2.5D coordinate space and bounding box metrics."""
        psd_path = Path(file_path.value)
        diagnostics = inspect_psd_scene_geometry(psd_path)
        if json_output:
            print(json.dumps(diagnostics, indent=2))
            return 0

        print(f"=== PSD Scene Geometry Diagnostics: {psd_path.name} ===")
        print(f"  Scene Size        : {diagnostics['scene_size'][0]} x {diagnostics['scene_size'][1]} px")
        print(f"  Scene Origin      : ({diagnostics['scene_origin'][0]}, {diagnostics['scene_origin'][1]})")
        print(f"  Document Viewport : {diagnostics['document_rect']}")
        print(f"  Scene Fit Scale   : {diagnostics['scene_fit_scale']}")
        print(f"  UI Scale          : {diagnostics['ui_scale']}")
        print(f"  World Clip Bounds : {diagnostics['clip_bounds_world']}")
        print(f"  Extracted Layers  : {diagnostics['layers_count']}")
        for layer in diagnostics["layers"]:
            print(
                f"    - {layer['name']:<25} bounds={layer['source_bounds']} "
                f"alpha={layer['alpha_bbox']} world={layer['world_position']}"
            )
        return 0

    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: Path | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        psd_path = Path(file_path.value)
        out = output_path or Path(f"/tmp/photoshop-ui-{psd_path.stem}-f{frame_index}.png")
        out.parent.mkdir(parents=True, exist_ok=True)

        scripting_manifest_path = Path(f"/tmp/scripting-{psd_path.stem}.json")
        self._scripting.orchestrate(
            file_path, output_path=ManifestPathVO(value=str(scripting_manifest_path))
        )
        scripting_data = json.loads(scripting_manifest_path.read_text(encoding="utf-8"))
        manifest_layers = scripting_data.get("layers", [])
        total_frames = int(scripting_data.get("total_frames", 30))

        layer_images = load_psd_root_layers(psd_path)
        doc_rect = photoshop_document_rect((1080, 1920))
        ui_image = self._photoshop_ui.generate_photoshop_ui(
            manifest_layers,
            layer_images,
            frame_index,
            (1080, 1920),
            CanvasRect(*doc_rect),
            total_frames,
        )
        ui_image.save(out)
        print(f"Photoshop UI shell frame {frame_index} saved to: {out}")
        return 0

    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        psd_path = Path(file_path.value)
        out_dir = output_dir or Path(f"/tmp/debug-mockup-{psd_path.stem}")
        out_dir.mkdir(parents=True, exist_ok=True)
        tex_dir = out_dir / "textures"
        tex_dir.mkdir(parents=True, exist_ok=True)

        # 1. Run pipeline manifests
        scripting_path = out_dir / "scripting.json"
        animator_path = out_dir / "animator.json"
        self._scripting.orchestrate(
            file_path, output_path=ManifestPathVO(value=str(scripting_path))
        )
        self._animator.orchestrate(
            manifest_path=FilePath(value=str(scripting_path)),
            output_path=FilePath(value=str(animator_path)),
            psd_path=FilePath(value=str(psd_path)),
        )

        scripting_data = json.loads(scripting_path.read_text(encoding="utf-8"))
        animator_data = json.loads(animator_path.read_text(encoding="utf-8"))
        manifest_layers = scripting_data["layers"]
        animator_layers = animator_data["layers"]
        total_frames = int(animator_data["total_frames"])
        fps = float(animator_data["fps"])

        layer_images = load_psd_root_layers(psd_path)
        scene_size, scene_origin = infer_scene_bounds(layer_images)
        doc_rect = photoshop_document_rect((1080, 1920))
        mapping = CanvasMapping.from_scene_bounds(
            (1080, 1920), scene_size, scene_origin, document_rect=CanvasRect(*doc_rect)
        )
        doc_safe = (doc_rect[0] + 12.0, doc_rect[1] + 12.0, doc_rect[2] - 12.0, doc_rect[3] - 12.0)
        screen_transform = self._design_mockup.adaptive_safe_zone_transform(
            (1080, 1920),
            doc_rect,
            layer_images,
            manifest_layers,
            doc_safe,
            (float(doc_rect[0]), float(doc_rect[1]), float(doc_rect[2]), float(doc_rect[3])),
        )
        base_layers = self._design_mockup.map_layers(
            layer_images, manifest_layers, scene_size, tex_dir, scene_origin
        )

        target_indices = (
            [frame_index]
            if frame_index is not None
            else [0, total_frames // 4, total_frames // 2, (3 * total_frames) // 4, total_frames - 1]
        )

        rendered_frames: list[tuple[int, Image.Image]] = []
        for idx in target_indices:
            cam = compute_frame_camera_state(
                manifest_layers,
                layer_images,
                animator_layers,
                idx,
                scene_size,
                scene_origin,
                mapping.scene_fit_scale,
                1500.0,
            )
            mockup_layers = self._design_mockup.generate_design_mockup(
                base_layers=base_layers,
                layer_images=layer_images,
                manifest_layers=manifest_layers,
                animator_layers=animator_layers,
                frame_index=idx,
                canvas_size=scene_size,
                texture_dir=tex_dir,
                scene_origin=scene_origin,
                screen_transform=screen_transform,
                camera_state=cam,
                output_size=(1080, 1920),
                document_rect=doc_rect,
                mapping=mapping,
            )
            frame_img = self._composite_debug_frame(
                layer_images, mockup_layers, idx, scene_size, scene_origin, doc_rect, mapping, fps
            )
            frame_out = out_dir / f"frame-{idx:04d}.png"
            frame_img.save(frame_out)
            rendered_frames.append((idx, frame_img))
            print(f"Rendered mockup debug frame {idx} -> {frame_out}")

        if contact_sheet and rendered_frames:
            sheet = render_debug_contact_sheet(rendered_frames)
            sheet_path = out_dir / "contact-sheet.png"
            sheet.save(sheet_path)
            print(f"Generated contact sheet -> {sheet_path}")

        return 0

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        psd_path = Path(file_path.value)
        out_dir = output_dir or Path(f"/tmp/debug-cursor-{psd_path.stem}")
        out_dir.mkdir(parents=True, exist_ok=True)
        tex_dir = out_dir / "textures"
        tex_dir.mkdir(parents=True, exist_ok=True)

        scripting_path = out_dir / "scripting.json"
        animator_path = out_dir / "animator.json"
        self._scripting.orchestrate(
            file_path, output_path=ManifestPathVO(value=str(scripting_path))
        )
        self._animator.orchestrate(
            manifest_path=FilePath(value=str(scripting_path)),
            output_path=FilePath(value=str(animator_path)),
            psd_path=FilePath(value=str(psd_path)),
        )

        scripting_data = json.loads(scripting_path.read_text(encoding="utf-8"))
        animator_data = json.loads(animator_path.read_text(encoding="utf-8"))
        manifest_layers = scripting_data["layers"]
        animator_layers = animator_data["layers"]
        total_frames = int(animator_data["total_frames"])

        layer_images = load_psd_root_layers(psd_path)
        scene_size, scene_origin = infer_scene_bounds(layer_images)
        doc_rect = photoshop_document_rect((1080, 1920))
        doc_safe = (doc_rect[0] + 12.0, doc_rect[1] + 12.0, doc_rect[2] - 12.0, doc_rect[3] - 12.0)
        screen_transform = self._design_mockup.adaptive_safe_zone_transform(
            (1080, 1920),
            doc_rect,
            layer_images,
            manifest_layers,
            doc_safe,
            (float(doc_rect[0]), float(doc_rect[1]), float(doc_rect[2]), float(doc_rect[3])),
        )

        target_indices = (
            [frame_index]
            if frame_index is not None
            else [0, total_frames // 4, total_frames // 2, (3 * total_frames) // 4, total_frames - 1]
        )

        for idx in target_indices:
            cursor_path = self._interaction_ui.generate_interaction_ui(
                output_size=(1080, 1920),
                layer_images=layer_images,
                manifest_layers=manifest_layers,
                animator_layers=animator_layers,
                frame_index=idx,
                texture_dir=tex_dir,
                scene_size=scene_size,
                scene_origin=scene_origin,
                document_rect=doc_rect,
                screen_transform=screen_transform,
            )
            bg = checkerboard((1080, 1920))
            if cursor_path and Path(cursor_path).exists():
                overlay = Image.open(cursor_path).convert("RGBA")
                bg.alpha_composite(overlay)
            frame_out = out_dir / f"cursor-frame-{idx:04d}.png"
            bg.save(frame_out)
            print(f"Rendered cursor debug frame {idx} -> {frame_out}")

        return 0

    def _composite_debug_frame(
        self,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], Any]],
        mockup_layers: Sequence[SceneLayer],
        frame_index: int,
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        doc_rect: tuple[int, int, int, int],
        mapping: CanvasMapping,
        fps: float,
    ) -> Image.Image:
        output = checkerboard((1080, 1920))
        scene_width, scene_height = scene_size
        for layer in mockup_layers:
            if not layer.visible:
                continue
            image: Image.Image
            if layer.image_data is not None and isinstance(layer.image_data, Image.Image):
                image = layer.image_data
            elif layer.texture_path and Path(layer.texture_path).exists():
                image = Image.open(layer.texture_path).convert("RGBA")
            else:
                continue
            position = layer.transform.position
            absolute_center = (
                scene_origin[0] + scene_width / 2.0 + position.x,
                scene_origin[1] + scene_height / 2.0 - position.y,
            )
            output_center = mapping.scene_to_output(absolute_center)
            target_size = (
                max(1, round(image.width * mapping.document_rect.width / scene_width)),
                max(1, round(image.height * mapping.document_rect.height / scene_height)),
            )
            resized = image.resize(target_size, Image.Resampling.LANCZOS)
            destination = (
                round(output_center[0] - resized.width / 2.0),
                round(output_center[1] - resized.height / 2.0),
            )
            output.alpha_composite(resized, dest=destination)
        draw_safe_area_grid(output, (1080, 1920), frame_index=frame_index, fps=fps)
        return output
