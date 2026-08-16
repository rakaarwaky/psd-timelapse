"""
Purpose: Scripting pipeline manager — coordinates: parse_psd → validate_psd → classify_layers → generate_timeline → generate_manifest.
"""

from typing import Callable, List, Optional

from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.contract_psd_reader_protocol import PsdInputPort
from modules.shared.src.scripting.contract_psd_validator_protocol import PsdValidatorProtocol
from modules.shared.src.scripting.contract_layer_pipeline_protocol import LayerPipelineProtocol
from modules.shared.src.scripting.contract_timeline_pipeline_protocol import TimelinePipelineProtocol
from modules.shared.src.scripting.contract_manifest_writer_protocol import ManifestWriterPort
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import ClassificationResult
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineEntity, TimelineAction
from modules.shared.src.common.taxonomy_common_vo import FrameRate
from modules.shared.src.scripting.taxonomy_scripting_constant import OPPOSITE as _OPPOSITE


class ScriptingOrchestrator(ScriptingAggregate):
    """Pipeline manager for the scripting division.

    Responsibilities:
    - Read PSD file from user input
    - Validate PSD structure
    - Classify layers for animation
    - Generate timeline
    - Write scripting manifest for next division (animator)

    The agent does NOT compute. It delegates to:
    - PsdInputPort (infrastructure: read PSD)
    - PsdValidatorProtocol (capabilities: validate)
    - LayerPipelineProtocol (capabilities: classify)
    - TimelinePipelineProtocol (capabilities: timeline)
    - ManifestWriterPort (infrastructure: write manifest)
    """

    def __init__(
        self,
        psd_port: Optional[PsdInputPort] = None,
        validator: Optional[PsdValidatorProtocol] = None,
        layer_pipeline: Optional[LayerPipelineProtocol] = None,
        timeline: Optional[TimelinePipelineProtocol] = None,
        manifest_writer: Optional[ManifestWriterPort] = None,
    ) -> None:
        self._psd_port: Optional[PsdInputPort] = None
        self._validator: Optional[PsdValidatorProtocol] = None
        self._layer_pipeline: Optional[LayerPipelineProtocol] = None
        self._timeline: Optional[TimelinePipelineProtocol] = None
        self._manifest_writer: Optional[ManifestWriterPort] = None
        self._psd_input_port: Optional[PsdInputPort] = None
        self._create_timeline_fn: Optional[Callable[..., TimelineEntity]] = None
        self._classify_fn: Optional[Callable[[VisualLayer], ClassificationResult]] = None
        if any((psd_port, validator, layer_pipeline, timeline, manifest_writer)):
            self.wire(
                psd_port=psd_port,
                validator=validator,
                layer_pipeline=layer_pipeline,
                timeline=timeline,
                manifest_writer=manifest_writer,
            )

    def wire(
        self,
        psd_port: Optional[PsdInputPort] = None,
        validator: Optional[PsdValidatorProtocol] = None,
        layer_pipeline: Optional[LayerPipelineProtocol] = None,
        timeline: Optional[TimelinePipelineProtocol] = None,
        manifest_writer: Optional[ManifestWriterPort] = None,
        classify_fn: Optional[Callable[[VisualLayer], ClassificationResult]] = None,
    ) -> None:
        """Inject protocol dependencies via DI.

        ``classify_fn`` is retained as a small compatibility hook for legacy
        callers while the production path uses ``layer_pipeline``.
        """
        self._psd_port = psd_port
        self._validator = validator
        self._layer_pipeline = layer_pipeline
        self._timeline = timeline
        self._manifest_writer = manifest_writer
        self._psd_input_port = psd_port
        self._create_timeline_fn = timeline.build if timeline is not None else None
        if classify_fn is not None:
            self._classify_fn = classify_fn
        elif layer_pipeline is not None:
            self._classify_fn = lambda layer: self._classify_single(
                layer_pipeline, layer
            )
        else:
            self._classify_fn = None

    @staticmethod
    def _classify_single(
        layer_pipeline: LayerPipelineProtocol | None,
        layer: VisualLayer,
    ) -> ClassificationResult:
        if layer_pipeline is None:
            raise RuntimeError("Layer pipeline is not wired")
        result = layer_pipeline.classify_layer(layer)
        if not isinstance(result, ClassificationResult):
            raise TypeError("Layer pipeline returned a batch result for one layer")
        return result

    def parse_psd(
        self, file_path: PsdFilePathVO, options: Optional[TimelineConfigVO] = None
    ) -> List[VisualLayer]:
        """Step 1: Load PSD and return visual layers.

        Delegates to: PsdInputPort.load_psd_for_input
        """
        if self._psd_port is None:
            raise RuntimeError("ScriptingAgent not wired: psd_port is None")
        return list(self._psd_port.load_psd_for_input(file_path))

    def validate_psd(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Step 2: Validate PSD structure and return info.

        Delegates to: PsdInputPort.get_psd_info
        """
        if self._psd_port is None:
            raise RuntimeError("ScriptingAgent not wired: psd_port is None")
        return self._psd_port.get_psd_info(file_path)

    @staticmethod
    def _random_source(motion: str) -> str:
        """Select a legacy random source direction for compatibility callers."""
        import secrets

        from modules.shared.src.scripting.taxonomy_scripting_constant import AXIS_POOL

        return secrets.choice(AXIS_POOL.get(motion, ("top", "bottom")))

    @staticmethod
    def _source_direction_for_layer(
        layer: VisualLayer, axis: str, previous: str | None
    ) -> str:
        """Choose a stable reveal direction from layer semantics.

        PSD layer names such as ``design center``, ``design right``, and
        ``design left`` carry spatial intent. Using that intent removes
        frame-to-frame render nondeterminism while preserving alternation for
        unnamed layers.
        """
        raw_name = getattr(layer, "name", "")
        name = str(getattr(raw_name, "value", raw_name)).lower()
        if axis == "horizontal":
            if "right" in name:
                return "right"
            if "left" in name:
                return "left"
            return _OPPOSITE.get(previous, "left") if previous else "left"
        if axis == "vertical":
            if "bottom" in name or "center" in name:
                return "bottom"
            if "top" in name:
                return "top"
            return _OPPOSITE.get(previous, "top") if previous else "top"
        if previous:
            return _OPPOSITE.get(previous, "bottom-left")
        return "bottom-left"

    def classify_layers(
        self, layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        """Step 3: Classify PSD layers for animation potential.

        Delegates to: LayerPipelineProtocol.classify_layer (per layer)
        """
        if self._layer_pipeline is None and self._classify_fn is None:
            raise RuntimeError("ScriptingAgent not wired: layer_pipeline is None")
        classify_fn = self._classify_fn
        if classify_fn is None:
            raise RuntimeError("ScriptingAgent not wired: layer_pipeline is None")

        ordered_layers = (
            layers
            if self._layer_pipeline is not None
            else sorted(layers, key=lambda layer: layer.z_layer.value)
        )
        last_source: dict[str, str] = {}
        results: List[LayerClassificationVO] = []
        for layer in ordered_layers:
            classification = classify_fn(layer)
            is_background = getattr(layer.z_layer, "name", "") == "BOTTOM"
            if is_background:
                motion = ""
                source_direction = ""
            else:
                motion = getattr(classification, "motion", "") or "vertical"
                axis = motion if motion in ("horizontal", "vertical", "diagonal") else "vertical"
                previous = last_source.get(axis)
                source_direction = self._source_direction_for_layer(
                    layer, axis, previous
                )
                last_source[axis] = source_direction
            results.append(
                LayerClassificationVO(
                    category=classification.category,
                    reveal_style=classification.reveal_style,
                    reason=classification.reason,
                    motion=motion,
                    source_direction=source_direction,
                )
            )
        return results

    @staticmethod
    def _canonical_layer_id(layer: VisualLayer) -> str:
        raw_id = getattr(layer, "id", "unknown")
        return str(getattr(raw_id, "value", raw_id))

    @staticmethod
    def _canonical_layer_name(layer: VisualLayer) -> str:
        raw_name = getattr(layer, "name", "unknown")
        return str(getattr(raw_name, "value", raw_name))

    def generate_timeline(
        self, layers: List[VisualLayer], config: Optional[TimelineConfigVO] = None
    ) -> TimelineEntity:
        """Step 4: Generate a timeline from classified layers.

        Delegates to: TimelinePipelineProtocol.sort_layers_by_z_index
        """
        if self._timeline is None:
            raise RuntimeError("ScriptingAgent not wired: timeline is None")
        sorted_layers = [
            layer
            for layer in self._timeline.sort_layers_by_z_index(layers)
            if isinstance(layer, VisualLayer)
        ]
        classifications = self.classify_layers(sorted_layers)
        actions: list[TimelineAction] = []
        current_time = 0.0
        for layer, classification in zip(sorted_layers, classifications):
            duration = (
                self._timeline.get_duration_for_action(classification.reveal_style).seconds
                if self._timeline is not None
                else 1.0
            )
            if classification.reveal_style.value == "none":
                duration = 0.0
            actions.append(
                TimelineAction(
                    layer_id=self._canonical_layer_id(layer),
                    start_time=current_time,
                    duration=duration,
                    reveal_style=classification.reveal_style,
                    motion=classification.motion,
                    source_direction=classification.source_direction,
                )
            )
            current_time += duration
        return TimelineEntity(
            frame_rate=config.fps if config is not None else 30.0,
            duration=current_time,
            actions=actions,
        )

    def generate_manifest(
        self,
        timeline: TimelineEntity,
        output_path: Optional[ManifestPathVO] = None,
        psd_path: Optional[PsdFilePathVO] = None,
        layer_names: Optional[dict[str, str]] = None,
    ) -> ManifestPathVO:
        """Step 5: Save scripting manifest to disk.

        Delegates to: ManifestWriterPort.generate_manifest + save_manifest
        """
        if self._manifest_writer is None:
            raise RuntimeError("ScriptingAgent not wired: manifest_writer is None")
        if self._layer_pipeline is None:
            raise RuntimeError("ScriptingAgent not wired: layer_pipeline is None")
        resolved_psd_path = psd_path.value if psd_path is not None else None
        manifest = self._manifest_writer.generate_manifest(
            timeline,
            fps=FrameRate(fps=timeline.frame_rate),
            layer_names=layer_names,
            psd_path=resolved_psd_path,
        )
        path = self._manifest_writer.save_manifest(
            manifest,
            output_path or "manifest.json",
            psd_path=resolved_psd_path,
        )
        return ManifestPathVO(value=path.value)

    def orchestrate(
        self,
        file_path: PsdFilePathVO,
        options: Optional[TimelineConfigVO] = None,
        output_path: Optional[ManifestPathVO] = None,
    ) -> ManifestPathVO:
        """Run the full scripting pipeline.

        Pipeline:
        1. parse_psd        — read PSD file
        2. validate_psd     — check integrity
        3. classify_layers  — classify for animation
        4. generate_timeline — create timeline
        5. generate_manifest — save for next division
        """
        layers = self.parse_psd(file_path, options)
        self.validate_psd(file_path)
        self.classify_layers(layers)
        timeline = self.generate_timeline(layers, options)
        layer_names = {
            self._canonical_layer_id(layer): self._canonical_layer_name(layer)
            for layer in layers
        }
        return self.generate_manifest(
            timeline,
            output_path=output_path,
            psd_path=file_path,
            layer_names=layer_names,
        )


ScriptingAgent = ScriptingOrchestrator
