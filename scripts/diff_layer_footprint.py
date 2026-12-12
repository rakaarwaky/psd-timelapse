#!/usr/bin/env python3
"""
Fixed-camera differential render to identify which scene plane duplicates the hoodie artifact.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from PIL import Image

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.compositor.src.taxonomy_design_mockup_vo import DesignMockupFrameRequest
from modules.compositor.src.utility_texture_registry import with_inline_pixels
from modules.compositor.src.taxonomy_compositor_scene_vo import SceneFrame
from modules.compositor.src.utility_camera_framing import compute_frame_camera_state
from modules.animator.src.utility_animator_silk_easing import silk_ease
from modules.compositor.src.taxonomy_compositor_vo import CameraTimeline
from modules.renderer.src.capabilities_rasterizer_adapter import SoftwareRasterizerAdapter


def build_scene(psd_path: Path):
    container = CompositorContainer()
    compositor = container.orchestrator
    work_dir = Path("/tmp/psd-timelapse-diff-work")
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"Building scene from {psd_path}...")
    scene = compositor.prepare_scene(psd_path, work_dir)
    print(
        f"Scene: {scene.total_frames} frames, {scene.fps} fps, "
        f"output {scene.output_size}"
    )
    return scene, container


def fixed_camera(scene, frame_idx):
    timeline = CameraTimeline.from_manifest_layers(scene.manifest_layers)
    return compute_frame_camera_state(
        scene.manifest_layers,
        scene.layer_images,
        scene.animator_layers,
        frame_idx,
        scene.canvas_size,
        scene.scene_origin,
        scene.scene_fit_scale,
        scene.camera_distance,
        ease=silk_ease,
        timeline=timeline,
    )


def render_frame(
    container, scene, manifest_layers, bases, cam, frame_idx, out_path: Path
):
    request = DesignMockupFrameRequest(
        base_layers=bases,
        layer_images=scene.layer_images,
        manifest_layers=manifest_layers,
        animator_layers=scene.animator_layers,
        frame_index=frame_idx,
        canvas_size=scene.canvas_size,
        texture_dir=scene.scene_tex_dir,
        scene_origin=scene.scene_origin,
        screen_transform=scene.screen_transform,
        camera_state=cam,
        output_size=scene.output_size,
        mapping=scene.mapping,
    )
    mockup_layers = design_mockup = container.design_mockup.generate_design_mockup(request)
    scene_frame = SceneFrame(
        layers=tuple(with_inline_pixels(mockup_layers)),
        camera=cam,
        output_size=scene.output_size,
        frame_index=frame_idx,
    )
    rasterizer = SoftwareRasterizerAdapter()
    image = rasterizer.rasterize(scene_frame)
    image.save(out_path)
    alpha = image.getchannel("A")
    bbox = alpha.getbbox()
    if bbox:
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        # Content footprint: centroid + bbox of opaque pixels, which is stable
        # against full-bleed transparent overlays that stretch the alpha bbox.
        import numpy as np
        arr = np.array(image)
        ys, xs = np.where(arr[:, :, 3] > 16)
        if len(xs):
            content = (
                f"content x[{xs.min()},{xs.max()}] y[{ys.min()},{ys.max()}] "
                f"center=({xs.mean():.0f},{ys.mean():.0f}) px={len(xs)}"
            )
        else:
            content = "content EMPTY"
        return {
            "bbox": bbox, "center": (cx, cy), "content": content,
            "path": str(out_path),
        }
    return {"bbox": None, "center": None, "content": "EMPTY", "path": str(out_path)}


def main():
    psd_path = Path("/home/raka/Downloads/Hodie1-refinedv3.psd")
    frames = [301, 302]
    out_dir = Path("/tmp/diff-footprints")
    out_dir.mkdir(parents=True, exist_ok=True)

    scene, container = build_scene(psd_path)

    candidates = [
        "layer_1",
        "layer_2",
        "layer_3",
        "layer_4",
        "layer_5",
        "layer_6",
        "layer_143",
        "layer_144",
        "layer_155",
        "layer_145",
    ]

    for frame in frames:
        print(f"\n========== FRAME {frame} ==========")
        cam = fixed_camera(scene, frame)
        print(f"Fixed camera: pos={cam.position}, target={cam.target}")

        full = render_frame(
            container, scene,
            list(scene.manifest_layers),
            list(scene.design_mockup_layers),
            cam, frame, out_dir / f"f{frame:04d}_full.png",
        )

        results = {}
        for layer_id in candidates:
            solo_hidden = set(candidates) - {layer_id}
            solo = render_frame(
                container, scene,
                [ {**l, "visible": (l["id"] == layer_id)} if isinstance(l, dict) else l for l in scene.manifest_layers ],
                [l for l in scene.design_mockup_layers if l.layer_id == layer_id],
                cam, frame, out_dir / f"f{frame:04d}_solo_{layer_id}.png",
            )
            minus_hidden = {layer_id}
            minus = render_frame(
                container, scene,
                [ {**l, "visible": False} if l.get("id") == layer_id else l for l in scene.manifest_layers ],
                [l for l in scene.design_mockup_layers if l.layer_id != layer_id],
                cam, frame, out_dir / f"f{frame:04d}_minus_{layer_id}.png",
            )
            results[layer_id] = {
                "solo": solo,
                "minus": minus,
                "full": full,
            }
            print(f"  solo {layer_id}:  {solo['content']}   {solo['path']}")
            print(f"  minus {layer_id}:  {minus['content']}   {minus['path']}")

        print(f"\n  FULL:  bbox={full['bbox']}  {full['content']}   {full['path']}")

    print(f"\nAll renders written to {out_dir}")


if __name__ == "__main__":
    main()