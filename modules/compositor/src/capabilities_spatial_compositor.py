"""
Module: spatial_compositor.py

Tujuan:
    Layers + camera state → Spatially transformed composite

Masalah:
    Layers in world space must be transformed through camera to viewport coordinates

Solusi:
    Applies World→Camera→Viewport coordinate chain to each layer, composites in viewport space
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..compositor_protocol import (
    HALF_LUMINOSITY,
    MAGIC_720,
    MAGIC_1080,
    BoundingBox,
    # Brush
    BrushType,
    # Compositor domain
    CompositionOrder,
    DotsPerInch,
    EasingCurve,
    EasingType,
    Grid,
    LayerAnalysis,
    LayerClassification,
    LayerEntity,
    LayerId,
    MaskData,
    # Entities
    MaskType,
    RenderPass,
    RenderPassType,
    Resolution,
    ResolutionManager,
    SpatialContextLockedResolution,
    # Spatial core
    SpatialCoordinate,
    ViewportConfig,
    # Timeline
    VisualHierarchy,
    VisualLayer,
    ZLayer,
    # Blend helpers
    blend_to_dict,
    calculate_bounds,
    calculate_path_length_approx,
    get_blend_formula,
    interpolate_points,
    is_commutative,
)


def compute_layer_bounds(
    layers: List[LayerEntity],
) -> BoundingBox:
    """
    Compute the combined bounding box of all layers.

    Uses spatial utilities to calculate the union of all layer bounds.

    Args:
        layers: List of layers.

    Returns:
        BoundingBox encompassing all layers.
    """
    all_points = []

    for layer in layers:
        bounds = getattr(layer, "bounds", None)
        if bounds is None:
            continue

        x = getattr(bounds, "x", 0)
        y = getattr(bounds, "y", 0)
        w = getattr(bounds, "width", 0)
        h = getattr(bounds, "height", 0)

        all_points.append(SpatialCoordinate(x=x, y=y))
        all_points.append(SpatialCoordinate(x=x + w, y=y + h))

    if not all_points:
        return BoundingBox(x=0, y=0, width=0, height=0)

    result = calculate_bounds(all_points)
    return result


def compute_cursor_animation_path(
    start: SpatialCoordinate,
    end: SpatialCoordinate,
    brush_type: BrushType = BrushType.ROUND,
    steps: int = 10,
) -> List[SpatialCoordinate]:
    """
    Compute interpolated cursor path for brush reveal animation.

    Args:
        start: Start coordinate.
        end: End coordinate.
        brush_type: Type of brush affecting path style.
        steps: Number of interpolation steps.

    Returns:
        List of interpolated SpatialCoordinates along the path.
    """
    points = interpolate_points(start, end, steps)
    total_length = calculate_path_length_approx(points)

    # For flat brushes, add perpendicular offsets
    if brush_type == BrushType.FLAT:
        # Add slight wobble for organic feel
        for i, point in enumerate(points):
            if i > 0 and i < len(points) - 1:
                offset = (i % 2) * 2 - 1  # Alternating +1/-1
                points[i] = SpatialCoordinate(
                    x=point.x + offset * 0.5,
                    y=point.y,
                )

    return points


def build_visual_hierarchy(
    layers: List[LayerEntity],
    composition_order: CompositionOrder = CompositionOrder.BOTTOM_TO_TOP,
) -> VisualHierarchy:
    """
    Build the visual hierarchy from layers.

    Creates a tree of VisualLayers respecting group/child relationships
    and z-ordering.

    Args:
        layers: Full list of layers.
        composition_order: Order for compositing.

    Returns:
        VisualHierarchy tree ready for rendering.
    """
    visual_layers = []

    for layer in layers:
        layer_id = LayerId(str(layer.id) if hasattr(layer, "id") else str(id(layer)))

        # Classify layer
        classification = LayerClassification.calculate_guess_from_name(
            getattr(layer, "name", "")
        )

        # Build Z-layer info
        z_value = 0
        z_index = getattr(layer, "z_index", None)
        if z_index is not None:
            z_value = getattr(z_index, "value", 0)
        z_layer = ZLayer(index=z_value, layer_id=str(layer_id))

        # Build visual layer
        visual = VisualLayer(
            layer_id=str(layer_id),
            z_order=z_value,
            classification=classification,
            visible=layer.visible,
        )

        visual_layers.append(visual)

    # Sort by composition order
    if composition_order == CompositionOrder.BOTTOM_TO_TOP:
        visual_layers.sort(key=lambda vl: vl.z_order)
    else:
        visual_layers.sort(key=lambda vl: vl.z_order, reverse=True)

    return VisualHierarchy(layers=visual_layers)


def configure_viewport(
    resolution: Resolution,
    dpi: Optional[DotsPerInch] = None,
    grid: Optional[Grid] = None,
    locked: bool = False,
) -> ViewportConfig:
    """
    Configure the rendering viewport.

    Args:
        resolution: Output resolution.
        dpi: Dots per inch for print-quality output.
        grid: Optional grid overlay.
        locked: Whether resolution is locked.

    Returns:
        ViewportConfig for the renderer.
    """
    # Use resolution presets
    width = getattr(resolution, "width", 1080)
    height = getattr(resolution, "height", 1080)

    # Apply DPI if specified
    effective_dpi = dpi if dpi else DotsPerInch(value=72)

    # Check against magic numbers
    is_1080 = (width == 1920 and height == 1080) or width * height == MAGIC_1080
    is_720 = (width == 1280 and height == 720) or width * height == MAGIC_720

    # Resolution manager for scaling
    res_manager = ResolutionManager()

    # Spatial resolution context
    if locked:
        spatial_context = SpatialContextLockedResolution(width=width, height=height)
    else:
        spatial_context = None

    return ViewportConfig(
        width=width,
        height=height,
        dpi=effective_dpi,
        grid=grid,
        locked=locked,
        is_preset_1080=is_1080,
        is_preset_720=is_720,
    )


def prepare_render_pass(
    layer: LayerEntity,
    pass_type: RenderPassType = RenderPassType.COLOR,
    easing: Optional[EasingCurve] = None,
) -> RenderPass:
    """
    Prepare a render pass for a layer.

    Args:
        layer: Layer to render.
        pass_type: Type of render pass (color, alpha, depth).
        easing: Optional easing curve for animated passes.

    Returns:
        RenderPass configuration.
    """
    # Get layer analysis for complexity
    analysis = LayerAnalysis(
        layer_id=str(layer.id) if hasattr(layer, "id") else "unknown",
        classification=LayerClassification.calculate_guess_from_name(
            getattr(layer, "name", "")
        ),
    )

    # Configure mask if needed
    mask_data = None
    masks = getattr(layer, "masks", [])
    if masks:
        mask_data = MaskData(
            mask_type=MaskType.LAYER_MASK,
            has_mask=True,
        )

    # Default easing
    if easing is None:
        easing = EasingCurve(easing_type=EasingType.LINEAR)

    return RenderPass(
        pass_type=pass_type,
        layer_id=str(layer.id) if hasattr(layer, "id") else "unknown",
        mask=mask_data,
        easing=easing,
    )


def compute_blend_info(
    blend_mode: Any,
) -> Dict[str, Any]:
    """
    Get detailed blend mode information using taxonomy helpers.

    Args:
        blend_mode: BlendMode value.

    Returns:
        Dict with blend formula, commutativity, and category.
    """
    formula = get_blend_formula(blend_mode)
    commutative = is_commutative(blend_mode)
    info = blend_to_dict(blend_mode)

    return {
        "formula": formula,
        "is_commutative": commutative,
        "details": info,
        "half_luminosity": HALF_LUMINOSITY,
    }
