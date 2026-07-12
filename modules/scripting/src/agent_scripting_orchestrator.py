"""Scripting agent orchestrator — implements ScriptingAggregate."""

from typing import Callable, List, Optional

from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    ProjectKeyVO,
    TimelineConfigVO,
    RevealStyleVO,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_PROJECT_KEY,
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    DesignNarrative,
    NarrativePerspective,
    FidelitySimulationMode,
    SimulationMode,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
    AlgorithmicTemperament,
    TemperamentStyle,
)


class ScriptingAgent(ScriptingAggregate):
    """Orchestrator for scripting workflows."""

    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None
        self._classify_fn: Optional[Callable[..., object]] = None
        self._create_timeline_fn: Optional[Callable[..., object]] = None
        self._save_manifest_fn: Optional[Callable[..., object]] = None
        self._validate_psd_layers_fn: Optional[Callable[..., object]] = None
        self._validate_psd_integrity_fn: Optional[Callable[..., object]] = None
        self._verify_plan_integrity_fn: Optional[Callable[..., object]] = None

    def wire(
        self,
        psd_input_port: Optional[PsdInputPort] = None,
        classify_fn: Optional[Callable[..., object]] = None,
        create_timeline_fn: Optional[Callable[..., object]] = None,
        save_manifest_fn: Optional[Callable[..., object]] = None,
        validate_psd_layers_fn: Optional[Callable[..., object]] = None,
        validate_psd_integrity_fn: Optional[Callable[..., object]] = None,
        verify_plan_integrity_fn: Optional[Callable[..., object]] = None,
        **kwargs,
    ) -> None:
        self._psd_input_port = psd_input_port
        self._classify_fn = classify_fn
        self._create_timeline_fn = create_timeline_fn
        self._save_manifest_fn = save_manifest_fn
        self._validate_psd_layers_fn = validate_psd_layers_fn
        self._validate_psd_integrity_fn = validate_psd_integrity_fn
        self._verify_plan_integrity_fn = verify_plan_integrity_fn

    def parse_psd(
        self,
        _file_path: PsdFilePathVO,
        _options: Optional[TimelineConfigVO] = None,
    ) -> List[VisualLayer]:
        layers: List[object] = []
        if self._psd_input_port is not None:
            try:
                layers = list(self._psd_input_port.load_psd(_file_path))
            except Exception:
                layers = []
        if self._create_timeline_fn is not None:
            self._create_timeline_fn(layers)
        visual_layers = [layer for layer in layers if isinstance(layer, VisualLayer)]
        if self._validate_psd_layers_fn is not None:
            return self._validate_psd_layers_fn(visual_layers)
        return visual_layers

    def classify_layers(
        self, _layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        results: List[LayerClassificationVO] = []
        for layer in _layers:
            if self._classify_fn is not None:
                classification = self._classify_fn(layer)
                results.append(
                    LayerClassificationVO(
                        category=classification.category,
                        reveal_style=classification.reveal_style,
                        reason=classification.reason,
                        direction=classification.direction,
                    )
                )
        return results

    def plan_narrative(
        self, _layers: List[VisualLayer], _project_key: ProjectKeyVO = ProjectKeyVO(value=DEFAULT_PROJECT_KEY)
    ) -> DesignNarrative:
        if not _layers:
            return DesignNarrative(
                title=f"Empty Project - {_project_key.value}",
                layer_count=0,
                total_duration=0.0,
                total_duration_seconds=0.0,
                arc="BUILDUP",
                temperament_style="methodical",
                perspective=NarrativePerspective.WIDE,
                mode=FidelitySimulationMode.BALANCED,
                simulation_mode=SimulationMode.METHODICAL_CONSTRUCTION,
                acts=[],
                focus_points=[],
                beats=[],
                tags=["empty"],
            )

        classifications = []
        if self._classify_fn is not None:
            for layer in _layers:
                try:
                    classification = self._classify_fn(layer)
                    classifications.append(classification)
                except Exception:
                    classifications.append(None)

        total_complexity = 0.0
        visible_layers = []
        for idx, layer in enumerate(_layers):
            if not layer.is_visible:
                continue
            visible_layers.append(layer)
            width = layer.bounds.width
            height = layer.bounds.height
            canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
            layer_area = width * height
            complexity = min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0
            total_complexity += complexity

        avg_complexity = total_complexity / max(len(visible_layers), 1)

        arc = self._detect_narrative_arc(visible_layers, classifications)
        temperament_style = self._determine_temperament(avg_complexity)
        temperament = AlgorithmicTemperament.defaults().get(
            temperament_style,
            AlgorithmicTemperament(style=TemperamentStyle.METHODICAL),
        )

        focus_points = self._identify_focus_points(visible_layers)
        beats = self._calculate_emotional_beats(visible_layers, arc)
        acts = self._build_acts(visible_layers, arc)

        total_duration = self._estimate_total_duration(visible_layers, temperament)

        perspective = NarrativePerspective.WIDE
        if len(visible_layers) <= 3:
            perspective = NarrativePerspective.CLOSEUP
        elif avg_complexity > 0.5:
            perspective = NarrativePerspective.DETAIL

        tags = []
        if avg_complexity > 0.6:
            tags.append("complexity:high")
        elif avg_complexity < 0.2:
            tags.append("complexity:low")
        if arc == "CLIMAX":
            tags.append("arc:climax")

        return DesignNarrative(
            title=f"Project {_project_key.value}",
            temperament_style=temperament_style.value,
            acts=acts,
            total_duration=total_duration,
            layer_count=len(_layers),
            perspective=perspective,
            mode=FidelitySimulationMode.BALANCED,
            arc=arc,
            temperament=temperament,
            focus_points=focus_points,
            beats=beats,
            simulation_mode=SimulationMode.METHODICAL_CONSTRUCTION,
            chapter_count=len(acts),
            total_duration_seconds=total_duration,
            tags=tags,
            description=f"Narrative for {_project_key.value} with {len(_layers)} layers",
        )

    def _detect_narrative_arc(
        self,
        layers: List[VisualLayer],
        classifications: List[Optional[object]],
    ) -> str:
        if len(layers) <= 3:
            return "RESOLUTION"

        complexity_trend = []
        canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
        for layer in layers:
            layer_area = layer.bounds.width * layer.bounds.height
            complexity = min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0
            complexity_trend.append(complexity)

        if len(complexity_trend) >= 3:
            first_third = complexity_trend[: len(complexity_trend) // 3]
            last_third = complexity_trend[len(complexity_trend) * 2 // 3 :]
            avg_first = sum(first_third) / max(len(first_third), 1)
            avg_last = sum(last_third) / max(len(last_third), 1)

            if avg_last > avg_first * 1.3:
                return "BUILDUP"
            elif avg_first > avg_last * 1.3:
                return "RESOLUTION"

        return "CLIMAX"

    def _determine_temperament(self, avg_complexity: float) -> TemperamentStyle:
        if avg_complexity > 0.7:
            return TemperamentStyle.CONFIDENT
        elif avg_complexity > 0.4:
            return TemperamentStyle.METHODICAL
        elif avg_complexity > 0.2:
            return TemperamentStyle.PRECISE
        else:
            return TemperamentStyle.HESITANT

    def _identify_focus_points(self, layers: List[VisualLayer]) -> List[str]:
        focus_points = []
        canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT

        scored_layers = []
        for layer in layers:
            layer_area = layer.bounds.width * layer.bounds.height
            complexity = min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0
            scored_layers.append((layer, complexity))

        scored_layers.sort(key=lambda x: x[1], reverse=True)

        for layer, complexity in scored_layers[:3]:
            if complexity > 0.1:
                focus_points.append(f"layer_{layer.id}")

        return focus_points

    def _calculate_emotional_beats(
        self, layers: List[VisualLayer], arc: str
    ) -> List[str]:
        beats = []
        layer_count = len(layers)

        if arc == "BUILDUP":
            beats.append("intro:establishing")
            if layer_count > 5:
                beats.append("mid:rising_action")
            beats.append("climax:peak")
            beats.append("outro:resolution")
        elif arc == "CLIMAX":
            beats.append("intro:immediate_action")
            beats.append("peak:sustained_intensity")
            beats.append("outro:falling_action")
        else:
            beats.append("intro:gentle_start")
            beats.append("mid:steady_progression")
            beats.append("outro:calm_ending")

        return beats

    def _build_acts(
        self, layers: List[VisualLayer], arc: str
    ) -> List[dict]:
        acts = []
        layer_count = len(layers)

        if layer_count == 0:
            return acts

        if arc == "BUILDUP":
            acts.append({"name": "Opening", "layers": str(max(1, layer_count // 3))})
            acts.append({"name": "Development", "layers": str(max(1, layer_count // 3))})
            acts.append(
                {"name": "Climax", "layers": str(max(1, layer_count - 2 * (layer_count // 3)))}
            )
        elif arc == "CLIMAX":
            acts.append(
                {
                    "name": "Main Sequence",
                    "layers": str(layer_count),
                    "intensity": "high",
                }
            )
        else:
            acts.append({"name": "Beginning", "layers": str(max(1, layer_count // 2))})
            acts.append(
                {
                    "name": "Conclusion",
                    "layers": str(max(1, layer_count - layer_count // 2)),
                }
            )

        return acts

    def _estimate_total_duration(
        self, layers: List[VisualLayer], temperament: AlgorithmicTemperament
    ) -> float:
        if not layers:
            return 0.0

        total = 0.0
        for layer in layers:
            if not layer.is_visible:
                continue
            canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
            layer_area = layer.bounds.width * layer.bounds.height
            complexity = min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0

            base_duration = BRUSH_DURATION + (DRAG_DURATION - BRUSH_DURATION) * complexity
            layer_duration = base_duration * (1.0 / temperament.speed_multiplier)
            total += layer_duration

        return total

    def generate_timeline(
        self,
        _layers: List[VisualLayer],
        _config: Optional[TimelineConfigVO] = None,
    ) -> Timeline:
        if self._create_timeline_fn is not None:
            return self._create_timeline_fn(list(_layers), config=_config)
        return Timeline()

    def generate_manifest(
        self, _timeline: Timeline, _output_path: Optional[ManifestPathVO] = None
    ) -> ManifestPathVO:
        path = _output_path.value if _output_path is not None else "manifest.json"
        if self._save_manifest_fn is not None:
            written = self._save_manifest_fn(_timeline, path)
            return ManifestPathVO(value=written)
        return ManifestPathVO(value="")

    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        if self._psd_input_port is not None:
            try:
                return self._psd_input_port.get_psd_info(_file_path)
            except Exception:
                return PsdInfoVO()
        return PsdInfoVO()
