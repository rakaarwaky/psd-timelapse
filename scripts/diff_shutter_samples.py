#!/usr/bin/env python3
"""Inspect the motion-blur shutter decision at a frame of the real pipeline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.renderer.src.utility_camera_relative_motion_blur import (
    _has_keyframe_boundary,
    _relative_screen_velocity,
    centered_shutter_samples,
)


def main():
    psd_path = Path("/home/raka/Downloads/Hodie1-refinedv3.psd")
    targets = [int(v) for v in sys.argv[1:]] or [36, 114, 234, 301, 302, 353]

    container = CompositorContainer()
    compositor = container.orchestrator
    work_dir = Path("/tmp/psd-timelapse-diff-work")
    work_dir.mkdir(parents=True, exist_ok=True)
    scene = compositor.prepare_scene(psd_path, work_dir)

    wanted = set()
    for t in targets:
        wanted.update({t - 1, t, t + 1})
    frames = {}
    for idx, sf in enumerate(compositor.iter_frames(scene)):
        if idx in wanted:
            frames[idx] = sf
        if idx > max(wanted):
            break

    print(f"{'frame':>6} {'vel(prev,cur)':>14} {'vel(cur,next)':>14} "
          f"{'boundary?':>10} {'samples':>8} {'weights':>22} camera_x")
    for t in targets:
        prev, cur, nxt = frames.get(t - 1), frames.get(t), frames.get(t + 1)
        if cur is None:
            continue
        v_prev = _relative_screen_velocity(prev, cur) if prev else float("nan")
        v_next = _relative_screen_velocity(cur, nxt) if nxt else float("nan")
        boundary = _has_keyframe_boundary(prev, cur, nxt) if (prev and nxt) else False
        samples, weights = centered_shutter_samples(prev, cur, nxt)
        weights_s = ",".join(f"{w:.2f}" for w in weights)
        print(f"{t:>6} {v_prev:>14.2f} {v_next:>14.2f} {str(boundary):>10} "
              f"{len(samples):>8} {weights_s:>22} {cur.camera.position.x:.2f}")


if __name__ == "__main__":
    main()