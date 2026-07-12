"""Scripting surface — CLI command entry point for scripting operations."""

from typing import Dict, Optional

from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO, ProjectKeyVO, TimelineConfigVO


class ScriptingCommand:
    """CLI command handler for scripting operations.

    Accepts high-level user requests and delegates to the scripting
    orchestrator (agent layer) via the aggregate contract.
    """

    def __init__(self, orchestrator: ScriptingAggregate):
        self._orchestrator = orchestrator

    def run_parse(self, file_path: PsdFilePathVO, **kwargs: object) -> Dict[str, object]:
        """Parse a PSD file into an animation plan.

        Args:
            file_path: VO wrapping the path to the PSD file.
            **kwargs: Additional options (progress_callback, etc.).

        Returns:
            Dict with status and animation plan data.
        """
        try:
            plan = self._orchestrator.parse_psd(file_path, **kwargs)
            return {"success": True, "plan": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_classify(self, file_path: PsdFilePathVO) -> Dict[str, object]:
        """Classify layers in a PSD file.

        Args:
            file_path: VO wrapping the path to the PSD file.

        Returns:
            Dict with status and classification results.
        """
        try:
            plan = self._orchestrator.parse_psd(file_path)
            return {"success": True, "plan": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_validate(self, file_path: PsdFilePathVO) -> Dict[str, object]:
        """Validate PSD structure.

        Args:
            file_path: VO wrapping the path to the PSD file.

        Returns:
            Dict with validation status.
        """
        try:
            result = self._orchestrator.validate_psd(file_path)
            return {"success": True, "validation": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def run_pipeline(
        self,
        file_path: PsdFilePathVO,
        timeline_config: Optional[TimelineConfigVO] = None,
        **kwargs: object,
    ) -> Dict[str, object]:
        """Execute the full scripting pipeline: parse → classify → narrative → timeline → manifest.

        Args:
            file_path: VO wrapping the path to the PSD file.
            timeline_config: Optional timeline configuration.
            **kwargs: Additional options forwarded to parse_psd.

        Returns:
            Dict with status and all pipeline stage results.
        """
        try:
            project_key_raw = kwargs.pop("project_key", None)
            project_key = (
                project_key_raw
                if isinstance(project_key_raw, ProjectKeyVO)
                else ProjectKeyVO(str(project_key_raw)) if project_key_raw else ProjectKeyVO("PSDTL")
            )

            plan = self._orchestrator.parse_psd(file_path, **kwargs)
            layers = getattr(plan, "layers", plan)

            classification = self._orchestrator.classify_layers(layers)
            narrative = self._orchestrator.plan_narrative(layers, project_key=project_key)
            timeline = self._orchestrator.generate_timeline(layers, config=timeline_config)
            manifest = self._orchestrator.generate_manifest(timeline)

            return {
                "success": True,
                "plan": plan,
                "classification": classification,
                "narrative": narrative,
                "timeline": timeline,
                "manifest": manifest,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
