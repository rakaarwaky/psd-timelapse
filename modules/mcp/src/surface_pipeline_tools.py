"""
MCP Tools for Pipeline Orchestration and Scripting Capability.

Combines pipeline orchestration (cross-capability coordination) with
scripting tools (PSD analysis and timeline planning) since scripting
is the first stage of the rendering pipeline.
"""

import dataclasses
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


async def analyze_psd(psd_id: str) -> Dict[str, Any]:
    """Analyze a PSD file's layer structure and metadata."""
    scripting = app_orchestrator.get_capability("scripting")
    if not scripting:
        return {"status": "error", "message": "Scripting capability not initialized"}

    try:
        # Use real agent function analyze_layers
        result = scripting.analyze_layers(psd_id)
        if result:
            return {
                "status": "success",
                "data": [dataclasses.asdict(r) for r in result],
            }
        return {
            "status": "error",
            "message": "Empty analysis result or unreadable PSD",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def plan_timeline(psd_id: str) -> Dict[str, Any]:
    """Generate an animation timeline plan from a PSD file."""
    scripting = app_orchestrator.get_capability("scripting")
    if not scripting:
        return {"status": "error", "message": "Scripting capability not initialized"}

    try:
        plan = scripting.plan_timeline(psd_id)
        if plan:
            return {
                "status": "success",
                "plan": dataclasses.asdict(plan),
            }
        return {"status": "error", "message": "Plan generation failed"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
