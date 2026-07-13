"""Module: capabilities_brush_generator.py

Responsibilities:
- Manage stylus/pressure sensitivity interpolation.
- Generate brush tool entities, path selectors, and organic reveal masks.
"""

from modules.shared.src.animator.contract_brush_generator_protocol import (
    BrushGeneratorProtocol,
)
from modules.shared.src.animator.taxonomy_animator_entity import RevealMaskEntity
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushPathType,
    BrushTool,
    LayerEntity,
    Pressure,
    Rect,
)
from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    Rect2D,
    Vector2,
)


class BrushGenerator(BrushGeneratorProtocol):

    # [Public] Generate a linear brush reveal path over a layer's bounds
    @staticmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: int = 3,
        duration: float = 1.5,
        brush_size: float = 0.0,
    ) -> AnimationPath:
        if brush_size <= 0:
            brush_size = BrushGenerator.calculate_brush_size(layer_bounds)
        radius = brush_size / 2.0
        overshoot = radius * 1.2
        start_offset = radius * 1.2
        is_vertical = layer_bounds.height > layer_bounds.width
        cx = layer_bounds.x + layer_bounds.width / 2
        cy = layer_bounds.y + layer_bounds.height / 2
        if is_vertical:
            start = Vector2(cx, layer_bounds.y - start_offset)
            end = Vector2(cx, layer_bounds.y + layer_bounds.height + overshoot)
        else:
            start = Vector2(layer_bounds.x - start_offset, cy)
            end = Vector2(layer_bounds.x + layer_bounds.width + overshoot, cy)
        segments = 600
        points = [Vector2(start.x + (end.x - start.x) * (i / segments),
                          start.y + (end.y - start.y) * (i / segments))
                  for i in range(segments + 1)]
        return AnimationPath(points=points, duration=duration, start_position=start, end_position=end)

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
        return BrushGenerator.generate_reveal_mask(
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


generate_brush_path = BrushGenerator.generate_brush_path
select_path_type = BrushGenerator.select_path_type
needs_control_points = BrushGenerator.needs_control_points
is_curve_path = BrushGenerator.is_curve_path
calculate_brush_size = BrushGenerator.calculate_brush_size
create_brush_tool_for_layer = BrushGenerator.create_brush_tool_for_layer
generate_reveal_mask = BrushGenerator.generate_reveal_mask
generate_reveal_mask_v2 = BrushGenerator.generate_reveal_mask_v2
apply_mask_to_layer = BrushGenerator.apply_mask_to_layer
interpolate_brush_size = BrushGenerator.interpolate_brush_size
apply_pressure_curve = BrushGenerator.apply_pressure_curve
create_pressure_from_raw = BrushGenerator.create_pressure_from_raw
