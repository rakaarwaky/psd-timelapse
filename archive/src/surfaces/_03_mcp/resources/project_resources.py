"""
MCP Resources for PSD Projects.

Tujuan:
    Mengekspos data proyek sebagai MCP Resources untuk dikonsumsi oleh AI/LLM.
Masalah:
    LLM memerlukan akses baca ke state project (layers, timeline, render status).
Solusi:
    Resource handlers yang mengambil data dari Agent melalui app_orchestrator.
"""

import dataclasses
import json

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator


def get_psd_layers(project_id: str) -> str:
    """Read the layer tree for a specific project PSD via ScriptingAgent."""
    scripting = app_orchestrator.get_capability("scripting")
    if not scripting:
        return json.dumps({"error": "Scripting capability not initialized"})

    try:
        layers = scripting.analyze_layers(project_id)
        if layers:
            return json.dumps(
                {
                    "project_id": project_id,
                    "layers": [dataclasses.asdict(l) for l in layers],
                },
                indent=2,
                default=str,
            )
        return json.dumps(
            {"project_id": project_id, "layers": [], "message": "No layers found"}
        )
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_timeline_actions(project_id: str) -> str:
    """Read the current animation timeline configuration via ScriptingAgent."""
    scripting = app_orchestrator.get_capability("scripting")
    if not scripting:
        return json.dumps({"error": "Scripting capability not initialized"})

    try:
        plan = scripting.plan_timeline(project_id)
        if plan and hasattr(plan, "__dataclass_fields__"):
            return json.dumps(dataclasses.asdict(plan), indent=2, default=str)
        return json.dumps({"project_id": project_id, "status": "no_timeline_available"})
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_render_status(project_id: str) -> str:
    """Read live render status via RenderingAgent."""
    rendering = app_orchestrator.get_capability("rendering")
    if not rendering:
        return json.dumps({"error": "Rendering capability not initialized"})

    try:
        progress = rendering.get_render_progress()
        if progress and hasattr(progress, "__dataclass_fields__"):
            return json.dumps(dataclasses.asdict(progress), indent=2, default=str)
        return json.dumps({"project_id": project_id, "status": "idle"})
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_default_config() -> str:
    """Read default render engine configuration via SystemAgent."""
    system = app_orchestrator.get_capability("system")
    if not system:
        return json.dumps({"resolution": "1920x1080", "fps": 30, "format": "mp4"})

    try:
        config = system.build_system_config()
        if config and hasattr(config, "__dataclass_fields__"):
            return json.dumps(dataclasses.asdict(config), indent=2, default=str)
        elif config and isinstance(config, dict):
            return json.dumps(config, indent=2, default=str)
        return json.dumps({"resolution": "1920x1080", "fps": 30, "format": "mp4"})
    except Exception as e:
        return json.dumps({"error": str(e)})
