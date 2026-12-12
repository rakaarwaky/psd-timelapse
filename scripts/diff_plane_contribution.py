#!/usr/bin/env python3
"""
Per-plane contribution on the real frame at f301.

Render the full frame (all planes), then for each visible layer, render the
frame without that layer and measure where the removed layer's pixels were.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dataclasses import replace

import numpy as np
from PIL import Image

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.renderer.src.capabilities_rasterizer_adapter import SoftwareRasterizerAdapter


def main():
    psd_path = Path("/home/raka/Downloads/Hodie1-refinedv3.psd")
    frame = int(sys.argv[1]) if len(sys.argv) > 1 else 301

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
        raise SystemExit(f"frame {frame} not found")

    rasterizer = SoftwareRasterizerAdapter()
    full = rasterizer.rasterize(scene_frame)
    full_arr = np.array(full).astype(int)

    print(f"Frame {frame}: {len(scene_frame.layers)} planes")

    print("\nPer-plane contribution:")
    for i, layer in enumerate(scene_frame.layers):
        if not layer.visible:
            continue
        reduced_layers = tuple(
            l for j, l in enumerate(scene_frame.layers) if j != i
        )
        reduced_frame = replace(scene_frame, layers=reduced_layers)
        reduced = rasterizer.rasterize(reduced_frame)
        d = np.abs(np.array(reduced).astype(int) - full_arr).sum(axis=2)
        ys, xs = np.where(d > 8)
        if len(xs):
            print(
                f"  [{i:02d}] {layer.layer_id:<28} "
                f"contribution bbox x[{xs.min()},{xs.max()}] y[{ys.min()},{ys.max()}] px={len(xs)}"
            )
        else:
            print(f"  [{i:02d}] {layer.layer_id:<28} no contribution")


if __name__ == "__main__":
    main()