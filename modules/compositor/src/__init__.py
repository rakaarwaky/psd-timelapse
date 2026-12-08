"""Compositor bounded context package.

The package ``__init__`` stays deliberately empty: a non-empty one runs
``agent_compositor_orchestrator`` -> ``contract_compositor_aggregate`` ->
``modules.compositor.src.<contract>*`` -> ``agent_compositor_orchestrator``
at import time, a cycle that raises ``ImportError`` (``CompositorAggregate``
is not yet defined) and aborts every module in this package (and thus the
whole CLI import chain) at load. The renderer package ``__init__`` is
kept deliberately minimal for a separate reason: it re-exports the GPU
value objects, which pull in OpenGL at import time and crash headless
hosts. Both stay empty so any module in this package can be imported
directly without triggering a cross-cycle at package load; consumers
that need a concrete class import it from its defining module directly,
which is what the rest of the codebase already does for the renderer
package.
"""
