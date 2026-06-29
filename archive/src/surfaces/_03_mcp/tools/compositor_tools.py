"""
MCP Tools for Compositor Capability.

Tujuan:
    Mengekspos fungsionalitas CompositorAgent ke klien MCP/LLM.
Masalah:
    LLM memerlukan antarmuka JSON-friendly untuk compositing frame dan blend mode.
Solusi:
    Bridge pattern yang memanggil metode CompositorAgent nyata lalu mengembalikan dict.
"""

import dataclasses
from typing import Any, Dict

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator


async def composite_frame(frame_index: int, layer_ids: list[str]) -> Dict[str, Any]:
    """Compose a single frame from the specified layers via CompositorAgent."""
    compositor = app_orchestrator.get_capability("compositor")
    if not compositor:
        return {"status": "error", "message": "Compositor capability not initialized"}

    try:
        result = compositor.composite_layers(layer_ids)
        if result and hasattr(result, "is_ok"):
            if result.is_ok():
                return {
                    "status": "success",
                    "frame_index": frame_index,
                    "layers_rendered": len(layer_ids),
                    "message": f"Frame {frame_index} composed from {len(layer_ids)} layers",
                }
            return {"status": "error", "message": str(result.error)}
        return {
            "status": "success",
            "frame_index": frame_index,
            "layers_rendered": len(layer_ids),
            "message": f"Frame {frame_index} composite triggered",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def configure_blend_mode(layer_id: str, blend_mode: str) -> Dict[str, Any]:
    """Set blend modes for layer compositing via CompositorAgent.

    Supported blend modes: normal, multiply, screen, overlay, soft_light,
    hard_light, difference, exclusion.
    """
    compositor = app_orchestrator.get_capability("compositor")
    if not compositor:
        return {"status": "error", "message": "Compositor capability not initialized"}

    supported = [
        "normal",
        "multiply",
        "screen",
        "overlay",
        "soft_light",
        "hard_light",
        "difference",
        "exclusion",
    ]
    if blend_mode.lower() not in supported:
        return {
            "status": "error",
            "message": f"Unknown blend mode '{blend_mode}'. Supported: {supported}",
        }

    try:
        compositor.set_blend_mode(layer_id, blend_mode)
        return {
            "status": "success",
            "layer_id": layer_id,
            "blend_mode": blend_mode,
            "message": f"Blend mode '{blend_mode}' applied to layer '{layer_id}'",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def get_composition_pipeline() -> Dict[str, Any]:
    """Get the current composition pipeline configuration."""
    compositor = app_orchestrator.get_capability("compositor")
    if not compositor:
        return {"status": "error", "message": "Compositor capability not initialized"}

    try:
        pipeline = compositor.get_composition_pipeline()
        if pipeline and hasattr(pipeline, "__dataclass_fields__"):
            return {"status": "success", "pipeline": dataclasses.asdict(pipeline)}
        return {
            "status": "success",
            "pipeline_type": type(pipeline).__name__ if pipeline else "None",
            "message": "Pipeline info retrieved",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
