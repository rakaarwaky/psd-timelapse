/**
 * Tenant workspace aggregate.
 *
 * Facade consumed by Surface layer, implemented by Agent orchestrator.
 */
export interface ITenantAggregate {
  loadTenantWorkspace(): Promise<TenantWorkspaceResponse>;
}

export interface TenantWorkspaceResponse {
  tenantName: string;
  jobHistory: string[];
  usageHints: string[];
}
