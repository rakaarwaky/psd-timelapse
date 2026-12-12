"""Thin CLI surface for Scripting diagnostics and manifest generation."""

from __future__ import annotations

from collections.abc import Sequence

from modules.scripting.src.contract_scripting_aggregate import ScriptingAggregate
from modules.scripting.src.taxonomy_scripting_vo import (
    ScriptingOperationVO,
    ScriptingRequestVO,
    TimelineConfigVO,
)
from modules.shared.src.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)


class ScriptingCommand:
    """Delegate Scripting diagnostics to the typed aggregate contract."""

    def __init__(self, orchestrator: ScriptingAggregate) -> None:
        self._orchestrator = orchestrator

    def run_parse(self, file_path: PsdFilePathVO) -> int:
        """Print ordered layer names from one PSD."""
        response = self._orchestrator.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.PARSE_PSD,
                psd_path=file_path,
            )
        )
        layers = response.layers
        if layers is None:
            raise RuntimeError("parse_psd returned no layers")
        print(f"Parsed {len(layers)} layers from {file_path.value}:")
        for index, layer in enumerate(layers, start=1):
            print(f"  {index}. {layer.display_name}")
        return 0

    def run_validate(self, file_path: PsdFilePathVO) -> int:
        """Print validated PSD dimensions and layer counts."""
        response = self._orchestrator.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.VALIDATE_PSD,
                psd_path=file_path,
            )
        )
        info = response.psd_info
        if info is None:
            raise RuntimeError("validate_psd returned no PSD info")
        print(f"Validated {file_path.value}")
        print(f"  Canvas : {info.width} x {info.height} px")
        print(
            f"  Layers : {info.top_level_count} top-level "
            f"({info.layer_count} total including group children)"
        )
        return 0

    def run_classify(self, file_path: PsdFilePathVO) -> int:
        """Print deterministic layer classifications and reveal styles."""
        parse_response = self._orchestrator.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.PARSE_PSD,
                psd_path=file_path,
            )
        )
        layers = parse_response.layers
        if layers is None:
            raise RuntimeError("parse_psd returned no layers")
        classify_response = self._orchestrator.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.CLASSIFY_LAYERS,
                layers=layers,
            )
        )
        classifications = classify_response.classifications
        if classifications is None:
            raise RuntimeError("classify_layers returned no classifications")
        print(f"Classified {len(classifications)} layers:")
        for index, classification in enumerate(classifications, start=1):
            print(
                f"  {index}. [{classification.category}] "
                f"{classification.reveal_style.value}"
                f" — {classification.reason}"
            )
        return 0

    def run_pipeline(
        self,
        file_path: PsdFilePathVO,
        output_path: ManifestPathVO | None = None,
        timeline_config: TimelineConfigVO | None = None,
    ) -> int:
        """Generate and report one Scripting manifest."""
        response = self._orchestrator.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.ORCHESTRATE,
                psd_path=file_path,
                config=timeline_config,
                output_path=output_path,
            )
        )
        manifest_path = response.manifest_path
        if manifest_path is None:
            raise RuntimeError("orchestrate returned no manifest path")
        print(f"Manifest written to: {manifest_path.value}")
        return 0


__all__: Sequence[str] = ("ScriptingCommand",)
