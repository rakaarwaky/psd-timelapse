"""
MCP Tools for Full Pipeline Orchestration.
"""

from typing import Any, Dict

from ._compat import app_orchestrator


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

    # Full pipeline orchestration not yet available in transitional compat mode.
    # Individual capability tools can be called separately.
    return {
        "status": "warning",
        "message": "Full pipeline execution not available in compat mode. Run capabilities individually.",
    }
