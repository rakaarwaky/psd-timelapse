"""Module: capabilities_drag_processor.py"""
import math
from typing import List, Tuple

from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    Vector2,
    RevealStyle,
)
from modules.shared.src.common.taxonomy_base_vo import (
    DragState,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    CursorType,
    BrushType,
)
from modules.shared.src.animator.contract_animate_drag_port import (
    AnimateDragProtocol,
)
from modules.shared.src.animator.contract_generate_drag_path_port import (
    GenerateDragPathProtocol,
)
from modules.shared.src.animator.contract_drag_path_protocol import (
    DragPathGeneratorProtocol,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    CursorPath,
    CursorWaypoint,
    LayerAnimState,
    LayerEntity,
)
from modules.shared.src.animator.taxonomy_animator_utils_impl import AnimatorUtils, _AnimRNG


# ============================================================
# SECTION: capabilities_drag_animator
# ============================================================
# NOTE: Path generation removed - injected via state.path by Orchestrator (Blind Logic)

class DragAnimator(AnimateDragProtocol):
    # [Public] Wraps animate_drag instance call
    def __call__(
        self,
        state: LayerAnimState,
        target_pos: Vector2,
        eased_progress: float,
        raw_progress: float,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
    ) -> None:
        """Bridge: Match protocol signature."""
        self.animate_drag(
            state, target_pos, eased_progress, raw_progress,
            viewport_width, viewport_height, direction,
        )

    # [Public] Execute Drag Animation Strategy
    @staticmethod
    def animate_drag(
        state: LayerAnimState,
        target_pos: Vector2,
        eased_progress: float,
        raw_progress: float,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
    ) -> None:
        """
        Execute Drag Animation Strategy.
        REQUIRES: state.path must be pre-injected by Orchestrator.
        This function is "Blind" - it only processes, doesn't generate paths.
        """
        # 1. Validate path is injected (Blind Logic)
        if not state.path:
            raise ValueError(
                "state.path must be set by Orchestrator before calling animate_drag"
            )
        # Snap to start position on first frame
        if eased_progress == 0.0 and len(state.path.points) > 0:
            state.position = state.path.points[0]
        # 2. Position & Velocity
        if state.path:
            path_len = len(state.path.points)
            if path_len > 1:
                # Float index
                f_idx = eased_progress * (path_len - 1)
                # Base index and next index
                idx = int(f_idx)
                idx = max(0, min(idx, path_len - 1))
                next_idx = min(idx + 1, path_len - 1)
                # Fraction for interpolation
                t = f_idx - idx
                prev_pos = state.position  # Previous frame position
                # Lerp Position
                p1 = state.path.points[idx]
                p2 = state.path.points[next_idx]
                new_pos = p1.lerp(p2, t)
                # Calculate velocity before updating position
                # Note: Velocity might be very small, but continuous now.
                state.velocity = Vector2(new_pos.x - prev_pos.x, new_pos.y - prev_pos.y)
                state.position = new_pos
        # 3. Opacity (Removed fade-in as per user request)
        # state.opacity = min(1.0, raw_progress * 3)

# ============================================================
# SECTION: capabilities_drag_action_updater
# ============================================================

class DragActionUpdater:
    # [Public] Execute DRAG animation update on layer state
    @staticmethod
    def update_drag_action(
        state: LayerAnimState,
        action: object,
        eased: float,
        progress: float,
        viewport_width: int,
        viewport_height: int,
        animate_drag_fn: object,
        generate_drag_path_fn: object | None,
    ) -> Vector2 | None:
        """
        Execute DRAG animation update on layer state.
        Args:
            state: Layer animation state to update
            action: Action with target_position
            eased: Eased progress value
            progress: Raw progress value
            viewport_width: Viewport width
            viewport_height: Viewport height
            animate_drag_fn: Injected drag animation function
            generate_drag_path_fn: Injected path generation function
        Returns:
            Updated cursor position or None
        """
        # Set action type for compositor cursor selection
        state.active_action_type = RevealStyle.DRAG
        # Validate strategy is injected
        if animate_drag_fn is None:
            raise ValueError("animate_drag strategy must be injected via constructor")
        # Determine direction from SmartAction or Aspect Ratio
        direction = DragActionUpdater._determine_drag_direction(state, action)
        # Generate path if not already set (Orchestration: inject tools)
        if not state.path and generate_drag_path_fn:
            state.path = generate_drag_path_fn(
                action.target_position,
                viewport_width,
                viewport_height,
                direction=direction,
                start_position=state.position,
            )
        animate_drag_fn(
            state,
            action.target_position,
            eased,
            progress,
            viewport_width,
            viewport_height,
            direction=direction,
        )
        # Update Cursor to match dragged item
        return state.position

    @staticmethod
    def _determine_drag_direction(state: LayerAnimState, action: object) -> str:
        """Determine drag direction from action or aspect ratio."""
        direction = "auto"
        if hasattr(action, "path_direction"):
            p_dir = str(action.path_direction)
            if "vertical" in p_dir.lower():
                direction = "top"
            elif "horizontal" in p_dir.lower():
                direction = "left"
        # If still auto, use Inverted Aspect Ratio Logic
        if direction == "auto":
            is_horizontal_shape = state.bounds.width >= state.bounds.height
            if is_horizontal_shape:
                direction = "top"
            else:
                direction = "left"
        return direction

# ============================================================
# SECTION: capabilities_drag_path_generator
# ============================================================

class DragPathGenerator(GenerateDragPathProtocol, DragPathGeneratorProtocol):
    # [Public] Wraps generate_drag_path instance call
    def __call__(
        self,
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
    ) -> AnimationPath:
        """Bridge: Match protocol signature."""
        return self.generate_drag_path(
            target_position, viewport_width, viewport_height, direction, duration
        )

    # [Public] Generate a drag-and-drop animation path
    @staticmethod
    def generate_drag_path(
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
        **kwargs: object,
    ) -> AnimationPath:
        """
        Generate a drag-and-drop animation path.
        Element flies in from off-screen to target position.
        Args:
            target_position: Final position in world space.
            viewport_width/height: Viewport dimensions.
            direction: Entry direction (left, right, top, bottom, auto).
            duration: Animation duration in seconds.
        Returns:
            AnimationPath with control points.
        """
        # 1. Determine entry point (Sidebar/Off-screen)
        # Default to "left" (common Layers Panel location)
        if direction == "auto":
            direction = "left"
        margin = 80  # Off-screen start
        # Simulate picking from a vertical stack (Sidebar)
        rng = AnimatorUtils.Random()
        if direction == "left":
            # Random vertical start to simulate different layers in a list
            start_y = target_position.y + rng.uniform(-200, 200)
            start = Vector2(-margin, start_y)
        elif direction == "right":
            start = Vector2(viewport_width + margin, target_position.y)
        elif direction == "top":
            start = Vector2(target_position.x, -margin)
        else:  # bottom
            start = Vector2(target_position.x, viewport_height + margin)
        # Use provided start position if explicitly passed
        if "start_position" in kwargs and kwargs["start_position"] is not None:
            start = kwargs["start_position"]
        # 2. Generate path with a slight curve (not perfectly straight)
        # We use a simple quadratic bezier for natural hand arc
        mid_x = (start.x + target_position.x) / 2
        mid_y = (start.y + target_position.y) / 2 - 100  # Moderate upward arc
        control = Vector2(mid_x, mid_y)
        return AnimatorUtils.generate_quadratic_motion(
            start, control, target_position, duration=duration, segments=100
        )

# ============================================================
# SECTION: capabilities_drag_state_tracker
# ============================================================

class DragStateTracker:
    # [Utility] Normalisasi string ke DragState enum
    @staticmethod
    def resolve_drag_state(raw: str) -> DragState:
        """
        Normalisasi string ke DragState enum.
        Fallback ke member pertama.
        """
        normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
        try:
            return DragState(normalized.lower())
        except ValueError:
            try:
                return DragState[normalized]
            except KeyError:
                return next(iter(DragState))

    # [Utility] Cek apakah sedang dalam state drag aktif
    @staticmethod
    def is_dragging(state: DragState) -> bool:
        """Cek apakah sedang dalam state drag aktif."""
        return state.value in ("dragging", "active", "moving")

    # [Utility] Cek apakah drag state idle
    @staticmethod
    def is_idle(state: DragState) -> bool:
        """Cek apakah drag state idle."""
        return state.value in ("idle", "none", "released")

# ============================================================
# SECTION: capabilities_cursor_path_generator
# ============================================================

class CursorPathGenerator:
    # [Utility] Generate a smooth, humanlike cursor path between two points
    @staticmethod
    def generate_cursor_path(
        start: Tuple[float, float],
        end: Tuple[float, float],
        duration_frames: int,
        brush: BrushType = BrushType.ROUND,
        curve_intensity: float = 0.3,
        seed: int = 0,
    ) -> CursorPath:
        """
        Generate a smooth, humanlike cursor path between two points.
        The path uses a quadratic bezier curve with a randomized control
        point to simulate natural hand movement. The cursor accelerates
        at the start and decelerates at the end using ease-in-out timing.
        Args:
            start: (x, y) start position.
            end: (x, y) end position.
            duration_frames: How many frames the movement takes.
            brush: Brush type being used.
            curve_intensity: How much the path curves (0 = straight).
            seed: Random seed for reproducibility.
        Returns:
            CursorPath with interpolated waypoints.
        """
        rng = _AnimRNG(seed)
        # Calculate distance for control point offset
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        distance = math.sqrt(dx * dx + dy * dy)
        # Randomized control point (perpendicular offset)
        mid_x = (start[0] + end[0]) / 2
        mid_y = (start[1] + end[1]) / 2
        # Perpendicular direction
        if distance > 0:
            perp_x = -dy / distance
            perp_y = dx / distance
        else:
            perp_x, perp_y = 0, 0
        offset = distance * curve_intensity * (rng.random() - 0.5) * 2
        ctrl_x = mid_x + perp_x * offset
        ctrl_y = mid_y + perp_y * offset
        # Generate waypoints along the bezier curve
        waypoints: List[CursorWaypoint] = []
        frames = max(duration_frames, 2)
        for i in range(frames):
            # Normalized time 0-1
            t_linear = i / (frames - 1)
            # Ease-in-out (smoothstep)
            t = t_linear * t_linear * (3 - 2 * t_linear)
            # Quadratic bezier: B(t) = (1-t)^2 P0 + 2(1-t)t P1 + t^2 P2
            inv_t = 1 - t
            x = inv_t * inv_t * start[0] + 2 * inv_t * t * ctrl_x + t * t * end[0]
            y = inv_t * inv_t * start[1] + 2 * inv_t * t * ctrl_y + t * t * end[1]
            # Add micro-jitter to simulate hand tremor
            jitter = max(0.5, distance * 0.002)
            x += rng.gauss(0, jitter)
            y += rng.gauss(0, jitter)
            # Pressure: ramp up at start, sustain, ramp down at end
            if t_linear < 0.1:
                pressure = t_linear / 0.1
            elif t_linear > 0.9:
                pressure = (1 - t_linear) / 0.1
            else:
                pressure = 1.0
            waypoints.append(
                CursorWaypoint(
                    x=round(x, 1),
                    y=round(y, 1),
                    frame=i,
                    pressure=round(pressure, 3),
                )
            )
        return CursorPath(
            waypoints=waypoints,
            cursor_type=CursorType.BRUSH,
            brush_type=brush,
            total_frames=frames,
        )

    # [Utility] Generate cursor paths for an entire layer sequence
    @staticmethod
    def generate_layer_cursor_paths(
        layers: List[LayerEntity],
        canvas_width: int,
        canvas_height: int,
        frames_per_move: int = 12,
    ) -> List[CursorPath]:
        """
        Generate cursor paths for an entire layer sequence.
        The cursor moves from canvas center to each layer center in order.
        Args:
            layers: Ordered list of layers (the reveal sequence).
            canvas_width: Canvas width.
            canvas_height: Canvas height.
            frames_per_move: Frames for each cursor movement.
        Returns:
            List of CursorPath objects, one per layer transition.
        """
        paths: List[CursorPath] = []
        current_pos = (canvas_width / 2.0, canvas_height / 2.0)
        for i, layer in enumerate(layers):
            bounds = getattr(layer, "bounds", None)
            if bounds:
                target_x = getattr(bounds, "x", 0) + getattr(bounds, "width", 0) / 2
                target_y = getattr(bounds, "y", 0) + getattr(bounds, "height", 0) / 2
            else:
                target_x = canvas_width / 2.0
                target_y = canvas_height / 2.0
            target = (target_x, target_y)
            path = CursorPathGenerator.generate_cursor_path(
                start=current_pos,
                end=target,
                duration_frames=frames_per_move,
                seed=i,
            )
            paths.append(path)
            current_pos = target
        return paths


generate_drag_path = DragPathGenerator.generate_drag_path
is_dragging = DragStateTracker.is_dragging
is_idle = DragStateTracker.is_idle
resolve_drag_state = DragStateTracker.resolve_drag_state

