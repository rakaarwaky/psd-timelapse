"""
Narrative Pipeline Module

Responsibilities:
- Build design narrative from PSD layers
- Resolve legacy narrative modes
- Camera/frame-rate planning
"""

from typing import Dict, List, Optional

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_ACTION_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    OUTRO_DURATION,
    PROJECT_KEY_PATTERN,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
)
from modules.shared.src.common.taxonomy_common_vo import (
    FrameRate,
    Duration,
    LayerCollectionVO,
)
from modules.shared.src.scripting.contract_narrative_resolver_protocol import NarrativeResolverProtocol
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    DesignNarrative,
    SimulationMode,
    EasingFunction,
    NarrativePerspective,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
)
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ScriptDirectorConfig,
)
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import (
    CameraType,
    ViewportEntity,
    CameraAction,
    TimelineEntity,
    RenderSegment,
)
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassificationResult,
)
from modules.shared.src.scripting.taxonomy_scripting_world_entity import (
    WorldEntity,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
    AlgorithmicTemperament,
    TemperamentStyle,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    SequencePlan as SequencePlanValue,
)
from modules.shared.src.animator.taxonomy_animator_camera_vo import WorldCoordinate

_ALIASES: dict[str, SimulationMode] = {
    "organic": SimulationMode.ORGANIC_SESSION,
    "organic_session": SimulationMode.ORGANIC_SESSION,
    "methodical": SimulationMode.METHODICAL_CONSTRUCTION,
    "methodical_construction": SimulationMode.METHODICAL_CONSTRUCTION,
    "chaotic": SimulationMode.CHAOTIC_EXPLORATION,
    "chaotic_exploration": SimulationMode.CHAOTIC_EXPLORATION,
    "dramatic": SimulationMode.DRAMATIC_REVEAL,
    "dramatic_reveal": SimulationMode.DRAMATIC_REVEAL,
    "linear": SimulationMode.LINEAR_TIMELAPSE,
    "linear_timelapse": SimulationMode.LINEAR_TIMELAPSE,
    "raw": SimulationMode.LINEAR_TIMELAPSE,
}


class NarrativePipeline(NarrativeResolverProtocol):
    # --- Legacy resolver ---

    @staticmethod
    def resolve_legacy_narrative_mode(value: object) -> SimulationMode:
        if isinstance(value, SimulationMode):
            return value

        if isinstance(value, str):
            normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
            alias_hit = _ALIASES.get(normalized)
            if alias_hit is not None:
                return alias_hit
            try:
                return SimulationMode(normalized)
            except ValueError:
                return SimulationMode.METHODICAL_CONSTRUCTION

        return SimulationMode.METHODICAL_CONSTRUCTION

    # --- Camera/frame rate ---

    @staticmethod
    def plan_smooth_camera_move(
        source: ViewportEntity,
        target: WorldEntity,
        camera_type: CameraType = CameraType.FREE,
        duration: float = 2.0,
    ) -> CameraAction:
        target_id = str(getattr(target, "id", "world_zero"))

        return CameraAction(
            target_id=target_id,
            action_type=f"move_{camera_type.name.lower()}",
            duration=duration,
            easing=EasingFunction.EASE_IN_OUT,
            metadata={
                "source_viewport": str(getattr(source, "id", "default")),
                "camera_depth": "calculated_z",
            },
        )

    @staticmethod
    def calculate_viewport_bounds(world: WorldEntity) -> ViewportEntity:
        return ViewportEntity(
            id="auto_viewport",
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
        )

    @staticmethod
    def resolve_frame_rate(fps: int) -> FrameRate:
        return FrameRate(fps=max(1, fps))

    @staticmethod
    def resolve_preset(preset: str) -> FrameRate:
        presets = {
            "film": 24,
            "pal": 25,
            "ntsc": 30,
            "smooth": 60,
        }
        fps_val = presets.get(preset.strip().lower(), 30)
        return FrameRate(fps=fps_val)

    @staticmethod
    def calculate_to_seconds(frame_count: int, rate: FrameRate) -> float:
        return rate.duration_for_frames(frame_count)

    @staticmethod
    def calculate_to_frames(duration: float, rate: FrameRate) -> int:
        return rate.frames_for_duration(duration)

    # --- Narrative ---

    @staticmethod
    def _determine_perspective(
        layers: List[LayerEntity],
        classifications: Dict[str, ClassificationResult],
    ) -> NarrativePerspective:
        layer_count = len(layers)
        unique_types = set()

        for layer_id, result in classifications.items():
            unique_types.add(result.reveal_style)

        type_diversity = len(unique_types)

        if layer_count > 20 and type_diversity > 3:
            return NarrativePerspective.TECHNICAL
        elif layer_count <= 5:
            return NarrativePerspective.BUSINESS
        else:
            return NarrativePerspective.CREATIVE

    @staticmethod
    def _calculate_chapters(
        layers: List[LayerEntity],
        classifications: Dict[str, ClassificationResult],
    ) -> List[Dict]:
        chapters = []
        current_chapter_layers = []
        current_content_type = None

        for layer in layers:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            classification = classifications.get(layer_id)

            if classification is None:
                current_chapter_layers.append(layer)
                continue

            content_type = getattr(classification, "category", None)

            if content_type != current_content_type and current_chapter_layers:
                chapters.append(
                    {
                        "layers": current_chapter_layers,
                        "content_type": current_content_type,
                    }
                )
                current_chapter_layers = []

            current_content_type = content_type
            current_chapter_layers.append(layer)

        if current_chapter_layers:
            chapters.append(
                {
                    "layers": current_chapter_layers,
                    "content_type": current_content_type,
                }
            )

        if not chapters:
            chapters.append({"layers": layers, "content_type": None})

        return chapters

    @staticmethod
    def _estimate_raw_duration(
        layers: List[LayerEntity],
        classifications: Dict[str, ClassificationResult],
    ) -> float:
        total = 0.0

        for layer in layers:
            layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
            classification = classifications.get(layer_id)

            if classification is None:
                total += DEFAULT_ACTION_DURATION
                continue

            reveal = classification.reveal_style
            if hasattr(reveal, "value") and reveal.value == "none":
                total += HOLD_DURATION
            else:
                total += DEFAULT_ACTION_DURATION

        return max(total, 1.0)

    @staticmethod
    def _generate_tags(
        layers: List[LayerEntity],
        classifications: Dict[str, ClassificationResult],
        mode: SimulationMode,
    ) -> List[str]:
        tags = [f"mode:{mode.value}"]

        layer_count = len(layers)
        if layer_count > 30:
            tags.append("complexity:high")
        elif layer_count > 10:
            tags.append("complexity:medium")
        else:
            tags.append("complexity:low")

        if getattr(mode, "allows_reordering", False):
            tags.append("reordering:enabled")

        has_background = False
        has_brush = False
        for result in classifications.values():
            reveal_name = getattr(result.reveal_style, "name", str(result.reveal_style))
            if reveal_name == "NONE":
                has_background = True
            elif reveal_name == "BRUSH":
                has_brush = True

        if has_background:
            tags.append("content:has_background")
        if has_brush:
            tags.append("content:has_brush_layers")

        return tags

    @staticmethod
    def _describe_narrative(
        layers: List[LayerEntity],
        classifications: Dict[str, ClassificationResult],
        mode: SimulationMode,
        perspective: NarrativePerspective,
    ) -> str:
        parts = [
            f"A {mode.describe().lower().rstrip('.')} narrative",
            f"from a {perspective.describe().lower().rstrip('.')} perspective",
            f"covering {len(layers)} design layers",
        ]

        if getattr(perspective, "features_tool_overlays", False):
            parts.append("with tool overlay annotations")

        if getattr(perspective, "features_code_hints", False):
            parts.append("and technical code hints")

        return ", ".join(parts) + "."

    @staticmethod
    def create_narrative(
        layers: List[LayerEntity],
        classifications: Dict[str, ClassificationResult],
        simulation_mode: SimulationMode | str = SimulationMode.METHODICAL_CONSTRUCTION,
        config: Optional[ScriptDirectorConfig] = None,
    ) -> DesignNarrative:
        resolved_mode = NarrativePipeline.resolve_legacy_narrative_mode(simulation_mode)

        perspective = NarrativePipeline._determine_perspective(layers, classifications)
        chapters = NarrativePipeline._calculate_chapters(layers, classifications)
        chapter_count = len(chapters)

        pacing_bias = getattr(resolved_mode, "get_pacing_bias", lambda: 1.0)()
        raw_duration = NarrativePipeline._estimate_raw_duration(layers, classifications)
        adjusted_duration = raw_duration / pacing_bias

        total_duration = INTRO_DURATION + adjusted_duration + OUTRO_DURATION

        tags = NarrativePipeline._generate_tags(layers, classifications, resolved_mode)
        narrative_description = NarrativePipeline._describe_narrative(
            layers, classifications, resolved_mode, perspective
        )

        narrative = DesignNarrative(
            title=f"Timelapse: {len(layers)} Layers ({resolved_mode.value})",
            perspective=perspective,
            simulation_mode=resolved_mode,
            chapter_count=chapter_count,
            total_duration_seconds=total_duration,
            tags=tags,
            description=narrative_description,
            author="ScriptingDirector",
        )

        return narrative

    # --- Planner ---

    @staticmethod
    def plan_narrative_from_layers(
        layers: List[LayerEntity],
        fps: int = 24,
        project_key: str = "PSDTL",
    ) -> SequencePlanValue:
        import re

        if not re.match(PROJECT_KEY_PATTERN, project_key):
            project_key = "PSDTL"

        total_frames = 0
        segments: List[RenderSegment] = []

        perspective = (
            NarrativePerspective.TECHNICAL
            if "DEV" in project_key
            else NarrativePerspective.CREATIVE
        )

        temperament = AlgorithmicTemperament(style=TemperamentStyle.METHODICAL)

        for i, layer in enumerate(layers):
            width = max(1, int(getattr(layer, "width", 100) or 100))
            height = max(1, int(getattr(layer, "height", 100) or 100))

            complexity = min(1.0, (width * height) / (VIDEO_WIDTH * VIDEO_HEIGHT))
            duration = max(int(fps * 0.5), int(fps * complexity * 4))

            segments.append(
                RenderSegment(
                    segment_id=f"seg_{getattr(layer, 'id', i)}",
                    start_frame=0,
                    end_frame=max(1, duration),
                    active_layers=[str(getattr(layer, "id", i))],
                    complexity_score=1.0,
                )
            )
            total_frames += duration

        timeline = TimelineEntity(
            timeline_id=f"tl_narrative_{project_key}",
            duration=Duration(seconds=float(total_frames) / float(fps)),
            frame_rate=FrameRate(fps=float(fps)),
        )

        last_width = VIDEO_WIDTH
        last_height = VIDEO_HEIGHT
        for layer in layers:
            last_width = max(1, int(getattr(layer, "width", 100) or 100))
            last_height = max(1, int(getattr(layer, "height", 100) or 100))

        camera_plan = type(
            "CameraPlan",
            (),
            {
                "keyframes": [
                    {
                        "position": WorldCoordinate(x=last_width / 2, y=last_height / 2),
                        "zoom": 1.0,
                        "time": 0.0,
                    },
                    {
                        "position": WorldCoordinate(x=last_width / 2, y=last_height / 2),
                        "zoom": 1.0,
                        "time": max(0.1, float(total_frames) / fps - 0.1),
                    },
                ],
                "transition_type": "smooth",
            },
        )()

        return type(
            "NarrativePlanResult",
            (),
            {
                "timeline": timeline,
                "render_segments": segments,
                "validation_rules": [],
                "camera_plan": camera_plan,
                "temperament": temperament,
                "perspective": perspective,
            },
        )()

    def resolve(self, classified_layers: LayerCollectionVO) -> DesignNarrative:
        return DesignNarrative()
