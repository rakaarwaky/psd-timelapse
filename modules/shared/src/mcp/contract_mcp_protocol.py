# PURPOSE: Shared MCP contracts for tool, resource, and prompt surfaces

from __future__ import annotations

from typing import Protocol, runtime_checkable

from modules.shared.src.mcp.taxonomy_mcp_vo import (
    MCPPromptContextVO,
    MCPResourceMetadataVO,
    MCPToolRequestVO,
    MCPToolResponseVO,
)


@runtime_checkable
class MCPToolHandlerProtocol(Protocol):
    async def handle(self, request: MCPToolRequestVO) -> MCPToolResponseVO: ...


@runtime_checkable
class MCPResourceProviderProtocol(Protocol):
    async def provide(self, metadata: MCPResourceMetadataVO) -> str: ...


@runtime_checkable
class MCPPromptBuilderProtocol(Protocol):
    async def build(self, context: MCPPromptContextVO) -> str: ...
