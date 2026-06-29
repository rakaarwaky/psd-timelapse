"""
Module: visual_pipeline.py

Tujuan:
    Layer list + config → Complete visual processing pipeline

Masalah:
    Visual processing involves multiple coordinate systems, blend modes, and layer effects

Solusi:
    Orchestrates the full visual pipeline: spatial transform → compositing → effects → cursor → output
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from ..compositor_protocol import (
    # Geometry
    Alignment,
    AnchorStrategy,
    Angle,
    BaseAnchorPoint,
    BlendMode,
    Border,
    # Color & Visual
    Color,
    ColorMode,
    # Resolution
    Duration,
    # HUD
    HUDComponent,
    LayerEntity,
    LayerTransition,
    LayoutDirection,
    MaskDefinition,
    MaskSample,
    # Motion blur
    MotionBlurSystem,
    NarrativeMaskType,
    PixelDimension,
    PolicyCinematicMotionBlur,
    Rect2D,
    RevealMask,
    RevealStrategy,
    Scale2D,
    Speed,
    StaticHUD,
    Transform2D,
    UITheme,
    VisualOverlay,
    VisualRevealStyle,
    calculate_distance,
    get_centroid,
)


def generate_reveal_mask(
    layer: LayerEntity,
    reveal_style: VisualRevealStyle,
    progress: float,
    mask_type: NarrativeMaskType = NarrativeMaskType.FULL_REVEAL,
) -> RevealMask:
    """
    Generate a reveal mask for progressive layer animation.

    Args:
        layer: The layer being revealed.
        reveal_style: Visual style for the reveal.
        progress: Reveal progress (0.0 = hidden, 1.0 = fully visible).
        mask_type: Narrative mask type affecting reveal pattern.

    Returns:
        RevealMask with computed mask data.
    """
    bounds = getattr(layer, "bounds", None)
    width = getattr(bounds, "width", 100) if bounds else 100
    height = getattr(bounds, "height", 100) if bounds else 100

    # Create mask definition from layer dimensions
    mask_def = MaskDefinition(
        width=width,
        height=height,
        mask_type=mask_type,
    )

    # Build mask sample at current progress
    sample = MaskSample(
        x=int(width * progress),
        y=0,
        value=progress,
    )

    # Create reveal strategy
    strategy = RevealStrategy(
        style=reveal_style,
        direction=LayoutDirection.LEFT_TO_RIGHT,
    )

    return RevealMask(
        definition=mask_def,
        progress=progress,
        strategy=strategy,
    )


def apply_transform_to_layer(
    layer: LayerEntity,
    position: Tuple[float, float],
    rotation: float = 0.0,
    scale: Tuple[float, float] = (1.0, 1.0),
    anchor_strategy: AnchorStrategy = AnchorStrategy.CENTER,
) -> Transform2D:
    """
    Apply a 2D transform to a layer.

    Args:
        layer: Target layer.
        position: (x, y) position.
        rotation: Rotation in degrees.
        scale: (sx, sy) scale factors.
        anchor_strategy: How to determine the anchor point.

    Returns:
        Transform2D with computed values.
    """
    # Determine anchor point
    if anchor_strategy == AnchorStrategy.CENTER:
        bounds = getattr(layer, "bounds", None)
        if bounds:
            cx = getattr(bounds, "width", 0) / 2
            cy = getattr(bounds, "height", 0) / 2
        else:
            cx, cy = 0, 0
        anchor = BaseAnchorPoint(x=cx, y=cy)
    else:
        anchor = BaseAnchorPoint(x=0, y=0)

    angle = Angle(degrees=rotation)
    scale_2d = Scale2D(x=scale[0], y=scale[1])

    transform = Transform2D(
        x=position[0],
        y=position[1],
        rotation=angle,
        scale=scale_2d,
        anchor=anchor,
    )

    return transform


def compute_motion_blur(
    layer: LayerEntity,
    speed: Speed,
    frame_duration: Duration,
    policy: Optional[PolicyCinematicMotionBlur] = None,
) -> Dict[str, Any]:
    """
    Compute motion blur settings for a moving layer.

    Args:
        layer: The moving layer.
        speed: Movement speed.
        frame_duration: Duration of a single frame.
        policy: Optional cinematic motion blur policy.

    Returns:
        Dict with blur intensity and direction.
    """
    speed_val = getattr(speed, "pixels_per_second", 0.0)
    duration_val = getattr(frame_duration, "seconds", 1 / 24)

    # Pixel displacement per frame
    displacement = speed_val * duration_val

    # Blur intensity based on displacement
    intensity = min(displacement / 100.0, 1.0)

    # Apply policy limits
    if policy is not None:
        max_intensity = getattr(policy, "max_intensity", 1.0)
        intensity = min(intensity, max_intensity)

    blur_system = MotionBlurSystem(
        intensity=intensity,
        enabled=intensity > 0.05,
    )

    return {
        "intensity": intensity,
        "displacement_px": displacement,
        "system": blur_system,
        "enabled": blur_system.enabled,
    }


def build_hud_overlay(
    layer_name: str,
    frame_index: int,
    total_frames: int,
    theme: UITheme = None,
    resolution: PixelDimension = None,
) -> HUDComponent:
    """
    Build a HUD overlay component for the viewport.

    Shows layer info, progress bar, and timeline position.

    Args:
        layer_name: Name of the active layer.
        frame_index: Current frame.
        total_frames: Total frame count.
        theme: UI theme for HUD styling.
        resolution: Output resolution.

    Returns:
        HUDComponent with display data.
    """
    progress = frame_index / max(total_frames, 1) * 100.0

    # Color for HUD elements
    text_color = Color(r=255, g=255, b=255, a=200)
    bg_color = Color(r=0, g=0, b=0, a=128)

    # Build visual overlay
    overlay = VisualOverlay(
        text=f"{layer_name} — {progress:.1f}%",
        text_color=text_color,
        background_color=bg_color,
    )

    # Static HUD for persistent elements
    static_hud = StaticHUD(
        elements=[overlay],
        visible=True,
    )

    return HUDComponent(
        overlay=overlay,
        static_hud=static_hud,
        frame_index=frame_index,
        progress_percent=progress,
    )


def compute_layer_distance(
    layer_a: LayerEntity,
    layer_b: LayerEntity,
) -> float:
    """
    Compute the distance between two layer centers.

    Uses the spatial utility calculate_distance.

    Args:
        layer_a: First layer.
        layer_b: Second layer.

    Returns:
        Distance in pixels.
    """
    center_a = getattr(layer_a, "center", None)
    center_b = getattr(layer_b, "center", None)

    if center_a is None or center_b is None:
        return 0.0

    return calculate_distance(center_a, center_b)


def get_layer_centroid(
    layers: List[LayerEntity],
) -> Any:
    """
    Get the centroid of all layer positions.

    Args:
        layers: List of layers.

    Returns:
        Centroid coordinate.
    """
    centers = []
    for layer in layers:
        center = getattr(layer, "center", None)
        if center is not None:
            centers.append(center)

    if not centers:
        return None

    return get_centroid(centers)


def build_layer_transition(
    layer: LayerEntity,
    start_frame: int,
    end_frame: int,
    blend_mode: BlendMode = BlendMode.NORMAL,
) -> LayerTransition:
    """
    Build a layer transition for compositing.

    Args:
        layer: The transitioning layer.
        start_frame: Start frame of the transition.
        end_frame: End frame of the transition.
        blend_mode: Blend mode during transition.

    Returns:
        LayerTransition for the compositor pipeline.
    """
    layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))

    border = Border(width=0, color=Color(r=0, g=0, b=0, a=0))

    # Color mode for the layer
    color_mode = ColorMode.RGB

    # Image data dimensions
    bounds = getattr(layer, "bounds", None)
    if bounds:
        w = getattr(bounds, "width", 0)
        h = getattr(bounds, "height", 0)
        pixel_dim = PixelDimension(width=w, height=h)
    else:
        pixel_dim = PixelDimension(width=0, height=0)

    # Alignment for composition
    alignment = Alignment.CENTER

    # Rect2D for bounds
    layer_rect = Rect2D(
        x=getattr(bounds, "x", 0) if bounds else 0,
        y=getattr(bounds, "y", 0) if bounds else 0,
        width=pixel_dim.width,
        height=pixel_dim.height,
    )

    return LayerTransition(
        layer_id=layer_id,
        start_frame=start_frame,
        end_frame=end_frame,
        blend_mode=blend_mode,
        bounds=layer_rect,
    )
