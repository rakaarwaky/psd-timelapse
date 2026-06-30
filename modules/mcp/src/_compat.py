"""Compatibility bridge — transitional AppOrchestrator stub.

Provides a lightweight AppOrchestrator-like interface that wraps the new
AES module agents so legacy MCP surface files can still function during
the migration. Remove this file when all MCP surfaces reference the AES
module agents directly.
"""

from typing import Any, Dict, Optional


class _CompatOrchestrator:
    """Minimal AppOrchestrator-compatible stub wrapping AES module agents."""

    def __init__(self) -> None:
        self.capabilities: Dict[str, Any] = {}
        self.infra: Any = None

    def get_capability(self, name: str) -> Optional[Any]:
        """Return a capability agent by name, with lazy loading from AES modules."""
        if name in self.capabilities:
            return self.capabilities[name]

        # Lazy load from AES modules on first access
        try:
            if name == "scripting":
                from modules.scripting.src.agent_scripting_orchestrator import (  # type: ignore
                    ScriptingAgent,
                )

                agent = ScriptingAgent()
            elif name == "animator":
                from modules.animator.src.agent_animator_orchestrator import (  # type: ignore
                    AnimatorAgent,
                )

                agent = AnimatorAgent()
            elif name == "compositor":
                from modules.compositor.src.agent_compositor_orchestrator import (  # type: ignore
                    CompositorAgent,
                )

                agent = CompositorAgent()
            elif name == "rendering":
                from modules.rendering.src.agent_rendering_orchestrator import (  # type: ignore
                    RenderingAgent,
                )

                agent = RenderingAgent()
            elif name == "system":
                from modules.system.src.agent_system_orchestrator import (  # type: ignore
                    SystemAgent,
                )

                agent = SystemAgent()
            else:
                return None

            self.capabilities[name] = agent
            return agent
        except ImportError:
            return None

    async def startup(self) -> None:
        """Stub: initialize capabilities."""
        pass

    async def shutdown(self) -> None:
        """Stub: shutdown capabilities."""
        pass

    def is_ready(self) -> bool:
        """Check if all capabilities are loaded."""
        return len(self.capabilities) >= 3


# Singleton for backward compatibility with old MCP surface files
app_orchestrator = _CompatOrchestrator()
