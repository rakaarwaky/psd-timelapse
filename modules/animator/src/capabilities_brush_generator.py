"""Module: capabilities_brush_generator.py

Responsibilities:
- Implement brush drawing and reveal mask animation logic.
- Manage stylus/pressure sensitivity interpolation.
- Generate brush tool entities and path selectors.
"""

import math
from typing import TYPE_CHECKING, List

from modules.shared.src.animator.contract_animate_brush_port import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.contract_brush_generator_protocol import (
    BrushGeneratorProtocol,
)
from modules.shared.src.animator.taxonomy_animator_entity import RevealMaskEntity
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    BrushCursorEntityBase,
    BrushCursorState,
    BrushPathType,
    BrushTool,
    DragCursorEntity,
    DragCursorEntityBase,
    DragCursorState,
    LayerAnimState,
    LayerEntity,
    Pressure,
    Rect,
    SerializeConcern,
)
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorEntity

from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    EasingCurve,
    EasingType,
    Rect2D,
    RevealStyle,
    Vector2,
)
from modules.shared.src.animator.taxonomy_animator_utils_impl import AnimatorUtils


class BrushAnimator(AnimateBrushProtocol, BrushGeneratorProtocol):
    # [Public] Wraps animate_brush instance call
    def __call__(self, state: LayerAnimState, progress: float) -> None:
        """Bridge: Wrap static method to match protocol signature."""
        self.animate_brush(state, progress)

    # [Public] Execute Brush Animation Strategy
    @staticmethod
    def animate_brush(
        state: LayerAnimState,
        progress: float,
        brush_tool: BrushTool | None = None,
        easing: EasingCurve | None = None,
    ) -> None:
        """Execute Brush Animation Strategy."""
        # Trending 2024-2025 Easings (Social Media style)
        trending_easings = [
            EasingType.EASE_OUT_EXPO,  # SPEED_RAMP
            EasingType.EASE_OUT_SINE,  # WHIP_PAN
            EasingType.EASE_IN_OUT_SINE,  # GRAVITY_FALL
            EasingType.EASE_IN_OUT_CUBIC,  # EXPLO_BURST
            EasingType.EASE_IN_QUART,  # CINEMATIC_RAMP
            EasingType.EASE_OUT_CUBIC,  # REVERSE_RAMP
        ]
        state.reveal_progress = progress
        state.opacity = 1.0
        state.velocity = Vector2(0, 0)
        # 1. Initialize Brush Size
        if brush_tool:
            state.brush_size = brush_tool.size_px
        elif state.brush_size <= 0:
            state.brush_size = BrushAnimator.calculate_brush_size(state.bounds, override_size=0.0)
        # 2. Select Easing
        if easing:
            easing_curve = easing
        else:
            seed = hash(
                (state.bounds.x, state.bounds.y, state.bounds.width, state.bounds.height)
            )
            rng = AnimatorUtils.Random(seed)
            random_type = rng.choice(trending_easings)
            easing_curve = EasingCurve(
                name=random_type.value,
                curve_type=random_type.value,
                parameters={"overshoot": 0.0},
            )
        # 3. Apply Easing to Progress
        eased_progress = easing_curve.apply(progress)
        state.reveal_progress = max(0.0, min(1.0, eased_progress))
        if progress >= 1.0:
            state.reveal_progress = 1.0
        # 4. Generate Path
        if state.path is None:
            state.path = BrushAnimator.generate_brush_path(state.bounds, brush_size=state.brush_size)
        # 5. Calculate Position
        state.brush_position = AnimatorUtils.interpolate_path(state.path, eased_progress)

    # [Public] Execute BRUSH animation update on layer state
    @staticmethod
    def update_brush_action(
        state: LayerAnimState,
        action: object,
        progress: float,
        animate_brush_fn: object,
    ) -> None:
        state.active_action_type = RevealStyle.BRUSH
        if animate_brush_fn is None:
            raise ValueError("animate_brush strategy must be injected via constructor")
        brush_tool = None
        if hasattr(action, "brush_tool") and action.brush_tool:
            brush_tool = action.brush_tool
        animate_brush_fn(state, progress, brush_tool=brush_tool, easing=action.easing)
        if hasattr(action, "path_direction"):
            direction = (
                action.path_direction.value
                if hasattr(action.path_direction, "value")
                else str(action.path_direction)
            )
            state.reveal_direction = direction
        else:
            state.reveal_direction = "horizontal"

    # [Helper] Ambil diameter brush saat ini
    @staticmethod
    def get_brush_diameter(brush: BrushCursorEntityBase) -> float:
        return brush.diameter

    # [Helper] Ambil radius efektif (setelah pressure modifier)
    @staticmethod
    def get_effective_radius(brush: BrushCursorEntityBase) -> float:
        return brush.effective_radius

    # [Helper] Ambil opacity efektif (setelah flow dan pressure)
    @staticmethod
    def get_effective_opacity(brush: BrushCursorEntityBase) -> float:
        return brush.effective_opacity

    # [Helper] Cek apakah brush sedang aktif melukis
    @staticmethod
    def is_brush_painting(brush: BrushCursorEntityBase) -> bool:
        return brush.is_active and brush.is_painting

    # [Helper] Konversi cursor entity ke summary dict
    @staticmethod
    def brush_entity_to_summary(entity: CursorEntity) -> dict:
        if isinstance(entity, BrushCursorEntity):
            return {
                "type": "brush",
                "painting": entity.is_painting,
                "active": entity.is_active,
                "position": entity.position_tuple,
            }
        elif isinstance(entity, DragCursorEntity):
            return {
                "type": "drag",
                "active": entity.is_active,
            }
        return {"type": "unknown"}

    # [Helper] Cek apakah entity adalah BrushCursorEntity
    @staticmethod
    def is_brush_type(entity: CursorEntity) -> bool:
        return isinstance(entity, BrushCursorEntity)

    # [Helper] Cek apakah entity adalah DragCursorEntity
    @staticmethod
    def is_drag_type(entity: CursorEntity) -> bool:
        return isinstance(entity, DragCursorEntity)

    # [Public] Generate a linear brush reveal path over a layer's bounds
    @staticmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: int = 3,
        duration: float = 1.5,
        brush_size: float = 0.0,
    ) -> AnimationPath:
        if brush_size <= 0:
            brush_size = BrushAnimator.calculate_brush_size(layer_bounds)
        start, end = AnimatorUtils.calculate_start_end_positions(layer_bounds, brush_size)
        return AnimatorUtils.generate_motion(start, end, duration)

    # [Utility] Normalisasi string ke BrushPathType enum
    @staticmethod
    def select_path_type(raw: str) -> BrushPathType:
        normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
        try:
            return BrushPathType(normalized)
        except ValueError:
            try:
                return BrushPathType[normalized.upper()]
            except KeyError:
                return BrushPathType.STRAIGHT

    # [Utility] Cek apakah path type memerlukan control points
    @staticmethod
    def needs_control_points(path_type: BrushPathType) -> bool:
        return path_type.requires_control_points

    # [Utility] Cek apakah path type menggunakan kurva
    @staticmethod
    def is_curve_path(path_type: BrushPathType) -> bool:
        return path_type.is_curved

    # [Utility] Calculate brush size based on layer bounds
    @staticmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: float = 0.0) -> float:
        if override_size > 0:
            return override_size
        w = layer_bounds.width
        h = layer_bounds.height
        return min(w, h) * 1.2

    # [Public] Create a properly configured BrushTool for a given layer
    @staticmethod
    def create_brush_tool_for_layer(layer_bounds: Rect, hardness: float = 0.3) -> BrushTool:
        size = max(layer_bounds.width, layer_bounds.height) * 1.1
        return BrushTool(size_px=size, hardness=hardness)

    # [Public] Generate organic brush reveal mask
    @staticmethod
    def generate_reveal_mask(
        layer_size: tuple[int, int],
        path: AnimationPath,
        progress: float,
        brush_size: float,
        blur_radius: float = 15.0,
        layer_origin: Vector2 | None = None,
        image_processor: object = None,
    ) -> object:
        if layer_origin is None:
            layer_origin = Vector2(0, 0)
        if image_processor is None:
            raise ValueError("image_processor (ImageProcessingPort) must be provided.")
        processor = image_processor
        width, height = layer_size
        mask = processor.create_canvas(width, height, (0, 0, 0, 255))
        points = getattr(path, "points", None)
        if points is None and hasattr(path, "to_points"):
            points = path.to_points()
        if not path or not points:
            if progress >= 1.0:
                return processor.create_canvas(width, height, (255, 255, 255, 255))
            return mask
        brush_radius = brush_size / 2
        total_points = len(points)
        current_idx = int(progress * (total_points - 1))
        current_idx = max(0, min(current_idx, total_points - 1))
        for i in range(current_idx + 1):
            pt = points[i]
            lx = pt.x - layer_origin.x
            ly = pt.y - layer_origin.y
            mask = processor.draw_ellipse(
                mask,
                (int(lx - brush_radius), int(ly - brush_radius)),
                (int(lx + brush_radius), int(ly + brush_radius)),
                color=(255, 255, 255, 255),
                fill=True,
            )
        if blur_radius > 0:
            mask = processor.gaussian_blur(mask, blur_radius)
        return mask

    # [Public] Generate organic brush reveal mask using BrushTool configuration
    @staticmethod
    def generate_reveal_mask_v2(
        layer_size: tuple[int, int],
        path: AnimationPath,
        progress: float,
        tool: BrushTool,
        layer_origin: Vector2 | None = None,
        image_processor: object = None,
    ) -> object:
        if layer_origin is None:
            layer_origin = Vector2(0, 0)
        return BrushAnimator.generate_reveal_mask(
            layer_size=layer_size,
            path=path,
            progress=progress,
            brush_size=tool.size_px,
            blur_radius=tool.blur_radius,
            layer_origin=layer_origin,
            image_processor=image_processor,
        )

    # [Public] Apply reveal mask to layer image
    @staticmethod
    def apply_mask_to_layer(
        layer_image: LayerEntity, mask: RevealMaskEntity, image_processor: object
    ) -> object:
        if image_processor is None:
            raise ValueError("image_processor (ImageProcessingPort) must be provided.")
        return image_processor.apply_mask(layer_image, mask)

    # [Utility] Hitung ukuran brush berdasarkan tekanan stylus
    @staticmethod
    def interpolate_brush_size(
        pressure: Pressure,
        min_size: float = 1.0,
        max_size: float = 50.0,
    ) -> float:
        return pressure.apply_linear(min_size, max_size)

    # [Utility] Terapkan kurva tekanan (gamma correction)
    @staticmethod
    def apply_pressure_curve(
        pressure: Pressure,
        gamma: float = 1.5,
    ) -> float:
        return pressure.apply_curve(gamma)

    # [Utility] Bungkus float mentah ke Pressure taxonomy (auto-clamped 0-1)
    @staticmethod
    def create_pressure_from_raw(raw: float) -> Pressure:
        return Pressure(value=raw)


animate_brush = BrushAnimator.animate_brush
update_brush_action = BrushAnimator.update_brush_action
get_brush_diameter = BrushAnimator.get_brush_diameter
get_effective_radius = BrushAnimator.get_effective_radius
get_effective_opacity = BrushAnimator.get_effective_opacity
is_brush_painting = BrushAnimator.is_brush_painting
brush_entity_to_summary = BrushAnimator.brush_entity_to_summary
is_brush_type = BrushAnimator.is_brush_type
is_drag_type = BrushAnimator.is_drag_type
generate_brush_path = BrushAnimator.generate_brush_path
select_path_type = BrushAnimator.select_path_type
needs_control_points = BrushAnimator.needs_control_points
is_curve_path = BrushAnimator.is_curve_path
calculate_brush_size = BrushAnimator.calculate_brush_size
create_brush_tool_for_layer = BrushAnimator.create_brush_tool_for_layer
generate_reveal_mask = BrushAnimator.generate_reveal_mask
generate_reveal_mask_v2 = BrushAnimator.generate_reveal_mask_v2
apply_mask_to_layer = BrushAnimator.apply_mask_to_layer
interpolate_brush_size = BrushAnimator.interpolate_brush_size
apply_pressure_curve = BrushAnimator.apply_pressure_curve
create_pressure_from_raw = BrushAnimator.create_pressure_from_raw
