"""Scripting surface — CLI command entry point for scripting operations."""

from typing import Any, Dict

from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO


class ScriptingCommand:
    """CLI command handler for scripting operations.

    Accepts high-level user requests and delegates to the scripting
    orchestrator (agent layer) via the aggregate contract.
    """

    def __init__(self, orchestrator: ScriptingAggregate):
        self._orchestrator = orchestrator

    def run_parse(self, file_path: str, **kwargs: Any) -> Dict[str, Any]:
        """Parse a PSD file into an animation plan.

        Args:
            file_path: Path to the PSD file.
            **kwargs: Additional options (progress_callback, etc.).

        Returns:
            Dict with status and animation plan data.
        """
        try:
            plan = self._orchestrator.parse_psd(PsdFilePathVO(file_path), **kwargs)
            return {"success": True, "plan": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_classify(self, file_path: str) -> Dict[str, Any]:
        """Classify layers in a PSD file.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Dict with status and classification results.
        """
        try:
            plan = self._orchestrator.parse_psd(PsdFilePathVO(file_path))
            return {"success": True, "plan": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_validate(self, file_path: str) -> Dict[str, Any]:
        """Validate PSD structure.

        Args:
            file_path: Path to the PSD file.

        Returns:
            Dict with validation status.
        """
        try:
            result = self._orchestrator.validate_psd(PsdFilePathVO(file_path))
            return {"success": True, "validation": result}
        except Exception as e:
            return {"success": False, "error": str(e)}
