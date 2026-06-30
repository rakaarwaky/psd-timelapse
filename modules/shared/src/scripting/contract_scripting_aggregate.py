"""
Shared scripting aggregate protocol.

Facade contract for all scripting operations.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Protocol

from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    TimelineConfigVO,
)


class ScriptingAggregate(Protocol):
    """Aggregate facade combining all scripting operations."""

    def parse_psd(self, file_path: PsdFilePathVO, **kwargs: Any) -> Any:
        """Parse a PSD file and produce an animation plan."""
        ...

    def classify_layers(self, layers: Any) -> Any:
        """Classify PSD layers for animation potential."""
        ...

    def plan_narrative(self, layers: Any, project_key: str = "PSDTL") -> Any:
        """Build a design narrative from layer information."""
        ...

    def generate_timeline(
        self, layers: Any, config: Optional[TimelineConfigVO] = None
    ) -> Any:
        """Generate a timeline from classified layers."""
        ...

    def generate_manifest(self, timeline: Any, **kwargs: Any) -> Any:
        """Generate a render manifest from a timeline."""
        ...

    def validate_psd(self, file_path: PsdFilePathVO) -> Dict[str, Any]:
        """Validate PSD structure and return validation results."""
        ...
