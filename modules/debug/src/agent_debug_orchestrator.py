"""Coordinate the debug composition feature's dispatch.

AES405 keeps this agent thin: it injects the Debug aggregate it
orchestrates (as a contract, never a concrete capability) together with
the Scripting and Animator aggregates, and forwards every request to the
aggregate's single ``execute`` entry point. The capability owns the work
and all I/O (json, shutil, PIL, console output); the agent owns the shape.
"""

from modules.animator.src.contract_animator_protocol import IAnimatorProtocol
from modules.debug.src.contract_debug_aggregate import DebugAggregate
from modules.debug.src.taxonomy_debug_vo import (
    DebugRequestVO,
    DebugResponseVO,
)
from modules.scripting.src.contract_scripting_protocol import IScriptingProtocol


class DebugOrchestrator(DebugAggregate):
    """Single entry point over the debug feature.

    AES402 shape: the aggregate surface is exactly one ``execute`` method,
    dispatching on the request operation and delegating to the injected
    capability's protocol verbs.

    AES405-11: injects 2 protocol subsystems:
    - DebugAggregateImpl (frame composition, contact sheets, I/O owner)
    - IScriptingProtocol (manifest staging)
    IAnimatorProtocol is also available for manifest pairing.
    """

    # ─── Block 1: Module Declaration ──────────────
    def __init__(
        self,
        capability: DebugAggregate,
        scripting: IScriptingProtocol,
        animator: IAnimatorProtocol,
    ) -> None:
        self._capability = capability
        self._scripting = scripting
        self._animator = animator

    # ─── Block 2: Module Contract ─────────────────
    def execute(
        self,
        request: DebugRequestVO,
    ) -> DebugResponseVO:
        """Dispatch one requested debug verb to the composition capability."""
        return self._capability.execute(request)

    # ─── Block 3: Module Helpers ──────────────────
    @property
    def scripting(self) -> IScriptingProtocol:
        """Return the injected scripting aggregate."""
        return self._scripting

    @property
    def animator(self) -> IAnimatorProtocol:
        """Return the injected animator aggregate."""
        return self._animator

    @property
    def capability(self) -> DebugAggregate:
        """Return the composition capability."""
        return self._capability

    def __repr__(self) -> str:
        return "DebugOrchestrator()"


__all__ = ["DebugOrchestrator"]
