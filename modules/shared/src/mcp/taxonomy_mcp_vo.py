# PURPOSE: MCP-facing value objects shared across modules/mcp

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class MCPToolRequestVO:
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MCPToolResponseVO:
    tool_name: str
    content: dict[str, Any] = field(default_factory=dict)
    is_error: bool = False
    error_message: str = ""


@dataclass(frozen=True)
class MCPResourceMetadataVO:
    uri: str
    name: str
    description: str = ""


@dataclass(frozen=True)
class MCPPromptContextVO:
    prompt_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
