"""Dependency-aware agent driving the single Scripting main stream.

The agent owns only the aggregate surface (AES402 single ``execute`` entry
point). Per-stage verbs live on the injected ``ScriptingCapability`` which
implements ``IScriptingProtocol``.
"""

from collections.abc import Callable, Mapping
from typing import cast

from modules.scripting.src.capabilities_scripting_protocol import (
    ScriptingCapability,
)
from modules.scripting.src.contract_layer_classifier_protocol import (
    ILayerClassifierProtocol,
)
from modules.scripting.src.contract_psd_reader_protocol import IPsdInputProtocol
from modules.scripting.src.contract_scripting_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.scripting.src.contract_timeline_calculator_protocol import (
    ITimelineCalculatorProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from modules.shared.src.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.contract_scripting_protocol import (
    IScriptingProtocol,
)
from modules.shared.src.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.taxonomy_scripting_vo import (
    LayerClassificationVO,
    LayerVO,
    PsdInfoVO,
    ScriptingOperationVO,
    ScriptingRequestVO,
    ScriptingResponseVO,
    TimelineConfigVO,
)

_StageProgressCallback = Callable[[str], None]


class ScriptingOrchestrator(ScriptingAggregate):
    """Coordinate the only supported PSD-to-manifest Scripting pipeline."""

    # ─── Block 1: Module Declaration ──────────────
    def __init__(
        self,
        psd_adapter: IPsdInputProtocol,
        layer_classifier: ILayerClassifierProtocol,
        timeline_calculator: ITimelineCalculatorProtocol,
        manifest_writer: IManifestWriterProtocol,
        capability: IScriptingProtocol | None = None,
    ) -> None:
        if capability is None:
            capability = ScriptingCapability(
                psd_adapter=psd_adapter,
                layer_classifier=layer_classifier,
                timeline_calculator=timeline_calculator,
                manifest_writer=manifest_writer,
            )
        self._capability = capability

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
        return self._capability.parse_psd(file_path, options)

    def validate_psd(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate the input path and return PSD metadata before planning."""
        return self._capability.validate_psd(file_path)

    def classify_layers(self, layers: list[LayerVO]) -> list[LayerClassificationVO]:
        """Classify ordered layers and attach deterministic semantic directions."""
        return self._capability.classify_layers(layers)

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
    ) -> ManifestPathVO:
        """Serialize one timeline manifest for Animator."""
        return self._capability.generate_manifest(
            timeline,
            layer_bounds=layer_bounds,
            output_path=output_path,
            psd_path=psd_path,
            layer_names=layer_names,
            layer_visibility=layer_visibility,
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
