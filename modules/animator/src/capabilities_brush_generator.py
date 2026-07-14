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
    Rect,
)
from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    Vector2,
)
from modules.shared.src.animator.taxonomy_animator_constant import (
    BRUSH_RADIUS_DIVISOR,
    COLOR_BLACK,
    COLOR_WHITE,
    DEFAULT_BLUR_RADIUS,
    DEFAULT_BRUSH_HARDNESS,
    DEFAULT_BRUSH_SIZE_MULTIPLIER,
    OPACITY_ZERO,
)


class BrushGenerator(BrushGeneratorProtocol):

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

    @staticmethod
    def create_brush_tool_for_layer(layer_bounds: Rect, hardness: float = DEFAULT_BRUSH_HARDNESS) -> BrushTool:
        size = max(layer_bounds.width, layer_bounds.height) * DEFAULT_BRUSH_SIZE_MULTIPLIER
        return BrushTool(size_px=size, hardness=hardness)

    @staticmethod
    def generate_reveal_mask(
        layer_size: tuple[int, int],
        path: AnimationPath,
        progress: float,
        brush_size: float,
        blur_radius: float = DEFAULT_BLUR_RADIUS,
        layer_origin: Vector2 | None = None,
        image_processor: object = None,
    ) -> object:
        if layer_origin is None:
            layer_origin = Vector2(0, 0)
        if image_processor is None:
            raise ValueError("image_processor (ImageProcessingPort) must be provided.")
        processor = image_processor
        width, height = layer_size
        mask = processor.create_canvas(width, height, COLOR_BLACK)
        points = getattr(path, "points", None)
        if points is None and hasattr(path, "to_points"):
            points = path.to_points()
        if not path or not points:
            if progress >= 1.0:
                return processor.create_canvas(width, height, COLOR_WHITE)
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
                color=COLOR_WHITE,
                fill=True,
            )
        if blur_radius > 0:
            mask = processor.gaussian_blur(mask, blur_radius)
        return mask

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

    @staticmethod
    def apply_mask_to_layer(
        layer_image: LayerEntity, mask: RevealMaskEntity, image_processor: object
    ) -> object:
        if image_processor is None:
            raise ValueError("image_processor (ImageProcessingPort) must be provided.")
        return image_processor.apply_mask(layer_image, mask)
