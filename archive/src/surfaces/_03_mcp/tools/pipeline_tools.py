"""
MCP Tools for Full Pipeline Orchestration.
"""

from typing import Any, Dict

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator


async def run_full_pipeline(psd_id: str) -> Dict[str, Any]:
    """Execute the entire PSD to Video rendering pipeline automatically."""
    scripting = app_orchestrator.get_capability("scripting")
    animator = app_orchestrator.get_capability("animator")
    compositor = app_orchestrator.get_capability("compositor")
    rendering = app_orchestrator.get_capability("rendering")

    missing = []
    if not scripting:
        missing.append("scripting")
    if not animator:
        missing.append("animator")
    if not compositor:
        missing.append("compositor")
    if not rendering:
        missing.append("rendering")

    if missing:
        return {
            "status": "error",
            "message": f"Capabilities not initialized: {', '.join(missing)}",
        }

    try:
        from src.core._02_capabilities._01_scripting._04_execution.run_orchestrated_render import (
            run_orchestrated_render,
        )

        result = run_orchestrated_render(
            psd_id=psd_id,
            scripting_agent=scripting,
            animator_agent=animator,
            compositor_agent=compositor,
            rendering_agent=rendering,
        )

        if result.is_ok():
            return {"status": "success", "message": "Pipeline completed successfully"}
        return {"status": "error", "message": f"Pipeline failed: {result.error}"}
    except Exception as e:
        return {
            "status": "error",
            "message": f"Pipeline exceptionally failed: {str(e)}",
        }
