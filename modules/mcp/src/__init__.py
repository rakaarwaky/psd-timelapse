"""MCP module — AES-compliant surface exports."""

from .surface_mcp_server import *
from .surface_animator_tools import *
from .surface_compositor_tools import *
from .surface_pipeline_tools import *
from .surface_rendering_tools import *
from .surface_scripting_tools import *
from .surface_system_tools import *
from .surface_project_resources import *
from .surface_creative_prompts import *
from .surface_render_graph import *

__all__ = [
    # MCP Server
    "mcp",
    # Tools
    "animator_tools",
    "compositor_tools",
    "pipeline_tools",
    "rendering_tools",
    "scripting_tools",
    "system_tools",
    # Resources
    "project_resources",
    # Prompts
    "creative_prompts",
    # Render Graph
    "render_graph",
]
