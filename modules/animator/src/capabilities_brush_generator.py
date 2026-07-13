"""Module: capabilities_brush_generator.py"""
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
    BrushPathType,
    BrushTool,
    DragCursorEntity,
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

# ============================================================
# SECTION: capabilities_brush_animator
# ============================================================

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
        """Execute Brush Animation Strategy.
        Target Size: < 30 lines.
        """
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
        # Use Logic Module
        if brush_tool:
            state.brush_size = brush_tool.size_px
        elif state.brush_size <= 0:
            state.brush_size = BrushSizeCalculator.calculate_brush_size(state.bounds, override_size=0.0)
        # 2. Select Easing: Use provided easing from Action, or fallback to random
        if easing:
            easing_curve = easing
        else:
            # Legacy behavior: deterministic random easing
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
        # 3. Apply Easing to Progress (Time)
        eased_progress = easing_curve.apply(progress)
        # Update reveal progress for Masking (so paint reveals with same timing as cursor)
        # Ensure strict clamping to [0.0, 1.0] to avoid floating point cursor artifacts
        state.reveal_progress = max(0.0, min(1.0, eased_progress))
        # Force complete if input progress is complete
        if progress >= 1.0:
            state.reveal_progress = 1.0
        # 4. Generate Path (once, cached on state)
        if state.path is None:
            state.path = BrushPathGenerator.generate_brush_path(state.bounds, brush_size=state.brush_size)
        # 5. Calculate Position (Space)
        # Use Logic Module to get position on path (Trajectory)
        # Strategy only controls 't' (Time)
        state.brush_position = AnimatorUtils.interpolate_path(state.path, eased_progress)

# ============================================================
# SECTION: capabilities_brush_action_updater
# ============================================================

class BrushActionUpdater:
    # [Public] Execute BRUSH animation update on layer state
    @staticmethod
    def update_brush_action(
        state: LayerAnimState,
        action: object,
        progress: float,
        animate_brush_fn: object,
    ) -> None:
        """
        Execute BRUSH animation update on layer state.
        Args:
            state: Layer animation state to update
            action: Action with optional brush_tool
            progress: Raw progress value
            animate_brush_fn: Injected brush animation function
        """
        # Set action type for compositor cursor selection
        state.active_action_type = RevealStyle.BRUSH
        # Validate strategy is injected
        if animate_brush_fn is None:
            raise ValueError("animate_brush strategy must be injected via constructor")
        # Get BrushTool from Action or Config
        brush_tool = None
        if hasattr(action, "brush_tool") and action.brush_tool:
            brush_tool = action.brush_tool
        animate_brush_fn(state, progress, brush_tool=brush_tool, easing=action.easing)
        # Set direction from SmartAction if available
        if hasattr(action, "path_direction"):
            direction = (
                action.path_direction.value
                if hasattr(action.path_direction, "value")
                else str(action.path_direction)
            )
            state.reveal_direction = direction
        else:
            state.reveal_direction = "horizontal"

# ============================================================
# SECTION: capabilities_brush_base_initializer
# ============================================================

class BrushBaseOps:
    # [Helper] Ambil diameter brush saat ini
    @staticmethod
    def get_brush_diameter(brush: BrushCursorEntityBase) -> float:
        """Ambil diameter brush saat ini."""
        return brush.diameter

    # [Helper] Ambil radius efektif (setelah pressure modifier)
    @staticmethod
    def get_effective_radius(brush: BrushCursorEntityBase) -> float:
        """Ambil radius efektif (setelah pressure modifier)."""
        return brush.effective_radius

    # [Helper] Ambil opacity efektif (setelah flow dan pressure)
    @staticmethod
    def get_effective_opacity(brush: BrushCursorEntityBase) -> float:
        """Ambil opacity efektif (setelah flow dan pressure)."""
        return brush.effective_opacity

    # [Helper] Cek apakah brush sedang aktif melukis
    @staticmethod
    def is_brush_painting(brush: BrushCursorEntityBase) -> bool:
        """Cek apakah brush sedang aktif melukis."""
        return brush.is_active and brush.is_painting

# ============================================================
# SECTION: capabilities_brush_entity_driver
# ============================================================

class BrushEntityDriver:
    # [Helper] Konversi cursor entity ke summary dict
    @staticmethod
    def brush_entity_to_summary(entity: CursorEntity) -> dict:
        """Konversi cursor entity ke summary dict."""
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
        """Cek apakah entity adalah BrushCursorEntity."""
        return isinstance(entity, BrushCursorEntity)

    # [Helper] Cek apakah entity adalah DragCursorEntity
    @staticmethod
    def is_drag_type(entity: CursorEntity) -> bool:
        """Cek apakah entity adalah DragCursorEntity."""
        _serialize = SerializeConcern()
        _mask = RevealMaskEntity()
        return isinstance(entity, DragCursorEntity)

# ============================================================
# SECTION: capabilities_brush_path_generator
# ============================================================

class BrushPathGenerator:
    # [Public] Generate a linear brush reveal path over a layer's bounds
    @staticmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: int = 3,
        duration: float = 1.5,
        brush_size: float = 0.0,
    ) -> AnimationPath:
        """
        Generate a linear brush reveal path over a layer's bounds.
        Delegates to granular logic modules.
        Pure Geometry: No Easing applied here.
        """
        # 1. Calculate Size (if not provided)
        if brush_size <= 0:
            brush_size = BrushSizeCalculator.calculate_brush_size(layer_bounds)
        # 2. Calculate Positions
        start, end = AnimatorUtils.calculate_start_end_positions(layer_bounds, brush_size)
        # 3. Generate Motion (Pure Linear Geometry points)
        return AnimatorUtils.generate_motion(start, end, duration)

# ============================================================
# SECTION: capabilities_brush_path_strategy_selector
# ============================================================

class BrushPathSelector:
    # [Utility] Normalisasi string ke BrushPathType enum
    @staticmethod
    def select_path_type(raw: str) -> BrushPathType:
        """
        Normalisasi string ke BrushPathType enum.
        Fallback ke STRAIGHT.
        """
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
        """Cek apakah path type memerlukan control points."""
        return path_type.requires_control_points

    # [Utility] Cek apakah path type menggunakan kurva
    @staticmethod
    def is_curve_path(path_type: BrushPathType) -> bool:
        """Cek apakah path type menggunakan kurva."""
        return path_type.is_curved

# ============================================================
# SECTION: capabilities_brush_size_calculator
# ============================================================

class BrushSizeCalculator:
    # [Utility] Calculate brush size based on layer bounds
    @staticmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: float = 0.0) -> float:
        """
        Calculate brush size.
        Rule: min(width, height) * 1.2 to ensure precision reveal without massive overshoot.
        """
        if override_size > 0:
            return override_size
        w = layer_bounds.width
        h = layer_bounds.height
        # Precision logic: Use smaller dimension to avoid "blob" effect on long rectangles
        return min(w, h) * 1.2

# ============================================================
# SECTION: capabilities_brush_tool_creator
# ============================================================

class BrushToolCreator:
    # [Public] Create a properly configured BrushTool for a given layer
    @staticmethod
    def create_brush_tool_for_layer(layer_bounds: Rect, hardness: float = 0.3) -> BrushTool:
        """
        Create a properly configured BrushTool for a given layer.
        Args:
            layer_bounds: The layer's bounding rectangle.
            hardness: Edge hardness (0.0 = soft/blurry, 1.0 = sharp).
        Returns:
            A BrushTool configured for organic reveal animation.
        """
        size = max(layer_bounds.width, layer_bounds.height) * 1.1
        return BrushTool(size_px=size, hardness=hardness)

# ============================================================
# SECTION: capabilities_reveal_mask_generator
# ============================================================

class RevealMaskGenerator:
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
        """
        Generate organic brush reveal mask.
        Args:
            layer_size: (width, height) of the layer image
            path: Animation path containing brush stroke points (World Space)
            progress: Current reveal progress (0.0 to 1.0)
            brush_size: Diameter of brush stroke
            blur_radius: Edge blur for organic feel
            layer_origin: Top-left World position of the layer
            image_processor: REQUIRED ImageProcessingPort implementation.
        Returns:
            Grayscale mask image (L mode). White = visible, Black = hidden.
        Raises:
            ValueError: If image_processor is not provided.
        """
        if layer_origin is None:
            layer_origin = Vector2(0, 0)
        if image_processor is None:
            raise ValueError("image_processor (ImageProcessingPort) must be provided.")
        processor = image_processor
        width, height = layer_size
        # Create black mask (invisible start)
        mask = processor.create_canvas(width, height, (0, 0, 0, 255))
        # Support for both AnimationPath (has .points) and MotionPath (has .keyframes / .to_points)
        points = getattr(path, "points", None)
        if points is None and hasattr(path, "to_points"):
            points = path.to_points()
        if not path or not points:
            # No path = full reveal at progress 1.0
            if progress >= 1.0:
                return processor.create_canvas(width, height, (255, 255, 255, 255))
            return mask
        # Calculate brush radius
        brush_radius = brush_size / 2
        # Calculate how many points to draw based on progress
        total_points = len(points)
        current_idx = int(progress * (total_points - 1))
        current_idx = max(0, min(current_idx, total_points - 1))
        # Draw cumulative path strokes
        for i in range(current_idx + 1):
            pt = points[i]
            # Transform World Space -> Layer Local Space
            lx = pt.x - layer_origin.x
            ly = pt.y - layer_origin.y
            # Draw circle at each point
            mask = processor.draw_ellipse(
                mask,
                (int(lx - brush_radius), int(ly - brush_radius)),
                (int(lx + brush_radius), int(ly + brush_radius)),
                color=(255, 255, 255, 255),
                fill=True,
            )
        # Apply gaussian blur for smooth organic edge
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
        """
        Generate organic brush reveal mask using BrushTool configuration.
        Args:
            layer_size: (width, height) of the layer image.
            path: Animation path containing brush stroke points (World Space).
            progress: Current reveal progress (0.0 to 1.0).
            tool: BrushTool configuration object.
            layer_origin: Top-left World position of the layer.
            image_processor: REQUIRED ImageProcessingPort implementation.
        Returns:
            Grayscale mask image (L mode). White = visible, Black = hidden.
        """
        if layer_origin is None:
            layer_origin = Vector2(0, 0)
        # Delegate to original function using BrushTool properties
        return RevealMaskGenerator.generate_reveal_mask(
            layer_size=layer_size,
            path=path,
            progress=progress,
            brush_size=tool.size_px,
            blur_radius=tool.blur_radius,
            layer_origin=layer_origin,
            image_processor=image_processor,
        )

# ============================================================
# SECTION: capabilities_mask_applier
# ============================================================

class MaskApplier:
    # [Public] Apply reveal mask to layer image
    @staticmethod
    def apply_mask_to_layer(
        layer_image: LayerEntity, mask: RevealMaskEntity, image_processor: object
    ) -> object:
        """
        Apply reveal mask to layer image.
        Args:
            layer_image: Original layer image (RGBA)
            mask: Reveal mask (grayscale)
            image_processor: REQUIRED ImageProcessingPort implementation.
        Returns:
            Masked layer image with updated alpha channel
        Raises:
            ValueError: If image_processor is not provided.
        """
        if image_processor is None:
            raise ValueError("image_processor (ImageProcessingPort) must be provided.")
        return image_processor.apply_mask(layer_image, mask)

# ============================================================
# SECTION: capabilities_pressure_interpolator
# ============================================================

class PressureInterpolator:
    # [Utility] Hitung ukuran brush berdasarkan tekanan stylus
    @staticmethod
    def interpolate_brush_size(
        pressure: Pressure,
        min_size: float = 1.0,
        max_size: float = 50.0,
    ) -> float:
        """
        Hitung ukuran brush berdasarkan tekanan stylus.
        Linear interpolation antara min_size dan max_size.
        """
        return pressure.apply_linear(min_size, max_size)

    # [Utility] Terapkan kurva tekanan (gamma correction)
    @staticmethod
    def apply_pressure_curve(
        pressure: Pressure,
        gamma: float = 1.5,
    ) -> float:
        """
        Terapkan kurva tekanan (gamma correction).
        gamma > 1.0: lebih sensitif di tekanan tinggi.
        gamma < 1.0: lebih sensitif di tekanan rendah.
        """
        return pressure.apply_curve(gamma)

    # [Utility] Bungkus float mentah ke Pressure taxonomy (auto-clamped 0-1)
    @staticmethod
    def create_pressure_from_raw(raw: float) -> Pressure:
        """Bungkus float mentah ke Pressure taxonomy (auto-clamped 0-1)."""
        return Pressure(value=raw)


apply_mask_to_layer = MaskApplier.apply_mask_to_layer
apply_pressure_curve = PressureInterpolator.apply_pressure_curve
brush_entity_to_summary = BrushEntityDriver.brush_entity_to_summary
calculate_brush_size = BrushSizeCalculator.calculate_brush_size
create_brush_tool_for_layer = BrushToolCreator.create_brush_tool_for_layer
create_pressure_from_raw = PressureInterpolator.create_pressure_from_raw
generate_brush_path = BrushPathGenerator.generate_brush_path
generate_reveal_mask = RevealMaskGenerator.generate_reveal_mask
generate_reveal_mask_v2 = RevealMaskGenerator.generate_reveal_mask_v2
get_brush_diameter = BrushBaseOps.get_brush_diameter
get_effective_opacity = BrushBaseOps.get_effective_opacity
get_effective_radius = BrushBaseOps.get_effective_radius
interpolate_brush_size = PressureInterpolator.interpolate_brush_size
is_brush_painting = BrushBaseOps.is_brush_painting

is_brush_type = BrushEntityDriver.is_brush_type
is_curve_path = BrushPathSelector.is_curve_path
is_drag_type = BrushEntityDriver.is_drag_type
needs_control_points = BrushPathSelector.needs_control_points
select_path_type = BrushPathSelector.select_path_type
update_brush_action = BrushActionUpdater.update_brush_action

