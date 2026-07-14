"""Module: agent_scripting_orchestrator.py

Scripting pipeline manager — coordinates the scripting division.

Pipeline: parse_psd → validate_psd → classify_layers → generate_timeline → generate_manifest

The agent owns ZERO computation. Every step delegates to a protocol/port.
"""

from typing import List, Optional

from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.shared.src.scripting.contract_psd_validator_protocol import PsdValidatorProtocol
from modules.shared.src.scripting.contract_layer_pipeline_protocol import LayerPipelineProtocol
from modules.shared.src.scripting.contract_timeline_pipeline_protocol import TimelinePipelineProtocol
from modules.shared.src.scripting.contract_manifest_writer_port import ManifestWriterPort
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline


class ScriptingAgent(ScriptingAggregate):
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

    def __init__(self) -> None:
        self._psd_port: Optional[PsdInputPort] = None
        self._validator: Optional[PsdValidatorProtocol] = None
        self._layer_pipeline: Optional[LayerPipelineProtocol] = None
        self._timeline: Optional[TimelinePipelineProtocol] = None
        self._manifest_writer: Optional[ManifestWriterPort] = None

    def wire(
        self,
        psd_port: PsdInputPort,
        validator: PsdValidatorProtocol,
        layer_pipeline: LayerPipelineProtocol,
        timeline: TimelinePipelineProtocol,
        manifest_writer: ManifestWriterPort,
    ) -> None:
        """Inject protocol dependencies via DI."""
        self._psd_port = psd_port
        self._validator = validator
        self._layer_pipeline = layer_pipeline
        self._timeline = timeline
        self._manifest_writer = manifest_writer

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

    def classify_layers(
        self, layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        """Step 3: Classify PSD layers for animation potential.

        Delegates to: LayerPipelineProtocol.classify_layer (per layer)
        """
        if self._layer_pipeline is None:
            raise RuntimeError("ScriptingAgent not wired: layer_pipeline is None")
        results: List[LayerClassificationVO] = []
        for layer in layers:
            classification = self._layer_pipeline.classify_layer(layer)
            results.append(
                LayerClassificationVO(
                    category=classification.category,
                    reveal_style=classification.reveal_style,
                    reason=classification.reason,
                    motion=getattr(classification, "motion", ""),
                    source_direction=getattr(classification, "source_direction", ""),
                )
            )
        return results

    def generate_timeline(
        self, layers: List[VisualLayer], config: Optional[TimelineConfigVO] = None
    ) -> Timeline:
        """Step 4: Generate a timeline from classified layers.

        Delegates to: TimelinePipelineProtocol.sort_layers_by_z_index
        """
        if self._timeline is None:
            raise RuntimeError("ScriptingAgent not wired: timeline is None")
        sorted_layers = self._timeline.sort_layers_by_z_index(layers)
        return Timeline(layers=list(sorted_layers))

    def generate_manifest(
        self, timeline: Timeline, output_path: Optional[ManifestPathVO] = None
    ) -> ManifestPathVO:
        """Step 5: Save scripting manifest to disk.

        Delegates to: ManifestWriterPort.generate_manifest + save_manifest
        """
        if self._manifest_writer is None:
            raise RuntimeError("ScriptingAgent not wired: manifest_writer is None")
        if self._layer_pipeline is None:
            raise RuntimeError("ScriptingAgent not wired: layer_pipeline is None")
        manifest = self._manifest_writer.generate_manifest(timeline, fps=30)
        path = self._manifest_writer.save_manifest(manifest, output_path or "manifest.json")
        return ManifestPathVO(value=path)

    def orchestrate(
        self, file_path: PsdFilePathVO, options: Optional[TimelineConfigVO] = None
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
        return self.generate_manifest(timeline)
