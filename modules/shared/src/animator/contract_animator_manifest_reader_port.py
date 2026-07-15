# PURPOSE: Port for reading and parsing scripting manifests.

from abc import ABC, abstractmethod
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from ..common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest


class AnimatorManifestReaderPort(ABC):
    """Outbound port interface for locating, reading, and parsing scripting manifests."""

    @abstractmethod
    def find_manifest(self, search_dir: Optional[FilePath] = None) -> FilePath:
        """Find the latest scripting manifest in a directory or default system path."""
        ...

    @abstractmethod
    def read_manifest(self, file_path: FilePath) -> CompositorManifest:
        """Read and parse the scripting manifest at the specified file path."""
        ...
