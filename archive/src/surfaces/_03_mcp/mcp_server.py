"""
mcp_server.py

Core entry point untuk PSD Timelapse MCP Server.
Mengekspos seluruh 5 Capabilities sebagai MCP Tools, Resources, dan Prompts
untuk integrasi dengan AI/LLM melalui protokol Model Context Protocol (MCP).
"""

import asyncio
import logging
import sys
from typing import Any, Dict

from mcp.server.fastmcp import FastMCP

# Suppress verbose INFO logs on stderr — MCP clients interpret stderr as errors.
# Only WARNING+ level messages will be shown in the MCP panel.
logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
for _logger_name in logging.Logger.manager.loggerDict:
    logging.getLogger(_logger_name).setLevel(logging.WARNING)

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator

# Import tool implementations from all 5 capabilities
from src.surfaces._03_mcp.prompts import creative_prompts
from src.surfaces._03_mcp.resources import project_resources
from src.surfaces._03_mcp.tools import (
    animator_tools,
    compositor_tools,
    pipeline_tools,
    rendering_tools,
    scripting_tools,
    system_tools,
)

# Initialize FastMCP Server
mcp = FastMCP("PSD Timelapse AES", json_response=True)


# ============================================================
# Global System Tool
# ============================================================


@mcp.tool()
async def get_capabilities() -> Dict[str, Any]:
    """List all available capabilities and their initialization status."""
    return {
        name: {"ready": cap is not None}
        for name, cap in app_orchestrator.capabilities.items()
    }


# ============================================================
# Capability 1: Scripting Tools
# ============================================================


@mcp.tool()
async def analyze_psd(psd_id: str) -> Dict[str, Any]:
    """Analyze a PSD file's layer structure and metadata."""
    return await scripting_tools.analyze_psd(psd_id)


@mcp.tool()
async def plan_timeline(psd_id: str) -> Dict[str, Any]:
    """Generate an animation timeline plan from a PSD file."""
    return await scripting_tools.plan_timeline(psd_id)


# ============================================================
# Capability 2: Animator Tools
# ============================================================


@mcp.tool()
async def calculate_motion_path(
    start_x: float, start_y: float, end_x: float, end_y: float, duration_frames: int
) -> Dict[str, Any]:
    """Generate a Bézier motion path between two points via AnimatorAgent."""
    return await animator_tools.calculate_motion_path(
        start_x, start_y, end_x, end_y, duration_frames
    )


@mcp.tool()
async def configure_easing(easing_type: str) -> Dict[str, Any]:
    """Validate and describe an easing curve type for animation."""
    return await animator_tools.configure_easing(easing_type)


@mcp.tool()
async def calculate_timeline(plan_id: str) -> Dict[str, Any]:
    """Calculate a full animation timeline from a plan."""
    return await animator_tools.calculate_timeline(plan_id)


# ============================================================
# Capability 3: Compositor Tools
# ============================================================


@mcp.tool()
async def composite_frame(frame_index: int, layer_ids: list[str]) -> Dict[str, Any]:
    """Compose a single frame from the specified layers."""
    return await compositor_tools.composite_frame(frame_index, layer_ids)


@mcp.tool()
async def configure_blend_mode(layer_id: str, blend_mode: str) -> Dict[str, Any]:
    """Set blend modes for layer compositing."""
    return await compositor_tools.configure_blend_mode(layer_id, blend_mode)


@mcp.tool()
async def get_composition_pipeline() -> Dict[str, Any]:
    """Get the current composition pipeline configuration."""
    return await compositor_tools.get_composition_pipeline()


# ============================================================
# Capability 4: Rendering Tools
# ============================================================


@mcp.tool()
async def validate_render_environment() -> Dict[str, Any]:
    """Validate that the render environment is properly configured."""
    return await rendering_tools.validate_render_environment()


@mcp.tool()
async def get_render_config(
    width: int = 1080, height: int = 1920, fps: int = 30, quality: str = "high"
) -> Dict[str, Any]:
    """Build and return a render configuration."""
    return await rendering_tools.get_render_config(width, height, fps, quality)


@mcp.tool()
async def get_render_progress() -> Dict[str, Any]:
    """Get the current render progress status."""
    return await rendering_tools.get_render_progress()


@mcp.tool()
async def cancel_render() -> Dict[str, Any]:
    """Cancel any running render process."""
    return await rendering_tools.cancel_render()


# ============================================================
# Capability 5: System Tools
# ============================================================


@mcp.tool()
async def get_system_health() -> Dict[str, Any]:
    """Get comprehensive system health report."""
    return await system_tools.get_system_health()


@mcp.tool()
async def validate_system_health() -> Dict[str, Any]:
    """Run deep system health validation."""
    return await system_tools.validate_system_health()


@mcp.tool()
async def get_system_config(
    width: int = 1920, height: int = 1080, fps: int = 30
) -> Dict[str, Any]:
    """Build and return a system-wide configuration."""
    return await system_tools.get_system_config(width, height, fps)


@mcp.tool()
async def allocate_resource(resource_type: str, amount: int) -> Dict[str, Any]:
    """Allocate system resources for rendering."""
    return await system_tools.allocate_resource(resource_type, amount)


# ============================================================
# Pipeline (Cross-Capability Orchestration)
# ============================================================


@mcp.tool()
async def run_full_pipeline(psd_id: str) -> Dict[str, Any]:
    """Execute the entire PSD to Video rendering pipeline automatically."""
    return await pipeline_tools.run_full_pipeline(psd_id)


# ============================================================
# Resources (using @mcp.resource decorator)
# ============================================================


@mcp.resource("psd://project/{project_id}/layers")
def resource_psd_layers(project_id: str) -> str:
    """Read the layer tree for a specific project PSD."""
    return project_resources.get_psd_layers(project_id)


@mcp.resource("timeline://project/{project_id}/actions")
def resource_timeline_actions(project_id: str) -> str:
    """Read the current animation timeline config."""
    return project_resources.get_timeline_actions(project_id)


@mcp.resource("render://project/{project_id}/status")
def resource_render_status(project_id: str) -> str:
    """Read live render status."""
    return project_resources.get_render_status(project_id)


@mcp.resource("config://render/defaults")
def resource_default_config() -> str:
    """Read default render engine configuration."""
    return project_resources.get_default_config()


# ============================================================
# Prompts (using @mcp.prompt decorator)
# ============================================================


@mcp.prompt()
def prompt_plan_timelapse(project_id: str = "{project_id}") -> str:
    """Plan a timelapse animation from a PSD file."""
    return creative_prompts.prompt_plan_timelapse(project_id)


@mcp.prompt()
def prompt_optimize_render() -> str:
    """Optimize render settings for best performance."""
    return creative_prompts.prompt_optimize_render()


@mcp.prompt()
def prompt_creative_direction(theme: str = "dramatic") -> str:
    """Get creative animation direction suggestions."""
    return creative_prompts.prompt_creative_direction(theme)


# ============================================================
# Server Entry Point
# ============================================================


def main():
    """Start the AppOrchestrator and then run the MCP server."""
    # 1. Start internal systems (separate event loop)
    # This initializes all capabilities (System, Scripting, Animator, Compositor, Rendering)
    asyncio.run(app_orchestrator.startup())

    # 2. Start MCP Server Transport — mcp.run() creates its own event loop
    mcp.run()


if __name__ == "__main__":
    main()
