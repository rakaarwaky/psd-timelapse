"""Dependency-aware agent driving the single Scripting main stream.

The agent owns the aggregate surface and delegates each per-stage verb to
its single injected capability, which implements ``IScriptingProtocol``.
"""

from collections.abc import Callable

from modules.scripting.src.contract_scripting_aggregate import ScriptingAggregate
from modules.scripting.src.contract_scripting_protocol import IScriptingProtocol
from modules.scripting.src.taxonomy_scripting_entity import TimelineEntity
from modules.scripting.src.taxonomy_scripting_vo import (
    LayerClassificationVO,
    LayerVO,
    ManifestContextVO,
    PsdInfoVO,
    ScriptingOperationVO,
    ScriptingRequestVO,
    ScriptingResponseVO,
    TimelineConfigVO,
)
from modules.shared.src.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO


class ScriptingOrchestrator(ScriptingAggregate, IScriptingProtocol):
    """Coordinate the Scripting pipeline through one protocol capability."""

    def __init__(self, capability: IScriptingProtocol) -> None:
        self._capability = capability

    def execute(self, request: ScriptingRequestVO) -> ScriptingResponseVO:
        """Dispatch one requested Scripting verb and return its envelope."""
        cap = self._capability
        op = request.operation
        if op is ScriptingOperationVO.PARSE_PSD:
            assert request.psd_path is not None
            layers = cap.parse_psd(request.psd_path, request.config)
            return ScriptingResponseVO(operation=op, layers=layers)
        if op is ScriptingOperationVO.VALIDATE_PSD:
            assert request.psd_path is not None
            info = cap.validate_psd(request.psd_path)
            return ScriptingResponseVO(operation=op, psd_info=info)
        if op is ScriptingOperationVO.CLASSIFY_LAYERS:
            assert request.layers is not None
            classifications = cap.classify_layers(request.layers)
            return ScriptingResponseVO(operation=op, classifications=classifications)
        if op is ScriptingOperationVO.GENERATE_TIMELINE:
            assert request.layers is not None
            timeline = cap.generate_timeline(request.layers, request.config)
            return ScriptingResponseVO(operation=op, timeline=timeline)
        if op is ScriptingOperationVO.GENERATE_MANIFEST:
            assert request.timeline is not None
            assert request.layer_bounds is not None
            manifest_path = cap.generate_manifest(
                request.timeline,
                ManifestContextVO(layer_bounds=request.layer_bounds),
                request.output_path,
                request.psd_path,
            )
            return ScriptingResponseVO(operation=op, manifest_path=manifest_path)
        assert request.psd_path is not None
        orch_path = cap.orchestrate(
            request.psd_path,
            request.config,
            request.output_path,
            request.stage_progress,
        )
        return ScriptingResponseVO(operation=op, manifest_path=orch_path)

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
        context: ManifestContextVO,
        output_path: ManifestPathVO | None = None,
        psd_path: PsdFilePathVO | None = None,
    ) -> ManifestPathVO:
        """Serialize one timeline manifest for Animator."""
        return self._capability.generate_manifest(
            timeline, context, output_path, psd_path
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

    def __repr__(self) -> str:
        return "ScriptingOrchestrator()"


__all__ = ["ScriptingOrchestrator"]
