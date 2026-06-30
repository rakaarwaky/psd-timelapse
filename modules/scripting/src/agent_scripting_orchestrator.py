"""Scripting agent orchestrator — implements ScriptingAggregate."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .capabilities_layer_classifier import classify_layer
from .capabilities_layer_analyzer import analyze_layer
from .capabilities_narrative_planner import plan_narrative_from_layers
from .capabilities_timeline_generator import create_timeline
from .capabilities_manifest import save_manifest
from .contract_psd_reader_port import PsdInputPort
from .contract_scripting_aggregate import ScriptingAggregate
from .taxonomy_scripting_vo import PsdFilePathVO, TimelineConfigVO


class ScriptingAgent:
    """Orchestrator for scripting workflows."""

    def __init__(self) -> None:
        self._psd_input_port: Optional[PsdInputPort] = None

    def wire(
        self, psd_input_port: Optional[PsdInputPort] = None, **kwargs: Any
    ) -> None:
        self._psd_input_port = psd_input_port

    def parse_psd(self, file_path: PsdFilePathVO, **kwargs: Any) -> Any:
        layers: List[Any] = []
        if self._psd_input_port is not None:
            try:
                layers = self._psd_input_port.load_psd(file_path)
            except Exception:
                layers = []

        narrative = plan_narrative_from_layers(layers, fps=24, project_key="PSDTL")
        return create_timeline(layers)

    def classify_layers(self, layers: Any) -> Any:
        if not isinstance(layers, list):
            layers = [layers] if layers else []
        return [classify_layer(layer) for layer in layers if layer is not None]

    def plan_narrative(self, layers: Any, project_key: str = "PSDTL") -> Any:
        if not isinstance(layers, list):
            layers = [layers] if layers else []
        return plan_narrative_from_layers(layers, fps=24, project_key=project_key)

    def generate_timeline(
        self, layers: Any, config: Optional[TimelineConfigVO] = None
    ) -> Any:
        if not isinstance(layers, list):
            layers = [layers] if layers else []
        return create_timeline(layers)

    def generate_manifest(self, timeline: Any, **kwargs: Any) -> Any:
        return save_manifest(timeline, kwargs.get("output_path", "manifest.json"))

    def validate_psd(self, file_path: PsdFilePathVO) -> Dict[str, Any]:
        if self._psd_input_port is not None:
            try:
                info = self._psd_input_port.get_psd_info(file_path)
                return {"valid": bool(info.get("has_layers", False)), "info": info}
            except Exception as exc:
                return {"valid": False, "error": str(exc)}
        return {"valid": False, "error": "psd_input_port not wired"}
