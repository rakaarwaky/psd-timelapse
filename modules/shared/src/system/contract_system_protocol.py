# PURPOSE: Agent-level protocol for system orchestrator


from abc import ABC, abstractmethod
from pathlib import Path

from ..common.taxonomy_common_vo import ResultBox, ScalarVO, SystemHealthVO
from ..common.taxonomy_base_event import ResourceType


class SystemGovernor(ABC):
    """
    Role: The Resource Manager
    Responsibility: Handles file I/O, memory management, resource
    allocation, and cross-system coordination (document loading, saving).
    """

    @abstractmethod
    def load_document(self, path: Path) -> ResultBox:
        """Load a document from the filesystem."""
        ...

    @abstractmethod
    def save_document(self, path: Path) -> ResultBox:
        """Persist the current document to the filesystem."""
        ...

    @abstractmethod
    def allocate_resource(self, resource_type: ResourceType, amount: ScalarVO) -> ResultBox:
        """Request allocation of a system resource."""
        ...

    @abstractmethod
    def release_resource(self, resource_id: ScalarVO) -> ResultBox:
        """Release a previously allocated resource."""
        ...

    @abstractmethod
    def get_system_health(self) -> SystemHealthVO:
        """Return current system health metrics (memory, CPU, etc.)."""
        ...
