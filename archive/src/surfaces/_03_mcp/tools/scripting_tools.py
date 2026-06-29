"""
MCP Tools for Scripting Capability.
"""

import dataclasses
from typing import Any, Dict

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator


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
