"""
Module: reveal_compositor.py

Tujuan:
    Layer sequence + frame number → Per-frame FrameComposite instructions

Masalah:
    Per-frame composition requires tracking opacity fade, masks, blend modes, and z-order simultaneously

Solusi:
    Stateful RevealCompositor: tracks per-layer reveal progress, manages opacity fade masks, builds spatial transforms, produces FrameComposite with cursor selection
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

from ..compositor_protocol import (
    ActiveRevealMask,
    Anchor,
    AnimationConcern,
    AnimatorEntity,
    AssetEntityBase,
    BaseFocusAnchor,
    BaseLayerTransition,
    BasePersistentIdentity,
    BaseRect,
    BaseRevealMask,
    BlendMode,
    BlendOperator,
    BoundingBox,
    BrushCursorEntityBase,
    BrushCursorEntityCompat,
    BrushTool,
    ColorTuple,
    ContextLockedResolution,
    ContextStaticHUD,
    ContextZComposition,
    CoordinateSpace,
    CursorEntity,
    DocumentEntityBase,
    DragConcern,
    DragCursorEntityCompat,
    FocusAnchorData,
    FrameComposite,
    FrameRate,
    HistoryConcern,
    IdentityMetadata,
    ImageData,
    LayerEntity,
    LayerEntityBase,
    LayerRevealState,
    LayerStack,
    MovementConcern,
    PaintConcern,
    PersistentIdentity,
    RenderConcern,
    RenderLayerManifest,
    Resolution,
    RevealMaskEntity,
    SequencingStrategy,
    SpatialDimension,
    SpatialDotsPerInch,
    SpatialCoordinate,
    SpatialResolutionManager,
    StateConcern,
    TimelineAggregate,
    TransformConcern,
    TransformMatrix,
    TransformType,
    rect,
)
from ..compositor_protocol import (
    Viewport as ViewportVO,
)


def _RevealCompositor____init__(
    self,
    layers: List[LayerEntity],
    reveal_order: List[str],
    canvas_width: int,
    canvas_height: int,
    fps: int = 24,
):
    self._layers = {self._get_id(l): l for l in layers}
    self._reveal_order = reveal_order
    self._canvas_width = canvas_width
    self._canvas_height = canvas_height
    self._resolution = Resolution(width=canvas_width, height=canvas_height)
    self._frame_rate = FrameRate(fps=fps)
    self._sequencing = (
        SequencingStrategy.CONSECUTIVE
        if hasattr(SequencingStrategy, "CONSECUTIVE")
        else SequencingStrategy
    )
    self._coord_space = (
        CoordinateSpace.SCREEN
        if hasattr(CoordinateSpace, "SCREEN")
        else CoordinateSpace
    )
    self._dimension = SpatialDimension(width=canvas_width, height=canvas_height)
    self._base_dim = SpatialDimension(
        width=canvas_width, height=canvas_height, depth=0, unit="px"
    )
    self._dpi = SpatialDotsPerInch(value=72)
    self._res_mgr = SpatialResolutionManager()
    self._locked_res = ContextLockedResolution(width=canvas_width, height=canvas_height)
    self._static_hud = ContextStaticHUD(enabled=False)
    self._z_context = ContextZComposition(
        layer_count=len(layers), resolution=self._resolution
    )
    self._stack = LayerStack(layers=layers, count=len(layers))
    self._states: Dict[str, LayerRevealState] = {}
    for lid in self._reveal_order:
        layer = self._layers.get(lid)
        blend = (
            getattr(layer, "blend_mode", BlendMode.NORMAL)
            if layer
            else BlendMode.NORMAL
        )
        self._states[lid] = LayerRevealState(
            layer_id=lid,
            opacity=0.0,
            is_revealing=False,
            is_complete=False,
            mask_progress=0.0,
            blend_mode=blend,
        )
    self._current_reveal_idx = 0
    self._frame_in_reveal = 0


def _RevealCompositor___get_id(layer: LayerEntity) -> str:
    return str(layer.id) if hasattr(layer, "id") else str(id(layer))


def _RevealCompositor__compose_frame(
    self,
    frame_number: int,
    cursor_pos: Optional[Tuple[float, float]] = None,
    reveal_frames_per_layer: int = 24,
) -> FrameComposite:
    """
    Produce the composite instruction for a single frame.

    Logic:
        1. Already-revealed layers: opacity=1.0
        2. Currently revealing layer: opacity fades from 0→1 over reveal_frames
        3. Not-yet-revealed: opacity=0.0

    Args:
        frame_number: Current frame number.
        cursor_pos: Cursor (x, y) position.
        reveal_frames_per_layer: Frames per layer reveal.

    Returns:
        FrameComposite with all layer states.
    """
    if self._current_reveal_idx < len(self._reveal_order):
        current_lid = self._reveal_order[self._current_reveal_idx]
        state = self._states[current_lid]
        if not state.is_revealing:
            state.is_revealing = True
            self._frame_in_reveal = 0
        self._frame_in_reveal += 1
        progress = min(self._frame_in_reveal / max(reveal_frames_per_layer, 1), 1.0)
        state.opacity = progress
        state.mask_progress = progress
        if progress >= 1.0:
            state.is_complete = True
            state.is_revealing = False
            self._current_reveal_idx += 1
            self._frame_in_reveal = 0
    visible = []
    for lid in self._reveal_order:
        s = self._states[lid]
        if s.opacity > 0 or s.is_complete:
            visible.append(s)
    if self._current_reveal_idx < len(self._reveal_order):
        revealing_lid = self._reveal_order[self._current_reveal_idx]
        rev_state = self._states[revealing_lid]
        active_mask = ActiveRevealMask()
        base_mask = BaseRevealMask()
        mask_entity = RevealMaskEntity()
    if self._current_reveal_idx < len(self._reveal_order):
        current_lid = self._reveal_order[self._current_reveal_idx]
        layer = self._layers.get(current_lid)
        bounds = getattr(layer, "bounds", None) if layer else None
        if bounds:
            fx = getattr(bounds, "x", 0) + getattr(bounds, "width", 0) / 2
            fy = getattr(bounds, "y", 0) + getattr(bounds, "height", 0) / 2
        else:
            fx = self._canvas_width / 2.0
            fy = self._canvas_height / 2.0
    else:
        fx = self._canvas_width / 2.0
        fy = self._canvas_height / 2.0
    anchor = Anchor(x=fx, y=fy)
    focus = BaseFocusAnchor(anchor=anchor)
    focus_data = FocusAnchorData(
        anchor=anchor, focus_center=(fx, fy), strategy="center"
    )
    transform = TransformMatrix(
        translate=(0, 0),
        rotate=0.0,
        scale=(1.0, 1.0),
        transform_type=TransformType.AFFINE
        if hasattr(TransformType, "AFFINE")
        else TransformType,
        coordinate_space=self._coord_space,
    )
    cursor_type = "brush"
    if cursor_pos:
        cursor = CursorEntity(layer_id="active", cursor_type=cursor_type)
    return FrameComposite(
        frame_number=frame_number,
        visible_layers=visible,
        cursor_position=cursor_pos,
        cursor_type=cursor_type,
        focus_anchor=anchor,
        transform=transform,
        resolution=self._resolution,
    )


def RevealCompositor(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RevealCompositor`."""
    _obj = SimpleNamespace(_capability_name="RevealCompositor")
    setattr(_obj, "_get_id", _RevealCompositor___get_id)
    setattr(_obj, "compose_frame", MethodType(_RevealCompositor__compose_frame, _obj))
    _RevealCompositor____init__(_obj, *args, **kwargs)
    return _obj


def build_layer_transition(
    from_layer: LayerEntity,
    to_layer: LayerEntity,
    transition_frames: int = 12,
) -> BaseLayerTransition:
    """
    Build a transition descriptor between two layers.
    """
    # Blend operator for the transition
    blend_op = BlendOperator()

    # Color tuple for transition overlay
    color = ColorTuple()

    # Identity tracking
    from_id = str(from_layer.id) if hasattr(from_layer, "id") else str(id(from_layer))
    to_id = str(to_layer.id) if hasattr(to_layer, "id") else str(id(to_layer))

    from_identity = PersistentIdentity(id=from_id, entity_type="Layer")
    to_identity = PersistentIdentity(id=to_id, entity_type="Layer")
    base_id = BasePersistentIdentity(id=from_id)

    from_meta = IdentityMetadata(
        entity_type="Layer", name=getattr(from_layer, "name", "")
    )
    to_meta = IdentityMetadata(entity_type="Layer", name=getattr(to_layer, "name", ""))

    return BaseLayerTransition()


def build_cursor_for_reveal(
    layer: LayerEntity,
    cursor_pos: Tuple[float, float],
    canvas_area: int,
) -> CursorEntity:
    """
    Build cursor entity based on the layer being revealed.
    """
    bounds = getattr(layer, "bounds", None)
    layer_area = 0
    if bounds:
        layer_area = getattr(bounds, "width", 0) * getattr(bounds, "height", 0)

    coverage = layer_area / max(canvas_area, 1)

    if coverage < 0.1:
        brush_tool = BrushTool.ROUND if hasattr(BrushTool, "ROUND") else BrushTool
        base = BrushCursorEntityBase(
            layer_id=str(layer.id) if hasattr(layer, "id") else "unknown",
            brush_tool=brush_tool,
        )
        compat = BrushCursorEntityCompat(base=base)
        cursor_type = "brush"
    else:
        drag_compat = DragCursorEntityCompat(
            layer_id=str(layer.id) if hasattr(layer, "id") else "unknown",
        )
        cursor_type = "drag"

    return CursorEntity(
        layer_id=str(layer.id) if hasattr(layer, "id") else "unknown",
        cursor_type=cursor_type,
    )


def create_render_manifest(
    layers: List[LayerEntity],
) -> List[RenderLayerManifest]:
    """Build render manifests for the compositor output."""
    manifests = []
    for layer in layers:
        lid = str(layer.id) if hasattr(layer, "id") else str(id(layer))
        manifest = RenderLayerManifest(layer_id=lid)
        manifests.append(manifest)
    return manifests


def get_spatial_rect(
    x: int,
    y: int,
    w: int,
    h: int,
) -> Any:
    """Build spatial primitives from coordinates."""
    bbox = BoundingBox(x=x, y=y, width=w, height=h)
    base_coord = SpatialCoordinate(x=x, y=y)
    base_rect = BaseRect(x=x, y=y, width=w, height=h)
    base_viewport = ViewportVO(
        id="base",
        position=SpatialCoordinate(x=0, y=0),
        zoom_level=1.0,
        coordinate_space="world",
        constraints=[],
        children=[],
        dimensions=SpatialDimension(width=w, height=h, depth=0, unit="px"),
    )
    r = rect(x, y, w, h)
    return r if r else bbox


def list_active_concerns(is_animated: bool = True) -> List[str]:
    """List which compositor concerns are active for the reveal."""
    concerns = [
        TransformConcern().__class__.__name__,
        RenderConcern().__class__.__name__,
        StateConcern().__class__.__name__,
    ]
    if is_animated:
        concerns.extend(
            [
                AnimationConcern().__class__.__name__,
                MovementConcern().__class__.__name__,
                DragConcern().__class__.__name__,
                PaintConcern().__class__.__name__,
                HistoryConcern().__class__.__name__,
            ]
        )
    return concerns


def get_entity_bases() -> Dict[str, Any]:
    """Instantiate entity base types for the compositor."""
    return {
        "layer_base": LayerEntityBase(),
        "doc_base": DocumentEntityBase(),
        "asset_base": AssetEntityBase(),
        "animator": AnimatorEntity(),
        "timeline": TimelineAggregate(),
        "composition": None,  # Legacy/TBD
        "image": ImageData(),
    }
