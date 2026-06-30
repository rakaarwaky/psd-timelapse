"""MCP main entry point."""

import modules.root_legacy_helper
import sys
from modules.mcp.src.surface_mcp_server import McpServer


def main():
    """Main MCP entry point."""
    server = McpServer()
    server.run()


if __name__ == "__main__":
    main()
