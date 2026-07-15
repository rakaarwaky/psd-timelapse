"""
Purpose: CLI command entry point for scripting operations — handles user interaction and delegates to scripting orchestrator.
"""

from typing import Optional

from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    ManifestPathVO,
    PsdFilePathVO,
    TimelineConfigVO,
)


class ScriptingCommand:
    """CLI command handler for scripting operations.

    Frontend layer — handles user interaction and terminal output.
    Delegates all logic to the scripting orchestrator via aggregate contract.
    """

    def __init__(self, orchestrator: ScriptingAggregate):
        self._orchestrator = orchestrator

    def run_parse(self, file_path: PsdFilePathVO) -> None:
        """Parse a PSD file and display layers."""
        print(f"Parsing PSD: {file_path.value}")
        try:
            layers = self._orchestrator.parse_psd(file_path)
            print(f"Found {len(layers)} layers:")
            for i, layer in enumerate(layers, 1):
                name = getattr(layer, "name", f"Layer {i}")
                print(f"  {i}. {name}")
            print("Parse complete.")
        except Exception as e:
            print(f"Error: {e}")

    def run_validate(self, file_path: PsdFilePathVO) -> None:
        """Validate PSD structure and display info."""
        print(f"Validating PSD: {file_path.value}")
        try:
            info = self._orchestrator.validate_psd(file_path)
            print(f"  Width: {info.width}")
            print(f"  Height: {info.height}")
            print(f"  Layers: {info.layer_count}")
            print("Validation passed.")
        except Exception as e:
            print(f"Error: {e}")

    def run_classify(self, file_path: PsdFilePathVO) -> None:
        """Classify layers and display results."""
        print(f"Classifying layers: {file_path.value}")
        try:
            layers = self._orchestrator.parse_psd(file_path)
            classifications = self._orchestrator.classify_layers(layers)
            print(f"Classified {len(classifications)} layers:")
            for i, cls in enumerate(classifications, 1):
                print(f"  {i}. [{cls.category}] {cls.reveal_style} — {cls.reason}")
            print("Classification complete.")
        except Exception as e:
            print(f"Error: {e}")

    def run_pipeline(
        self,
        file_path: PsdFilePathVO,
        output_path: Optional[ManifestPathVO] = None,
        timeline_config: Optional[TimelineConfigVO] = None,
    ) -> None:
        """Execute full scripting pipeline and display results."""
        print(f"Running scripting pipeline: {file_path.value}")
        print("  Step 1/5: Parsing PSD...")
        try:
            result = self._orchestrator.orchestrate(file_path, timeline_config)
            print("  Step 2/5: Validating... done")
            print("  Step 3/5: Classifying... done")
            print("  Step 4/5: Generating timeline... done")
            print("  Step 5/5: Writing manifest... done")
            print(f"Manifest written to: {result.value}")
            print("Pipeline complete.")
        except Exception as e:
            print(f"Pipeline failed: {e}")
