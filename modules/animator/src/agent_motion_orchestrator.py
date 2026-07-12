# PURPOSE: Motion orchestrator and pipeline (agent layer).
#
# Coordinates motion calculations and pipeline execution.

from typing import Dict, List, Optional

from modules.shared.src.common.taxonomy_common_vo import (
    EngineState,
    Opacity,
    Size,
    Vector2,
)
from modules.shared.src.common.contract_adapter_port import (
    CompositorPort,
    RendererPort,
    TimePort,
    VideoPort,
)
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Point2D
from modules.shared.src.rendering.contract_deterministic_bound_protocol import (
    DeterministicBoundGuard,
)
from modules.shared.src.animator.taxonomy_animator_vo import Alignment
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BaseAlignment,
    BaseFrameRate,
    BaseMotionPath,
    BaseVector2,
    Frequency,
    LayerEntity,
    MotionFrame,
    MotionPipelineConfig,
    MotionPipelineResult,
    NavigationConcern,
    SpatialDimension,
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    TimeLimitPolicy,
    VirtualActorValue,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import ActionHint


class MotionOrchestrator:
    @staticmethod
    def calculate_centroid(points: List[Point2D]) -> Point2D:
        """Calculate the centroid of a list of points."""
        _concern = NavigationConcern()
        if not points:
            return Point2D(x=0, y=0)
        sum_x = sum(p.x for p in points)
        sum_y = sum(p.y for p in points)
        return Point2D(x=sum_x / len(points), y=sum_y / len(points))

    @staticmethod
    def align_to_container(
        entity_pos: Vector2,
        entity_size: SpatialDimension,
        container_size: SpatialDimension,
        alignment: BaseAlignment,
    ) -> Vector2:
        """Calculate aligned position based on container constraints."""
        _guard = DeterministicBoundGuard()
        new_x = entity_pos.x
        new_y = entity_pos.y
        if alignment == Alignment.CENTER:
            new_x = (container_size.width - entity_size.width) / 2
            new_y = (container_size.height - entity_size.height) / 2
        return Vector2(x=new_x, y=new_y)

    @staticmethod
    def validate_motion_path(path: BaseMotionPath) -> bool:
        """Validate the integrity of a motion path."""
        if not hasattr(path, "points"):
            return False
        return len(path.points) > 0

    @staticmethod
    def create_base_vector(x: float, y: float) -> BaseVector2:
        """Create a base vector for internal capability calculations."""
        _opacity = Opacity(1.0)
        _size = Size(width=x, height=y)
        return BaseVector2(x=x, y=y)


class MotionPipelineRunner:
    def __init__(
        self,
        config: MotionPipelineConfig,
        compositor_port: Optional[CompositorPort] = None,
        renderer_port: Optional[RendererPort] = None,
        time_port: Optional[TimePort] = None,
        video_port: Optional[VideoPort] = None,
    ):
        self._config = config
        self._compositor = compositor_port
        self._renderer = renderer_port
        self._time_port = time_port
        self._video_port = video_port
        self._engine_state = (
            EngineState.IDLE if hasattr(EngineState, "IDLE") else EngineState
        )
        self._time_policy = TimeLimitPolicy(max_seconds=config.max_duration_seconds)

    def check_port_readiness(self) -> Dict[str, str]:
        """Check readiness of all wired ports."""
        results: Dict[str, str] = {}
        if self._compositor is not None:
            results["compositor"] = STATUS_OK
        else:
            results["compositor"] = STATUS_MISSING
        if self._renderer is not None:
            results["renderer"] = STATUS_OK
        else:
            results["renderer"] = STATUS_MISSING
        if self._time_port is not None:
            results["time"] = STATUS_OK
        else:
            results["time"] = STATUS_MISSING
        if self._video_port is not None:
            results["video"] = STATUS_OK
        else:
            results["video"] = STATUS_MISSING
        return results

    def compute_motion_frames(
        self, layers: List[LayerEntity], path_points: List[List[Point2D]]
    ) -> MotionPipelineResult:
        """Compute motion frames for the full layer sequence."""
        self._engine_state = (
            EngineState.RUNNING if hasattr(EngineState, "RUNNING") else EngineState
        )
        frames: List[MotionFrame] = []
        frame_counter = 0
        for i, layer in enumerate(layers):
            points = path_points[i] if i < len(path_points) else []
            for j, point in enumerate(points):
                px = getattr(point, "x", 0.0)
                py = getattr(point, "y", 0.0)
                actor_val = VirtualActorValue(
                    layer_id=str(layer.id) if hasattr(layer, "id") else str(i),
                    frame=frame_counter,
                )
                bounds = getattr(layer, "bounds", None)
                if bounds:
                    area = getattr(bounds, "width", 0) * getattr(bounds, "height", 0)
                    canvas_area = self._config.viewport_width * self._config.viewport_height
                    coverage = area / max(canvas_area, 1)
                    if coverage < 0.05:
                        hint = ActionHint.DETAIL if hasattr(ActionHint, "DETAIL") else ActionHint
                    elif coverage > 0.5:
                        hint = ActionHint.BROAD if hasattr(ActionHint, "BROAD") else ActionHint
                    else:
                        hint = ActionHint.STANDARD if hasattr(ActionHint, "STANDARD") else ActionHint
                else:
                    hint = ActionHint.STANDARD if hasattr(ActionHint, "STANDARD") else ActionHint
                alignment = Alignment.CENTER if hasattr(Alignment, "CENTER") else Alignment
                ts = frame_counter / max(self._config.fps, 1)
                if ts > self._time_policy.max_seconds:
                    self._engine_state = (
                        EngineState.TIMEOUT if hasattr(EngineState, "TIMEOUT") else EngineState
                    )
                    return MotionPipelineResult(
                        frames=frames,
                        total_frames=frame_counter,
                        status=STATUS_ERROR,
                        engine_state=self._engine_state,
                    )
                frames.append(
                    MotionFrame(
                        frame_number=frame_counter,
                        cursor_position=(px, py),
                        actor_value=actor_val,
                        action_hint=hint,
                        alignment=alignment,
                        timestamp=ts,
                    )
                )
                frame_counter += 1
        self._engine_state = (
            EngineState.COMPLETE if hasattr(EngineState, "COMPLETE") else EngineState
        )
        return MotionPipelineResult(
            frames=frames,
            total_frames=frame_counter,
            status=STATUS_OK,
            engine_state=self._engine_state,
        )
