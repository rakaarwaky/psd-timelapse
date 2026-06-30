# PURPOSE: Shared MCP contracts for tool, resource, and prompt surfaces

from __future__ import annotations

from typing import Protocol

from modules.shared.src.mcp.taxonomy_mcp_vo import (
    MCPPromptContextVO,
    MCPResourceMetadataVO,
    MCPToolRequestVO,
    MCPToolResponseVO,
)


class MCPToolHandlerProtocol(Protocol):
    async def handle(self, request: MCPToolRequestVO) -> MCPToolResponseVO: ...


class MCPResourceProviderProtocol(Protocol):
    async def provide(self, metadata: MCPResourceMetadataVO) -> str: ...


class MCPPromptBuilderProtocol(Protocol):
    async def build(self, context: MCPPromptContextVO) -> str: ...
