"""Capability seam protocol for the Animator feature.

AES402 moves every per-stage verb off the single-entry-point
``AnimatorAggregate.execute`` and onto this named protocol, so the
concrete orchestrator can keep its dispatch arm delegating to one
interface instead of one method per verb.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable

from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorManifestVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_manifest_vo import ScriptingManifest


class AnimatorCapabilitySeamProtocol(ABC):
    """Per-stage verbs the Animator aggregate dispatches onto."""

    @abstractmethod
    def read_manifest(self, file_path: FilePath) -> ScriptingManifest:
        """Read the upstream Scripting manifest."""
        ...

    @abstractmethod
    def calculate_timeline(
        self,
        manifest: ScriptingManifest,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> AnimatorManifestVO:
        """Generate deterministic Animator keyframes from one manifest."""
        ...

    @abstractmethod
    def write_manifest(
        self,
        animator_manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> FilePath:
        """Persist the Animator manifest for Compositor consumption."""
        ...

    @abstractmethod
    def orchestrate(
        self,
        manifest_path: FilePath,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> FilePath:
        """Run read, calculate, and write in order."""
        ...


__all__ = ["AnimatorCapabilitySeamProtocol"]
