/**
 * Tenant workspace protocol.
 *
 * Implemented by capabilities-layer object, consumed by Agent orchestrator
 * to surface tenant-scoped data to the tenant workspace.
 */
export interface ITenantWorkspaceProtocol {
  loadTenantWorkspace(): Promise<TenantWorkspaceResponse>;
}

export interface TenantWorkspaceResponse {
  tenantName: string;
  jobHistory: string[];
  usageHints: string[];
}
