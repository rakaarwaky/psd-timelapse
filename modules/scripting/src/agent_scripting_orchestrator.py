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
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_FPS,
    DEFAULT_PROJECT_KEY,
)


class ScriptingAgent(ScriptingAggregate):
    """Orchestrator for scripting workflows."""

    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None
        self._classify_fn: Optional[Callable[..., object]] = None
        self._plan_narrative_fn: Optional[Callable[..., object]] = None
        self._create_timeline_fn: Optional[Callable[..., object]] = None
        self._save_manifest_fn: Optional[Callable[..., object]] = None

    def wire(
        self,
        psd_input_port: Optional[PsdInputPort] = None,
        classify_fn: Optional[Callable[..., object]] = None,
        plan_narrative_fn: Optional[Callable[..., object]] = None,
        create_timeline_fn: Optional[Callable[..., object]] = None,
        save_manifest_fn: Optional[Callable[..., object]] = None,
        **kwargs,
    ) -> None:
        self._psd_input_port = psd_input_port
        self._classify_fn = classify_fn
        self._plan_narrative_fn = plan_narrative_fn
        self._create_timeline_fn = create_timeline_fn
        self._save_manifest_fn = save_manifest_fn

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
        if self._plan_narrative_fn is not None:
            self._plan_narrative_fn(layers, fps=int(DEFAULT_FPS), project_key=DEFAULT_PROJECT_KEY)
        if self._create_timeline_fn is not None:
            self._create_timeline_fn(layers)
        return [layer for layer in layers if isinstance(layer, VisualLayer)]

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
    ) -> object:
        if self._plan_narrative_fn is not None:
            return self._plan_narrative_fn(
                list(_layers), fps=int(DEFAULT_FPS), project_key=_project_key.value
            )
        return None

    def generate_timeline(
        self,
        _layers: List[VisualLayer],
        _config: Optional[TimelineConfigVO] = None,
    ) -> Timeline:
        if self._create_timeline_fn is not None:
            return self._create_timeline_fn(list(_layers), config=_config)
        return Timeline()

    def generate_manifest(
        self, _timeline: Timeline, _output_path: ManifestPathVO
    ) -> ManifestPathVO:
        if self._save_manifest_fn is not None:
            written = self._save_manifest_fn(_timeline, _output_path.value)
            return ManifestPathVO(value=written)
        return ManifestPathVO(value="")

    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        if self._psd_input_port is not None:
            try:
                return self._psd_input_port.get_psd_info(_file_path)
            except Exception:
                return PsdInfoVO()
        return PsdInfoVO()
