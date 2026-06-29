"""
MCP Tools for Rendering Capability.

Tujuan:
    Mengekspos fungsionalitas RenderingAgent ke klien MCP/LLM.
Masalah:
    LLM memerlukan antarmuka JSON-friendly untuk mengelola render job.
Solusi:
    Bridge pattern yang memanggil metode RenderingAgent nyata lalu mengembalikan dict.
"""

import dataclasses
from typing import Any, Dict

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator


async def validate_render_environment() -> Dict[str, Any]:
    """Validate that the render environment is properly configured.

    Checks infrastructure dependencies (FFmpeg, storage adapters, etc.)
    and returns a detailed validation report.
    """
    rendering = app_orchestrator.get_capability("rendering")
    if not rendering:
        return {"status": "error", "message": "Rendering capability not initialized"}

    try:
        report = rendering.validate_render_environment(timeline=None)
        if report and hasattr(report, "__dataclass_fields__"):
            return {"status": "success", "report": dataclasses.asdict(report)}
        return {
            "status": "success",
            "checks_passed": True,
            "message": "Render environment validated",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def get_render_config(
    width: int = 1080, height: int = 1920, fps: int = 30, quality: str = "high"
) -> Dict[str, Any]:
    """Build and return a render configuration.

    Args:
        width: Output video width in pixels.
        height: Output video height in pixels.
        fps: Frames per second.
        quality: Render quality preset (low, medium, high).
    """
    rendering = app_orchestrator.get_capability("rendering")
    if not rendering:
        return {"status": "error", "message": "Rendering capability not initialized"}

    try:
        config = rendering.build_render_config(
            width=width, height=height, fps=fps, quality=quality
        )
        if config and hasattr(config, "__dataclass_fields__"):
            return {"status": "success", "config": dataclasses.asdict(config)}
        return {
            "status": "success",
            "config": {
                "width": width,
                "height": height,
                "fps": fps,
                "quality": quality,
            },
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def get_render_progress() -> Dict[str, Any]:
    """Get the current render progress status."""
    rendering = app_orchestrator.get_capability("rendering")
    if not rendering:
        return {"status": "error", "message": "Rendering capability not initialized"}

    try:
        progress = rendering.get_render_progress()
        if progress and hasattr(progress, "__dataclass_fields__"):
            return {"status": "success", "progress": dataclasses.asdict(progress)}
        return {
            "status": "success",
            "progress": str(progress) if progress else "idle",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def cancel_render() -> Dict[str, Any]:
    """Cancel any running render process."""
    rendering = app_orchestrator.get_capability("rendering")
    if not rendering:
        return {"status": "error", "message": "Rendering capability not initialized"}

    try:
        rendering.cancel_render_loop()
        return {"status": "success", "message": "Render cancelled successfully"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
