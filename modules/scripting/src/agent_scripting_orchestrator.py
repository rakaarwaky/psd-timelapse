"""Dependency-aware agent driving the single Scripting main stream.

The agent owns only the aggregate surface (AES402 single ``execute`` entry
point). Per-stage verbs live on the injected ``ScriptingCapability`` which
implements ``IScriptingProtocol``.
"""

from collections.abc import Callable, Mapping
from typing import cast

from modules.scripting.src.contract_layer_classifier_protocol import (
    ILayerClassifierProtocol,
)
from modules.scripting.src.contract_psd_reader_protocol import IPsdInputProtocol
from modules.scripting.src.contract_scripting_aggregate import ScriptingAggregate
from modules.scripting.src.contract_scripting_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.scripting.src.contract_scripting_protocol import (
    IScriptingProtocol,
)
from modules.scripting.src.contract_timeline_calculator_protocol import (
    ITimelineCalculatorProtocol,
)
from modules.scripting.src.taxonomy_scripting_entity import TimelineEntity
from modules.scripting.src.taxonomy_scripting_error import PsdValidationError
from modules.scripting.src.taxonomy_scripting_vo import (
    ClassificationResult,
    LayerClassificationVO,
    LayerVO,
    PsdInfoVO,
    ScriptingOperationVO,
    ScriptingRequestVO,
    ScriptingResponseVO,
    TimelineConfigVO,
)
from modules.shared.src.taxonomy_common_vo import FrameRate, Rect2D
from modules.shared.src.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO

_StageProgressCallback = Callable[[str], None]


class ScriptingOrchestrator(ScriptingAggregate):
    """Coordinate the only supported PSD-to-manifest Scripting pipeline.

    AES405-11: injects 4 protocol subsystems:
    - IPsdInputProtocol (PSD read/validate seam)
    - ILayerClassifierProtocol (layer classification)
    - ITimelineCalculatorProtocol (sequential timing)
    - IManifestWriterProtocol (manifest persistence)
    """

    # ─── Block 1: Module Declaration ──────────────
    def __init__(
        self,
        capability: IScriptingProtocol,
        psd_adapter: IPsdInputProtocol,
        layer_classifier: ILayerClassifierProtocol,
        timeline_calculator: ITimelineCalculatorProtocol,
        manifest_writer: IManifestWriterProtocol,
    ) -> None:
        self._capability = capability
        self._psd_adapter = psd_adapter
        self._layer_classifier = layer_classifier
        self._timeline_calculator = timeline_calculator
        self._manifest_writer = manifest_writer

    # ─── Block 2: Module Contract ─────────────
    def execute(self, request: ScriptingRequestVO) -> ScriptingResponseVO:
        """Dispatch one requested Scripting verb and return its envelope."""
        cap = self._capability
        op = request.operation
        if op is ScriptingOperationVO.PARSE_PSD:
            layers = cap.parse_psd(
                cast(PsdFilePathVO, request.psd_path), request.config
            )
            return ScriptingResponseVO(operation=op, layers=layers)
        if op is ScriptingOperationVO.VALIDATE_PSD:
            info = cap.validate_psd(cast(PsdFilePathVO, request.psd_path))
            return ScriptingResponseVO(operation=op, psd_info=info)
        if op is ScriptingOperationVO.CLASSIFY_LAYERS:
            classifications = cap.classify_layers(cast(list[LayerVO], request.layers))
            return ScriptingResponseVO(operation=op, classifications=classifications)
        if op is ScriptingOperationVO.GENERATE_TIMELINE:
            timeline = cap.generate_timeline(
                cast(list[LayerVO], request.layers), request.config
            )
            return ScriptingResponseVO(operation=op, timeline=timeline)
        if op is ScriptingOperationVO.GENERATE_MANIFEST:
            # AES402 protocol note: the single-entry-point execute arm does not
            # accept the optional layer_blend_modes / layer_mask_paths mappings
            # (ScriptingRequestVO carries no fields for them); use orchestrate
            # or the direct generate_manifest method to thread them through.
            manifest_path = cap.generate_manifest(
                cast(TimelineEntity, request.timeline),
                cast(Mapping[str, Rect2D], request.layer_bounds),
                request.output_path,
                cast(PsdFilePathVO, request.psd_path),
            )
            return ScriptingResponseVO(operation=op, manifest_path=manifest_path)
        # ORCHESTRATE (default)
        orch_path = cap.orchestrate(
            cast(PsdFilePathVO, request.psd_path),
            request.config,
            request.output_path,
            cast(_StageProgressCallback, request.stage_progress),
        )
        return ScriptingResponseVO(operation=op, manifest_path=orch_path)

    # ─── Delegated protocol verbs ─────────────
    def parse_psd(
        self, file_path: PsdFilePathVO, options: TimelineConfigVO | None = None
    ) -> list[LayerVO]:
        """Read the ordered top-level layers from one PSD."""
        del options
        return list(self._psd_adapter.load_psd_for_input(file_path))

    def validate_psd(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate the input path and return PSD metadata before planning."""
        self._psd_adapter.validate_psd(file_path)
        info = self._psd_adapter.get_psd_info(file_path)
        if not info.has_layers:
            raise PsdValidationError(f"PSD contains no usable layers: {file_path.value}")
        return info

    def classify_layers(self, layers: list[LayerVO]) -> list[LayerClassificationVO]:
        """Classify ordered layers and attach deterministic semantic directions."""
        last_source: dict[str, str] = {}
        results: list[LayerClassificationVO] = []
        for layer in layers:
            classification = self._layer_classifier.classify_layer(layer)
            if classification.reveal_style.value == "none":
                results.append(self._empty_direction_result(classification))
                continue
            motion = classification.motion or "vertical"
            axis = motion if motion in {"horizontal", "vertical", "diagonal"} else "vertical"
            previous = last_source.get(axis)
            source_direction = (
                classification.source_direction
                or self._layer_classifier.resolve_source_direction(
                    layer, axis, previous
                )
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
    def _empty_direction_result(
        classification: ClassificationResult,
    ) -> LayerClassificationVO:
        """Build a classification result without any directional metadata."""
        return LayerClassificationVO(
            category=classification.category,
            reveal_style=classification.reveal_style,
            reason=classification.reason,
            motion="",
            source_direction="",
        )

    def generate_timeline(
        self, layers: list[LayerVO], config: TimelineConfigVO | None = None
    ) -> TimelineEntity:
        """Build one sequential timeline from ordered layers."""
        return self._capability.generate_timeline(layers, config)

    def generate_manifest(
        self,
        timeline: TimelineEntity,
        layer_bounds: Mapping[str, Rect2D],
        output_path: ManifestPathVO | None = None,
        psd_path: PsdFilePathVO | None = None,
        layer_names: Mapping[str, str] | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
        layer_blend_modes: Mapping[str, str] | None = None,
        layer_mask_paths: Mapping[str, str] | None = None,
    ) -> ManifestPathVO:
        """Serialize one timeline manifest for Animator."""
        resolved_psd_path = psd_path.value if psd_path is not None else None
        manifest = self._manifest_writer.generate_manifest(
            timeline,
            layer_bounds=layer_bounds,
            fps=FrameRate(fps=timeline.frame_rate),
            layer_names=layer_names,
            layer_visibility=layer_visibility,
            layer_blend_modes=layer_blend_modes,
            layer_mask_paths=layer_mask_paths,
            psd_path=resolved_psd_path,
        )
        return ManifestPathVO(
            value=self._manifest_writer.create_scripting_manifest(
                manifest,
                output_path,
                psd_path=resolved_psd_path,
            ).value
        )

    def orchestrate(
        self,
        file_path: PsdFilePathVO,
        options: TimelineConfigVO | None = None,
        output_path: ManifestPathVO | None = None,
        stage_progress: Callable[[str], None] | None = None,
    ) -> ManifestPathVO:
        """Run parse, validation, classification, sequencing, and manifest write."""
        return self._capability.orchestrate(
            file_path, options, output_path, stage_progress
        )

    # ─── Block 3: Module Helpers ─────────
    def __repr__(self) -> str:
        return "ScriptingOrchestrator()"


__all__ = ["ScriptingOrchestrator"]
