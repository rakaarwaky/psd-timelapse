#!/usr/bin/env python3
"""
Full-pipeline differential render at one frame.

1. Compose the complete SceneFrame (background, canvas, design planes, UI) via
   the real compositor, rasterize it, and compare against the real MP4 frame.
2. For each plane in the stack, rasterize the frame with that plane removed and
   measure the on-screen region the plane contributes.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from PIL import Image

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.renderer.src.capabilities_rasterizer_adapter import SoftwareRasterizerAdapter


def main():
    psd_path = Path("/home/raka/Downloads/Hodie1-refinedv3.psd")
    frame = int(sys.argv[1]) if len(sys.argv) > 1 else 301
    reference = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    out_dir = Path("/tmp/diff-full")
    out_dir.mkdir(parents=True, exist_ok=True)

    container = CompositorContainer()
    compositor = container.orchestrator
    work_dir = Path("/tmp/psd-timelapse-diff-work")
    work_dir.mkdir(parents=True, exist_ok=True)

    scene = compositor.prepare_scene(psd_path, work_dir)
    stream = compositor.iter_frames(scene)
    scene_frame = None
    for idx, sf in enumerate(stream):
        if idx == frame:
            scene_frame = sf
            break
    if scene_frame is None:
        raise SystemExit(f"frame {frame} not in stream")

    print(f"Frame {frame}: camera pos={scene_frame.camera.position} target={scene_frame.camera.target}")
    print(f"Plane stack ({len(scene_frame.layers)}):")
    for i, layer in enumerate(scene_frame.layers):
        print(
            f"  [{i:02d}] {layer.layer_id:<14} kind={layer.kind!s:<22} "
            f"z={layer.transform.position.z:>8.1f} visible={layer.visible} "
            f"opacity={layer.opacity:.2f} name={layer.name[:40]!r}"
        )

    rasterizer = SoftwareRasterizerAdapter()
    full = rasterizer.rasterize(scene_frame)
    full_path = out_dir / f"f{frame:04d}_full.png"
    full.save(full_path)
    print(f"\nFull frame written: {full_path}  bbox={full.getchannel('A').getbbox()}")

    if reference is not None and reference.is_file():
        ref = Image.open(reference).convert("RGB")
        mine = full.convert("RGB")
        if ref.size != mine.size:
            ref = ref.resize(mine.size)
        diff = np.abs(np.array(ref).astype(int) - np.array(mine).astype(int)).sum(axis=2)
        print(
            f"Compare with {reference}: mean={diff.mean():.2f} "
            f"p99={np.percentile(diff, 99):.0f} max={diff.max()} "
            f"pct>60={(diff > 60).mean() * 100:.2f}%"
        )

    # Contribution of each plane: rasterize with that plane dropped and diff.
    print("\nPer-plane contribution (dropped plane vs full):")
    for i, layer in enumerate(scene_frame.layers):
        if not layer.visible:
            continue
        reduced_layers = tuple(
            l for j, l in enumerate(scene_frame.layers) if j != i
        )
        reduced_frame = type(scene_frame)(
            layers=reduced_layers,
            camera=scene_frame.camera,
            output_size=scene_frame.output_size,
            frame_index=scene_frame.frame_index,
        )
        reduced = rasterizer.rasterize(reduced_frame)
        d = np.abs(
            np.array(reduced).astype(int) - np.array(full).astype(int)
        ).sum(axis=2)
        ys, xs = np.where(d > 8)
        if len(xs):
            print(
                f"  [{i:02d}] {layer.layer_id:<14} kind={layer.kind!s:<22} "
                f"contributes bbox x[{xs.min()},{xs.max()}] y[{ys.min()},{ys.max()}] "
                f"px={len(xs)} meanDiff={d[d > 8].mean():.1f}"
            )
        else:
            print(f"  [{i:02d}] {layer.layer_id:<14} contributes nothing")


if __name__ == "__main__":
    main()