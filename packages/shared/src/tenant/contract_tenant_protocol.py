from typing import Protocol, runtime_checkable


class TenantWorkspaceResponse:
    tenantName: str
    jobHistory: list
    usageHints: list


@runtime_checkable
class ITenantWorkspaceProtocol(Protocol):
    def loadTenantWorkspace(self) -> TenantWorkspaceResponse:
        ...
