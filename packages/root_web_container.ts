/**
 * Web dashboard DI container (AES root layer).
 *
 * Wires capabilities and protocols into the agent orchestrator so the
 * orchestrator, capabilities, and error protocol stay resolvable from a
 * single composition point. `packages/root_web_main_entry.ts` imports this
 * container to build the concrete dependency graph.
 */

import {
  ApiClient,
  API_BASE,
  POLL_INTERVAL_MS,
} from "./client/src/capabilities_shell_api_client";
import { ErrorHandling } from "./client/src/capabilities_error_handling";
import { DashboardOrchestrator } from "./client/src/agent_dashboard_orchestrator";
import { TenantOrchestrator } from "./client/src/agent_tenant_orchestrator";
import { TenantWorkspaceCapability } from "./client/src/capabilities_tenant_workspace";
import type { IDashboardApiProtocol } from "./shared/api/contract_api_client_protocol";
import type { IErrorHandlingProtocol } from "./shared/api/contract_error_handler_protocol";
import type { ITenantWorkspaceProtocol } from "./shared/src/tenant/contract_tenant_protocol";
import type { ITenantAggregate } from "./shared/src/tenant/contract_tenant_aggregate";

/** Wire the concrete dependencies into the dashboard orchestrator. */
export function createWebDependencies(): {
  apiClient: IDashboardApiProtocol;
  errorHandler: IErrorHandlingProtocol;
  orchestrator: DashboardOrchestrator;
  tenantProtocol: ITenantWorkspaceProtocol;
  tenantAggregate: ITenantAggregate;
} {
  const apiClient: IDashboardApiProtocol = new ApiClient(API_BASE);
  const errorHandler: IErrorHandlingProtocol = new ErrorHandling();
  const orchestrator = new DashboardOrchestrator(
    apiClient,
    errorHandler,
    API_BASE,
    POLL_INTERVAL_MS,
  );
  return {
    apiClient,
    errorHandler,
    orchestrator,
    tenantProtocol: new TenantWorkspaceCapability(),
    tenantAggregate: new TenantOrchestrator(
      new TenantWorkspaceCapability(),
      new ErrorHandling(),
    ),
  };
}
