# PURPOSE: Shared MCP contracts for tool, resource, and prompt surfaces

from abc import ABC

from modules.shared.src.mcp.taxonomy_mcp_vo import (
    MCPPromptContextVO,
    MCPResourceMetadataVO,
    MCPToolRequestVO,
    MCPToolResponseVO,
)


class MCPToolHandlerProtocol(ABC):
    async def handle(self, request: MCPToolRequestVO) -> MCPToolResponseVO: ...


class MCPResourceProviderProtocol(ABC):
    async def provide(self, metadata: MCPResourceMetadataVO) -> str: ...


class MCPPromptBuilderProtocol(ABC):
    async def build(self, context: MCPPromptContextVO) -> str: ...
