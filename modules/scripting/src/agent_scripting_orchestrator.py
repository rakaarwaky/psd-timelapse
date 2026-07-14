"""Scripting agent orchestrator — implements ScriptingAggregate."""

from typing import Callable, List, Optional

from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    TimelineConfigVO,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline
from modules.shared.src.common.taxonomy_base_vo import ZLayer


class ScriptingAgent(ScriptingAggregate):
    """Orchestrator for scripting workflows."""

    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None
        self._classify_fn: Optional[Callable[..., object]] = None
        self._calculate_duration_fn: Optional[Callable[..., object]] = None
        self._create_timeline_fn: Optional[Callable[..., object]] = None
        self._save_manifest_fn: Optional[Callable[..., object]] = None
        self._validate_psd_layers_fn: Optional[Callable[..., object]] = None
        self._validate_psd_integrity_fn: Optional[Callable[..., object]] = None
        self._verify_plan_integrity_fn: Optional[Callable[..., object]] = None
        self._resolve_source_direction_fn: Optional[Callable[..., object]] = None
        self._adjust_motion_for_reveal_fn: Optional[Callable[..., object]] = None
        self._layer_names: dict[str, str] = {}
        self._psd_path: Optional[PsdFilePathVO] = None

    def wire(
        self,
        psd_input_port: Optional[PsdInputPort] = None,
        classify_fn: Optional[Callable[..., object]] = None,
        calculate_duration_fn: Optional[Callable[..., object]] = None,
        create_timeline_fn: Optional[Callable[..., object]] = None,
        save_manifest_fn: Optional[Callable[..., object]] = None,
        validate_psd_layers_fn: Optional[Callable[..., object]] = None,
        validate_psd_integrity_fn: Optional[Callable[..., object]] = None,
        verify_plan_integrity_fn: Optional[Callable[..., object]] = None,
        resolve_source_direction_fn: Optional[Callable[..., object]] = None,
        adjust_motion_for_reveal_fn: Optional[Callable[..., object]] = None,
        **kwargs,
    ) -> None:
        self._psd_input_port = psd_input_port
        self._classify_fn = classify_fn
        self._calculate_duration_fn = calculate_duration_fn
        self._create_timeline_fn = create_timeline_fn
        self._save_manifest_fn = save_manifest_fn
        self._validate_psd_layers_fn = validate_psd_layers_fn
        self._validate_psd_integrity_fn = validate_psd_integrity_fn
        self._verify_plan_integrity_fn = verify_plan_integrity_fn
        self._resolve_source_direction_fn = resolve_source_direction_fn
        self._adjust_motion_for_reveal_fn = adjust_motion_for_reveal_fn

    def parse_psd(
        self,
        _file_path: PsdFilePathVO,
        _options: Optional[TimelineConfigVO] = None,
    ) -> List[VisualLayer]:
        """Step 1: Load PSD and return visual layers."""
        self._psd_path = _file_path
        layers: List[object] = []
        if self._psd_input_port is not None:
            try:
                layers = list(self._psd_input_port.load_psd_for_input(_file_path))
            except Exception:
                layers = []
        visual_layers = [layer for layer in layers if isinstance(layer, VisualLayer)]
        return visual_layers

    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Step 2: Validate PSD integrity."""
        if self._psd_input_port is not None:
            try:
                return self._psd_input_port.get_psd_info(_file_path)
            except Exception:
                return PsdInfoVO()
        return PsdInfoVO()

    def validate_psd_layers(self, _layers: List[VisualLayer]) -> List[VisualLayer]:
        """Step 2b: Validate PSD layers."""
        if self._validate_psd_layers_fn is not None:
            return self._validate_psd_layers_fn(_layers)
        return _layers

    def classify_layers(
        self, _layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        """Step 3: Classify layers by geometry.

        Uses injected capability functions for alternation logic.
        """
        results: List[LayerClassificationVO] = []
        ordered = sorted(_layers, key=lambda lyr: lyr.z_layer.value)
        last_source: dict = {}

        for layer in ordered:
            if self._classify_fn is None:
                break
            classification = self._classify_fn(layer)
            if getattr(layer, "z_layer", None) == ZLayer.BOTTOM:
                results.append(
                    LayerClassificationVO(
                        category=classification.category,
                        reveal_style=classification.reveal_style,
                        reason=classification.reason,
                        motion="",
                        source_direction="",
                    )
                )
                continue

            motion = getattr(classification, "motion", "") or "vertical"
            if self._resolve_source_direction_fn:
                motion, source = self._resolve_source_direction_fn(motion, last_source)
            else:
                source = "top"
            if self._adjust_motion_for_reveal_fn:
                motion = self._adjust_motion_for_reveal_fn(
                    classification.reveal_style, source, motion
                )

            results.append(
                LayerClassificationVO(
                    category=classification.category,
                    reveal_style=classification.reveal_style,
                    reason=classification.reason,
                    motion=motion,
                    source_direction=source,
                )
            )
        return results

    def generate_timeline(
        self,
        _layers: List[VisualLayer],
        _config: Optional[TimelineConfigVO] = None,
    ) -> Timeline:
        """Step 4: Generate timeline from layers."""
        self._layer_names = {
            (lyr.id.value if hasattr(lyr.id, "value") else str(lyr.id)): (
                lyr.name.value if hasattr(lyr.name, "value") else str(lyr.name)
            )
            for lyr in _layers
        }
        if self._create_timeline_fn is not None:
            return self._create_timeline_fn(list(_layers), config=_config)
        return Timeline()

    def generate_manifest(
        self, _timeline: Timeline, _output_path: Optional[ManifestPathVO] = None
    ) -> ManifestPathVO:
        """Step 5: Save manifest to file."""
        path = _output_path.value if _output_path is not None else None
        if self._save_manifest_fn is not None:
            psd_path_str = self._psd_path.value if self._psd_path else None
            written = self._save_manifest_fn(_timeline, path, self._layer_names, psd_path=psd_path_str)
            return ManifestPathVO(value=written)
        return ManifestPathVO(value="")
