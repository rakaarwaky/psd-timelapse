"""
Module: viewport_framing.py

Tujuan:
    Layer bounds → Optimal viewport zoom/pan for each layer

Masalah:
    Static viewport misses detail layers; full zoom is disorienting

Solusi:
    Computes per-layer zoom from bounds with padding, inserts context zoom-outs every 5 layers, provides smoothstep interpolation between viewport states
"""

from __future__ import annotations

from typing import List, Tuple

from ..compositor_protocol import (
    LayerEntity,
    ViewportFrame,
    ViewportSequence,
)


def compute_layer_viewport(
    layer: LayerEntity,
    canvas_width: int,
    canvas_height: int,
    padding_ratio: float = 0.2,
    min_zoom: float = 0.5,
    max_zoom: float = 4.0,
) -> ViewportFrame:
    """
    Compute the optimal viewport to frame a single layer.

    The zoom level is calculated so the layer fills ~80% of the screen
    (with padding). The pan centers on the layer's bounding box center.

    Args:
        layer: The layer to frame.
        canvas_width: Full canvas width.
        canvas_height: Full canvas height.
        padding_ratio: How much padding around the layer (0.2 = 20%).
        min_zoom: Minimum zoom (never zoom out too far).
        max_zoom: Maximum zoom (never zoom in too close).

    Returns:
        ViewportFrame with computed zoom and center.
    """
    bounds = getattr(layer, "bounds", None)
    if bounds is None:
        # No bounds → show full canvas
        return ViewportFrame(
            center_x=canvas_width / 2.0,
            center_y=canvas_height / 2.0,
            zoom=1.0,
            frame_start=0,
            frame_end=0,
        )

    layer_x = getattr(bounds, "x", 0)
    layer_y = getattr(bounds, "y", 0)
    layer_w = max(getattr(bounds, "width", 1), 1)
    layer_h = max(getattr(bounds, "height", 1), 1)

    # Center of the layer
    center_x = layer_x + layer_w / 2.0
    center_y = layer_y + layer_h / 2.0

    # Zoom: fit layer into viewport with padding
    padded_w = layer_w * (1 + padding_ratio)
    padded_h = layer_h * (1 + padding_ratio)

    zoom_x = canvas_width / padded_w
    zoom_y = canvas_height / padded_h
    zoom = min(zoom_x, zoom_y)

    # Clamp zoom
    zoom = max(min_zoom, min(zoom, max_zoom))

    return ViewportFrame(
        center_x=center_x,
        center_y=center_y,
        zoom=round(zoom, 2),
        frame_start=0,
        frame_end=0,
    )


def build_viewport_sequence(
    layers: List[LayerEntity],
    layer_frame_counts: List[int],
    canvas_width: int,
    canvas_height: int,
    transition_frames: int = 12,
) -> ViewportSequence:
    """
    Build a complete viewport animation sequence for all layers.

    For each layer:
        1. Zoom into the layer (transition_frames)
        2. Hold at layer zoom during reveal (reveal_frames)
        3. Transition to next layer

    A "context frame" at zoom=1.0 is inserted every 5 layers to
    let the viewer see the overall composition.

    Args:
        layers: Ordered list of layers.
        layer_frame_counts: Reveal duration per layer (in frames).
        canvas_width: Canvas width.
        canvas_height: Canvas height.
        transition_frames: Frames for zoom transitions.

    Returns:
        ViewportSequence with all frames.
    """
    frames: List[ViewportFrame] = []
    current_frame = 0

    # Full canvas view for reference
    full_view = ViewportFrame(
        center_x=canvas_width / 2.0,
        center_y=canvas_height / 2.0,
        zoom=1.0,
        frame_start=0,
        frame_end=0,
    )

    for i, layer in enumerate(layers):
        reveal_frames = layer_frame_counts[i] if i < len(layer_frame_counts) else 24

        # Compute target viewport
        target = compute_layer_viewport(layer, canvas_width, canvas_height)

        # Transition: current zoom → layer zoom
        target.frame_start = current_frame
        target.frame_end = current_frame + transition_frames + reveal_frames
        frames.append(target)

        current_frame = target.frame_end

        # Insert context frame every 5 layers
        if (i + 1) % 5 == 0 and i < len(layers) - 1:
            context = ViewportFrame(
                center_x=canvas_width / 2.0,
                center_y=canvas_height / 2.0,
                zoom=1.0,
                frame_start=current_frame,
                frame_end=current_frame + transition_frames,
            )
            frames.append(context)
            current_frame = context.frame_end

    return ViewportSequence(
        frames=frames,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
    )


def interpolate_viewport(
    from_vp: ViewportFrame,
    to_vp: ViewportFrame,
    t: float,
) -> Tuple[float, float, float]:
    """
    Interpolate between two viewport states.

    Uses smoothstep easing for natural camera movement.

    Args:
        from_vp: Starting viewport.
        to_vp: Target viewport.
        t: Progress 0.0–1.0.

    Returns:
        (center_x, center_y, zoom) at time t.
    """
    # Smoothstep
    t = max(0.0, min(1.0, t))
    t_smooth = t * t * (3 - 2 * t)

    cx = from_vp.center_x + (to_vp.center_x - from_vp.center_x) * t_smooth
    cy = from_vp.center_y + (to_vp.center_y - from_vp.center_y) * t_smooth
    zoom = from_vp.zoom + (to_vp.zoom - from_vp.zoom) * t_smooth

    return (round(cx, 1), round(cy, 1), round(zoom, 3))
